"""neutral_hold 戦略の直列自動最適化ランナー.

年跨ぎ 2 窓(2024-2025 / 2023-2024)を 1 試行として評価し、
`roi_slippage_3pct` と年次差のバランスが良い設定を探索する。
"""

from __future__ import annotations

import argparse
import os
import re
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import optuna
import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import run as run_profitability

logger = structlog.get_logger()


@dataclass(frozen=True)
class WindowResult:
    """1 窓分の評価結果."""

    roi_slippage_3pct: float
    best_roi: float
    best_n_bets: int
    best_max_drawdown: float
    best_sharpe_ratio: float


def _replace_single(text: str, pattern: str, replacement: str | Callable[[re.Match[str]], str]) -> str:
    out, n = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if n != 1:
        msg = f"置換対象が一意に見つからない: pattern={pattern}"
        raise ValueError(msg)
    return out


def _ensure_statement_timeout(text: str, statement_timeout_ms: int) -> str:
    pattern = r"^db_statement_timeout_ms\s*=\s*\d+\s*$"
    if re.search(pattern, text, flags=re.MULTILINE):
        return _replace_single(text, pattern, f"db_statement_timeout_ms = {statement_timeout_ms}")
    anchor = r"^db_retry_wait_seconds\s*=\s*.+$"
    return _replace_single(
        text,
        anchor,
        lambda m: f"{m.group(0)}\ndb_statement_timeout_ms = {statement_timeout_ms}",
    )


def _build_config_text(
    base_text: str,
    *,
    run_name: str,
    min_odds: float,
    max_odds: float,
    max_bet_per_day: int,
    statement_timeout_ms: int,
) -> str:
    text = base_text
    text = _replace_single(text, r'^name\s*=\s*".*"$', f'name = "{run_name}"')
    text = _replace_single(text, r"^min_odds\s*=\s*.+$", f"min_odds = {min_odds:.1f}")
    text = _replace_single(text, r"^max_odds\s*=\s*.+$", f"max_odds = {max_odds:.1f}")
    text = _replace_single(text, r"^max_bet_per_day\s*=\s*.+$", f"max_bet_per_day = {max_bet_per_day}")
    text = _ensure_statement_timeout(text, statement_timeout_ms)
    return text


def _window_metrics(run_dir: Path) -> WindowResult:
    scenario_path = run_dir / "scenario_summary.csv"
    if not scenario_path.exists():
        msg = f"scenario_summary.csv が存在しない: {scenario_path}"
        raise FileNotFoundError(msg)

    scenario_df = pd.read_csv(scenario_path)
    if scenario_df.empty:
        msg = f"scenario_summary.csv が空である: {scenario_path}"
        raise ValueError(msg)

    row_3pct = scenario_df[scenario_df["slippage_rate"] == 0.03]
    roi_slippage_3pct = (
        float(row_3pct.sort_values("roi", ascending=False).iloc[0]["roi"]) if not row_3pct.empty else 0.0
    )
    best = scenario_df.sort_values(["selection_score", "roi", "n_bets"], ascending=[False, False, False]).iloc[0]
    return WindowResult(
        roi_slippage_3pct=roi_slippage_3pct,
        best_roi=float(best["roi"]),
        best_n_bets=int(best["n_bets"]),
        best_max_drawdown=float(best["max_drawdown"]),
        best_sharpe_ratio=float(best.get("sharpe_ratio", 0.0)),
    )


def _objective_score(res_2024: WindowResult, res_2023: WindowResult) -> float:
    """目的関数スコアを返す(高いほど良い)."""
    diff_penalty = abs(res_2024.roi_slippage_3pct - res_2023.roi_slippage_3pct)
    gate_penalty = max(0.0, 0.93 - res_2024.roi_slippage_3pct)
    return (
        0.65 * res_2024.roi_slippage_3pct
        + 0.35 * res_2023.roi_slippage_3pct
        - 0.15 * diff_penalty
        - 0.50 * gate_penalty
    )


def _trial_to_params(trial: optuna.Trial) -> tuple[float, float, int]:
    min_odds = trial.suggest_categorical("min_odds", [2.3, 2.4, 2.5, 2.6])
    max_odds = trial.suggest_categorical("max_odds", [13.0, 14.0])
    max_bet_per_day = trial.suggest_categorical("max_bet_per_day", [3600, 3800, 4000])
    return float(min_odds), float(max_odds), int(max_bet_per_day)


def run_study(
    *,
    template_2024: Path,
    template_2023: Path,
    output_root: Path,
    trials: int,
    timeout_minutes: int | None,
    statement_timeout_ms: int,
    study_name: str,
    storage: str,
    seed: int,
) -> None:
    # 直列実行を強制して安定性を優先する
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

    base_2024 = template_2024.read_text(encoding="utf-8")
    base_2023 = template_2023.read_text(encoding="utf-8")
    output_root.mkdir(parents=True, exist_ok=True)

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        study_name=study_name,
        direction="maximize",
        sampler=sampler,
        storage=storage,
        load_if_exists=True,
    )

    def objective(trial: optuna.Trial) -> float:
        min_odds, max_odds, max_bet_per_day = _trial_to_params(trial)
        logger.info(
            "最適化試行を開始",
            trial=trial.number,
            min_odds=min_odds,
            max_odds=max_odds,
            max_bet_per_day=max_bet_per_day,
        )

        run_name_2024 = f"neutral_hold_auto_tune_t{trial.number:04d}_2024_2025"
        run_name_2023 = f"neutral_hold_auto_tune_t{trial.number:04d}_2023_2024"

        conf_2024 = _build_config_text(
            base_2024,
            run_name=run_name_2024,
            min_odds=min_odds,
            max_odds=max_odds,
            max_bet_per_day=max_bet_per_day,
            statement_timeout_ms=statement_timeout_ms,
        )
        conf_2023 = _build_config_text(
            base_2023,
            run_name=run_name_2023,
            min_odds=min_odds,
            max_odds=max_odds,
            max_bet_per_day=max_bet_per_day,
            statement_timeout_ms=statement_timeout_ms,
        )

        with tempfile.TemporaryDirectory(prefix="neutral_hold_auto_tune_") as tmp:
            tmp_path = Path(tmp)
            cfg_2024 = tmp_path / "config_2024.toml"
            cfg_2023 = tmp_path / "config_2023.toml"
            cfg_2024.write_text(conf_2024, encoding="utf-8")
            cfg_2023.write_text(conf_2023, encoding="utf-8")

            run_dir_2024 = run_profitability(cfg_2024, output_root)
            run_dir_2023 = run_profitability(cfg_2023, output_root)

        res_2024 = _window_metrics(run_dir_2024)
        res_2023 = _window_metrics(run_dir_2023)
        score = _objective_score(res_2024, res_2023)

        trial.set_user_attr("run_dir_2024", str(run_dir_2024))
        trial.set_user_attr("run_dir_2023", str(run_dir_2023))
        trial.set_user_attr("roi3_2024", res_2024.roi_slippage_3pct)
        trial.set_user_attr("roi3_2023", res_2023.roi_slippage_3pct)
        trial.set_user_attr("best_roi_2024", res_2024.best_roi)
        trial.set_user_attr("best_roi_2023", res_2023.best_roi)
        trial.set_user_attr("score", score)

        logger.info(
            "最適化試行が完了",
            trial=trial.number,
            score=score,
            roi3_2024=res_2024.roi_slippage_3pct,
            roi3_2023=res_2023.roi_slippage_3pct,
            run_dir_2024=str(run_dir_2024),
            run_dir_2023=str(run_dir_2023),
        )
        return score

    timeout_seconds = timeout_minutes * 60 if timeout_minutes is not None else None
    study.optimize(objective, n_trials=trials, timeout=timeout_seconds, n_jobs=1)

    best_trial_number: int | None = None
    best_value: float | None = None
    try:
        best_trial_number = study.best_trial.number
        best_value = float(study.best_value)
    except ValueError:
        # 試行数 0 の場合は best_trial が存在しない
        pass
    logger.info("最適化が完了", best_trial=best_trial_number, best_value=best_value)

    rows: list[dict[str, object]] = []
    for t in study.trials:
        row: dict[str, object] = {
            "trial": t.number,
            "value": t.value,
            "state": str(t.state),
            **t.params,
        }
        row.update({f"attr_{k}": v for k, v in t.user_attrs.items()})
        rows.append(row)
    pd.DataFrame(rows).to_csv(output_root / "neutral_hold_auto_tune_trials.csv", index=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="neutral_hold 戦略の直列自動最適化")
    parser.add_argument(
        "--template-2024",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025.toml"),
        help="2024-2025 窓のテンプレート設定",
    )
    parser.add_argument(
        "--template-2023",
        type=Path,
        default=Path("configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml"),
        help="2023-2024 窓のテンプレート設定",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("artifacts/optimization"),
        help="最適化成果物出力ルート",
    )
    parser.add_argument("--trials", type=int, default=20, help="試行回数")
    parser.add_argument("--timeout-minutes", type=int, default=None, help="最適化全体のタイムアウト(分)")
    parser.add_argument("--statement-timeout-ms", type=int, default=300000, help="DB statement timeout(ms)")
    parser.add_argument("--study-name", type=str, default="neutral_hold_serial_opt", help="Optuna study 名")
    parser.add_argument(
        "--storage",
        type=str,
        default="sqlite:///artifacts/optimization/neutral_hold_optuna.db",
        help="Optuna ストレージ URL",
    )
    parser.add_argument("--seed", type=int, default=42, help="サンプラー乱数シード")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_study(
        template_2024=args.template_2024,
        template_2023=args.template_2023,
        output_root=args.output_root,
        trials=args.trials,
        timeout_minutes=args.timeout_minutes,
        statement_timeout_ms=args.statement_timeout_ms,
        study_name=args.study_name,
        storage=args.storage,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
