"""4 プリセット OOF 再シミュレーション (Approach A, 研究用).

固定 OOF 予測 CSV 上で ``portfolio_simulator.simulate_windows`` をプリセット別に実行し、
``preset_backtest_oof.json`` を生成する。ダッシュボード UI には載せない。
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import BetTypeCalibrators, load_calibrators
from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs
from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    WindowSimulationResult,
    load_params_from_toml,
    simulate_windows,
)
from vanguard.models.prediction import ProRaceTactic
from vanguard.services.prediction_service import _apply_pro_race_tactic_preset
from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

logger = structlog.get_logger()

BACKTEST_PRESET_KEYS: tuple[tuple[str, str], ...] = (
    ("standard", "標準"),
    ("conservative", "保守"),
    ("diversified", "分散"),
    ("aggressive", "積極"),
    ("gamble", "勝負"),
)

APPROACH_A_VERSION = "A"
DEFAULT_PARAMS_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
DEFAULT_MODELS_DIR = Path("artifacts/models")
DEFAULT_OOF_WINDOWS: dict[str, Path] = {
    "2023_2024": Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
    "2024_2025": Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
}
DEFAULT_OOF_WINDOWS_T6: dict[str, Path] = {
    "2023_2024": Path("artifacts/baseline_t6/oof_predictions_2023_2024.csv"),
    "2024_2025": Path("artifacts/baseline_t6/oof_predictions_2024_2025.csv"),
}
DEFAULT_ARTIFACT_PATH = Path("artifacts/monitoring/preset_backtest_oof.json")

# ダッシュボード JSON キー → ProRaceTactic
DASHBOARD_PRESET_TO_TACTIC: dict[str, ProRaceTactic] = {
    "standard": "standard",
    "conservative": "conservative",
    "diversified": "diversify",
    "aggressive": "aggressive",
    "gamble": "gamble",
}


class PresetMetrics(TypedDict, total=False):
    key: str
    label: str
    available: bool
    reason: str
    roi: float
    hit_rate: float
    max_drawdown: float
    monthly_positive_rate: float
    n_bets: int
    n_races: int
    total_bet: int
    total_return: int
    total_profit: int
    max_losing_streak_bets: int
    max_losing_streak_races: int
    longest_slump_days: int


class PresetBacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: Literal["oof_replay"]
    approach_version: str
    note: str
    params_toml: str
    models_dir: str | None
    windows: dict[str, str]
    presets: list[PresetMetrics]


def resolve_oof_window_paths(
    *,
    windows: dict[str, Path] | None = None,
) -> dict[str, Path] | None:
    """存在する OOF CSV 窓だけ返す。1 件も無ければ None."""
    source = windows if windows is not None else DEFAULT_OOF_WINDOWS
    resolved = {key: path for key, path in source.items() if path.is_file()}
    return resolved or None


def portfolio_params_for_preset_oof_replay(
    base: PortfolioParams,
    dashboard_preset_key: str,
) -> PortfolioParams:
    """Approach A: 戦術プリセットを portfolio_simulator 向けパラメータへ近似写像する."""
    tactic = DASHBOARD_PRESET_TO_TACTIC[dashboard_preset_key]
    params = _apply_pro_race_tactic_preset(params=base, pro_race_tactic=tactic)
    if dashboard_preset_key == "standard":
        params = apply_standard_bt_doctrine_policy(params=params)
    pro_cap = max(base.max_bet_per_race, 0)
    max_bet = min(int(params.single_race_max_bet_per_race), pro_cap) if tactic != "standard" else pro_cap
    per_type = max(1, int(params.single_race_max_tickets_per_bet_type))
    return params.model_copy(
        update={
            "max_bet_per_race": max_bet,
            "max_tickets_per_race_per_type": per_type,
        }
    )


def _max_consecutive_true(values: pd.Series) -> int:
    streak = 0
    max_streak = 0
    for value in values:
        if bool(value):
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            streak = 0
    return max_streak


def _compute_streak_metrics(tickets: pd.DataFrame) -> dict[str, int]:
    if tickets.empty:
        return {
            "max_losing_streak_bets": 0,
            "max_losing_streak_races": 0,
            "longest_slump_days": 0,
        }

    work = tickets.copy()
    max_losing_streak_bets = 0
    if "is_hit" in work.columns:
        ordered = work
        if "race_date" in work.columns:
            ordered = work.sort_values(["race_date", "race_id"], na_position="last")
        misses = pd.to_numeric(ordered["is_hit"], errors="coerce").fillna(0).astype(int) == 0
        max_losing_streak_bets = _max_consecutive_true(misses)

    max_losing_streak_races = 0
    longest_slump_days = 0
    if "race_id" in work.columns and "profit" in work.columns:
        race_frame = work[["race_id", "profit", *(["race_date"] if "race_date" in work.columns else [])]].copy()
        race_frame["profit"] = pd.to_numeric(race_frame["profit"], errors="coerce").fillna(0.0)
        if "race_date" in race_frame.columns:
            race_grouped = (
                race_frame.groupby("race_id", observed=True)
                .agg(profit=("profit", "sum"), race_date=("race_date", "first"))
                .reset_index()
            )
            race_grouped = race_grouped.sort_values(["race_date", "race_id"], na_position="last")
        else:
            race_grouped = race_frame.groupby("race_id", observed=True)["profit"].sum().reset_index()
            race_grouped = race_grouped.sort_values("race_id")
        losing_races = race_grouped["profit"] < 0
        max_losing_streak_races = _max_consecutive_true(losing_races)

    if "race_date" in work.columns and "profit" in work.columns:
        dated = work.dropna(subset=["race_date"]).copy()
        if not dated.empty:
            daily = dated.groupby("race_date", observed=True)["profit"].sum().sort_index()
            cumulative = daily.cumsum()
            peak = cumulative.cummax()
            underwater = cumulative < peak
            longest_slump_days = _max_consecutive_true(underwater)

    return {
        "max_losing_streak_bets": int(max_losing_streak_bets),
        "max_losing_streak_races": int(max_losing_streak_races),
        "longest_slump_days": int(longest_slump_days),
    }


def _summarize_simulation_tickets(tickets: pd.DataFrame) -> dict[str, float | int]:
    if tickets.empty:
        return {
            "n_bets": 0,
            "n_races": 0,
            "total_bet": 0,
            "total_return": 0,
            "total_profit": 0,
            "roi": 0.0,
            "hit_rate": 0.0,
            "max_drawdown": 0.0,
            "monthly_positive_rate": 0.0,
        }

    total_bet = int(tickets["bet_amount"].sum()) if "bet_amount" in tickets.columns else 0
    total_return = int(tickets["payout"].sum()) if "payout" in tickets.columns else 0
    total_profit = total_return - total_bet
    n_bets = len(tickets)
    n_hits = int(tickets["is_hit"].sum()) if "is_hit" in tickets.columns else 0
    hit_rate = float(n_hits / n_bets) if n_bets > 0 else 0.0
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    n_races = int(tickets["race_id"].nunique()) if "race_id" in tickets.columns else 0

    max_drawdown = 0.0
    monthly_positive_rate = 0.0
    if "race_date" in tickets.columns and "profit" in tickets.columns:
        dated = tickets.dropna(subset=["race_date"]).copy()
        if not dated.empty:
            daily = dated.groupby("race_date", observed=True)["profit"].sum().sort_index()
            max_drawdown = compute_drawdown(daily, initial_capital=100_000.0)
            dated["month"] = pd.to_datetime(dated["race_date"]).dt.to_period("M")
            monthly = dated.groupby("month", observed=True)["profit"].sum()
            if not monthly.empty:
                monthly_positive_rate = float((monthly > 0).sum() / len(monthly))

    streak = _compute_streak_metrics(tickets)

    return {
        "n_bets": n_bets,
        "n_races": n_races,
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_profit,
        "roi": roi,
        "hit_rate": hit_rate,
        "max_drawdown": max_drawdown,
        "monthly_positive_rate": monthly_positive_rate,
        **streak,
    }


def _collect_tickets(results: list[WindowSimulationResult]) -> pd.DataFrame:
    frames = [result.tickets for result in results if not result.tickets.empty]
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _preset_metrics_from_summary(
    *,
    key: str,
    label: str,
    summary: dict[str, float | int],
) -> PresetMetrics:
    n_bets = int(summary["n_bets"])
    if n_bets <= 0:
        return {
            "key": key,
            "label": label,
            "available": False,
            "reason": "no_bets_simulated",
        }
    return {
        "key": key,
        "label": label,
        "available": True,
        "roi": float(summary["roi"]),
        "hit_rate": float(summary["hit_rate"]),
        "max_drawdown": float(summary["max_drawdown"]),
        "monthly_positive_rate": float(summary["monthly_positive_rate"]),
        "n_bets": n_bets,
        "n_races": int(summary["n_races"]),
        "total_bet": int(summary["total_bet"]),
        "total_return": int(summary["total_return"]),
        "total_profit": int(summary["total_profit"]),
        "max_losing_streak_bets": int(summary.get("max_losing_streak_bets", 0)),
        "max_losing_streak_races": int(summary.get("max_losing_streak_races", 0)),
        "longest_slump_days": int(summary.get("longest_slump_days", 0)),
    }


def simulate_preset_backtest(
    *,
    preset_key: str,
    label: str,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    calibrators: BetTypeCalibrators | None = None,
    quinella_bracket_odds: pd.DataFrame | None = None,
) -> PresetMetrics:
    """1 プリセット分の OOF 再シミュレーションを実行する."""
    params = portfolio_params_for_preset_oof_replay(base_params, preset_key)
    results = simulate_windows(
        window_to_path,
        params,
        calibrators=calibrators,
        quinella_bracket_odds=quinella_bracket_odds,
    )
    tickets = _collect_tickets(results)
    summary = _summarize_simulation_tickets(tickets)
    return _preset_metrics_from_summary(key=preset_key, label=label, summary=summary)


def build_preset_backtest_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    models_dir: Path = DEFAULT_MODELS_DIR,
) -> PresetBacktestArtifact:
    """4 プリセットの OOF 再シミュレーション結果を生成する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    calibrators: BetTypeCalibrators | None = None
    if models_dir.is_dir():
        calibrators = load_calibrators(models_dir)

    qb_odds_df: pd.DataFrame | None = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            tuple(resolved_windows.values()),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため近似オッズで継続", exc_info=True)

    presets: list[PresetMetrics] = []
    for key, label in BACKTEST_PRESET_KEYS:
        logger.info("プリセット OOF 再シミュレーション開始", preset=key)
        metrics = simulate_preset_backtest(
            preset_key=key,
            label=label,
            window_to_path=resolved_windows,
            base_params=base_params,
            calibrators=calibrators,
            quinella_bracket_odds=qb_odds_df,
        )
        presets.append(metrics)
        logger.info(
            "プリセット OOF 再シミュレーション完了",
            preset=key,
            available=metrics.get("available"),
            n_bets=metrics.get("n_bets"),
            roi=metrics.get("roi"),
        )

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "oof_replay",
        "approach_version": APPROACH_A_VERSION,
        "note": (
            "OOF 固定予測 + portfolio_simulator 再シミュレーション (研究用 Approach A)。"
            "ダッシュボード表示には single_race MILP BT を使用する。"
        ),
        "params_toml": str(params_toml),
        "models_dir": str(models_dir) if models_dir.is_dir() else None,
        "windows": {key: str(path) for key, path in resolved_windows.items()},
        "presets": presets,
    }


def write_preset_backtest_artifact(
    artifact: PresetBacktestArtifact,
    *,
    output_path: Path = DEFAULT_ARTIFACT_PATH,
) -> Path:
    """artifact JSON を書き出す."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def load_preset_backtest_meta(
    *,
    artifact_path: Path = DEFAULT_ARTIFACT_PATH,
) -> dict[str, Any] | None:
    """artifact のメタ情報 (approach / windows 等) を返す."""
    if not artifact_path.is_file():
        return None
    raw: dict[str, Any] = json.loads(artifact_path.read_text(encoding="utf-8"))
    return {
        "approach": raw.get("approach"),
        "approach_version": raw.get("approach_version"),
        "note": raw.get("note"),
        "params_toml": raw.get("params_toml"),
        "windows": raw.get("windows"),
        "generated_at": raw.get("generated_at"),
    }


def load_preset_backtest_artifact(
    *,
    artifact_path: Path = DEFAULT_ARTIFACT_PATH,
) -> list[PresetMetrics] | None:
    """キャッシュ済み preset BT 結果を読み込む."""
    if not artifact_path.is_file():
        return None
    raw: dict[str, Any] = json.loads(artifact_path.read_text(encoding="utf-8"))
    presets_raw = raw.get("presets")
    if not isinstance(presets_raw, list):
        return None
    presets: list[PresetMetrics] = []
    for item in presets_raw:
        if isinstance(item, dict) and isinstance(item.get("key"), str):
            presets.append(item)  # type: ignore[arg-type]
    return presets if presets else None


def run_and_save_preset_backtest_oof(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    models_dir: Path = DEFAULT_MODELS_DIR,
    output_path: Path = DEFAULT_ARTIFACT_PATH,
) -> PresetBacktestArtifact:
    """Approach A を実行して artifact を保存する."""
    artifact = build_preset_backtest_artifact(
        params_toml=params_toml,
        window_to_path=window_to_path,
        models_dir=models_dir,
    )
    write_preset_backtest_artifact(artifact, output_path=output_path)
    return artifact
