"""フェーズ4/4.5: LightGBM + calibration 再最適化ランナー.

- logloss モード: 2窓(2024-2025 / 2023-2024)で平均 logloss(calibrated) を最小化
- e2e モード: Walk-Forward -> 戦略差し戻しを trial 内で実行し、selection_score を最大化
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import optuna
import pandas as pd
import structlog

from vanguard.analysis.features import build_features
from vanguard.analysis.model import RoiProxyWeightMode, run_walk_forward
from vanguard.analysis.profitability_runner import (
    AcceptanceConfig,
    BetType,
    StakingConfig,
    StrategyConfig,
    _apply_structured_comment_ablation,
    _build_base_dataframe_with_retry,
    _compute_selection_score,
    _ensure_minimal_feature_columns,
    _filter_period,
    evaluate_scenario,
    load_config,
)

logger = structlog.get_logger()


@dataclass(frozen=True)
class WindowPrepared:
    name: str
    scoped_df: pd.DataFrame
    fold_size_days: int
    include_odds: bool
    tier2: bool
    include_structured_comment: bool
    include_structured_comment_split: bool
    roi_proxy_weight_mode: RoiProxyWeightMode
    roi_proxy_max_odds_clip: float
    roi_proxy_normalize_weights: bool
    strategy: StrategyConfig
    staking: StakingConfig
    acceptance: AcceptanceConfig


def _prepare_window(config_path: Path, label: str) -> WindowPrepared:
    cfg = load_config(config_path)
    base_df = _build_base_dataframe_with_retry(cfg)
    base_df = _ensure_minimal_feature_columns(base_df)
    feat_df = build_features(base_df)
    feat_df = _apply_structured_comment_ablation(
        feat_df,
        enabled=cfg.model.include_structured_comment,
        mode=cfg.model.structured_comment_ablation,
        keep_features=cfg.model.structured_comment_keep_features,
    )
    scoped_df = _filter_period(feat_df, cfg.period)
    logger.info("再最適化用窓データを準備", label=label, rows=len(scoped_df), n_features=len(scoped_df.columns))
    return WindowPrepared(
        name=label,
        scoped_df=scoped_df,
        fold_size_days=cfg.period.fold_size_days,
        include_odds=cfg.model.include_odds,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        roi_proxy_weight_mode=cfg.model.roi_proxy_weight_mode,
        roi_proxy_max_odds_clip=cfg.model.roi_proxy_max_odds_clip,
        roi_proxy_normalize_weights=cfg.model.roi_proxy_normalize_weights,
        strategy=cfg.strategy,
        staking=cfg.staking,
        acceptance=cfg.acceptance,
    )


def _params_from_trial(trial: optuna.Trial) -> tuple[str, dict[str, float | int]]:
    calibration_method = trial.suggest_categorical("calibration_method", ["isotonic", "platt", "none"])
    lgbm_params: dict[str, float | int] = {
        "num_leaves": trial.suggest_int("num_leaves", 15, 63),
        "max_depth": trial.suggest_int("max_depth", 4, 8),
        "min_child_samples": trial.suggest_int("min_child_samples", 30, 150),
        "min_child_weight": trial.suggest_float("min_child_weight", 1e-3, 10.0, log=True),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.1, log=True),
        "subsample": trial.suggest_float("subsample", 0.6, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
        "reg_alpha": trial.suggest_float("reg_alpha", 0.01, 10.0, log=True),
        "reg_lambda": trial.suggest_float("reg_lambda", 0.1, 50.0, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 300, 900),
    }
    return calibration_method, lgbm_params


def _evaluate_selection_score(
    predictions: pd.DataFrame,
    *,
    strategy: StrategyConfig,
    staking: StakingConfig,
    acceptance: AcceptanceConfig,
) -> dict[str, float]:
    """予測結果を固定戦略へ差し戻し、最良 selection_score を算出する."""
    rows: list[dict[str, float]] = []
    best_score = -1e18
    best_roi = 0.0
    best_dd = 0.0
    best_bets = 0
    best_slippage = 0.0
    best_threshold = 0.0
    best_bet_type = "win"
    for slippage in strategy.odds_slippage_rates:
        for threshold in strategy.ev_thresholds:
            for bet_type in strategy.bet_types:
                bt: BetType = bet_type
                result, _, _ = evaluate_scenario(
                    predictions,
                    bet_type=bt,
                    ev_threshold=float(threshold),
                    slippage_rate=float(slippage),
                    strategy=strategy,
                    staking=staking,
                )
                score = _compute_selection_score(result, acceptance)
                result.selection_score = score
                rows.append(
                    {
                        "slippage": float(slippage),
                        "threshold": float(threshold),
                        "score": float(score),
                        "roi": float(result.roi),
                        "max_drawdown": float(result.max_drawdown),
                        "n_bets": float(result.n_bets),
                    }
                )
                if score > best_score:
                    best_score = float(score)
                    best_roi = float(result.roi)
                    best_dd = float(result.max_drawdown)
                    best_bets = int(result.n_bets)
                    best_slippage = float(slippage)
                    best_threshold = float(threshold)
                    best_bet_type = str(bet_type)

    roi3 = 0.0
    roi3_rows = [r for r in rows if abs(r["slippage"] - 0.03) <= 1e-9]
    if roi3_rows:
        roi3 = float(max(r["roi"] for r in roi3_rows))

    penalty = 0.0
    if best_bets < acceptance.min_bets:
        penalty += 1000.0 + float(acceptance.min_bets - best_bets)
    if best_dd < acceptance.max_drawdown:
        penalty += 1000.0 + float(abs(acceptance.max_drawdown - best_dd) * 1000.0)
    if roi3 < acceptance.min_roi_under_slippage_3pct:
        penalty += 500.0 + float((acceptance.min_roi_under_slippage_3pct - roi3) * 500.0)

    objective = best_score - penalty
    return {
        "objective": float(objective),
        "selection_score": float(best_score),
        "roi3_best": float(roi3),
        "best_roi": float(best_roi),
        "best_max_drawdown": float(best_dd),
        "best_n_bets": float(best_bets),
        "best_slippage": float(best_slippage),
        "best_threshold": float(best_threshold),
        "penalty": float(penalty),
        "best_bet_type": float(1.0 if best_bet_type == "win" else 0.0),
    }


def _write_best_toml(path: Path, *, calibration_method: str, lgbm_params: dict[str, float | int]) -> None:
    lines = [
        "[model]",
        f'calibration_method = "{calibration_method}"',
        "lgbm_params = { "
        + ", ".join([f"{k} = {v:.8f}" if isinstance(v, float) else f"{k} = {v}" for k, v in lgbm_params.items()])
        + " }",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def run_study(
    *,
    config_2024_2025: Path,
    config_2023_2024: Path,
    output_root: Path,
    n_trials: int,
    timeout_minutes: int | None,
    study_name: str,
    storage: str | None,
    seed: int,
    objective_mode: Literal["logloss", "e2e"],
    single_window: bool,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    w1 = _prepare_window(config_2024_2025, "2024-2025")
    w2 = None
    if not (objective_mode == "e2e" and single_window):
        w2 = _prepare_window(config_2023_2024, "2023-2024")

    sampler = optuna.samplers.TPESampler(seed=seed)
    direction: Literal["minimize", "maximize"] = "maximize" if objective_mode == "e2e" else "minimize"
    if storage:
        study = optuna.create_study(
            study_name=study_name,
            direction=direction,
            sampler=sampler,
            storage=storage,
            load_if_exists=True,
        )
    else:
        study = optuna.create_study(study_name=study_name, direction=direction, sampler=sampler)

    def objective(trial: optuna.Trial) -> float:
        calibration_method, lgbm_params = _params_from_trial(trial)

        wf1 = run_walk_forward(
            w1.scoped_df,
            target_col="target_win",
            fold_size_days=w1.fold_size_days,
            calibration_method=calibration_method,  # type: ignore[arg-type]
            include_odds=w1.include_odds,
            tier2=w1.tier2,
            include_structured_comment=w1.include_structured_comment,
            include_structured_comment_split=w1.include_structured_comment_split,
            lgbm_params=lgbm_params,
            roi_proxy_weight_mode=w1.roi_proxy_weight_mode,
            roi_proxy_max_odds_clip=w1.roi_proxy_max_odds_clip,
            roi_proxy_normalize_weights=w1.roi_proxy_normalize_weights,
        )
        if objective_mode == "e2e":
            eval1 = _evaluate_selection_score(
                wf1.predictions,
                strategy=w1.strategy,
                staking=w1.staking,
                acceptance=w1.acceptance,
            )
            if single_window:
                score = float(eval1["objective"])
                trial.set_user_attr("selection_score_2024_2025", float(eval1["selection_score"]))
                trial.set_user_attr("roi3_2024_2025", float(eval1["roi3_best"]))
                trial.set_user_attr("max_drawdown_2024_2025", float(eval1["best_max_drawdown"]))
                trial.set_user_attr("n_bets_2024_2025", float(eval1["best_n_bets"]))
                trial.set_user_attr("penalty_2024_2025", float(eval1["penalty"]))
                trial.set_user_attr("objective_score", score)
                trial.set_user_attr("logloss_2024_2025", float(wf1.mean_logloss_calibrated))
            else:
                if w2 is None:
                    msg = "single_window=False では第2窓設定が必要である"
                    raise ValueError(msg)
                wf2 = run_walk_forward(
                    w2.scoped_df,
                    target_col="target_win",
                    fold_size_days=w2.fold_size_days,
                    calibration_method=calibration_method,  # type: ignore[arg-type]
                    include_odds=w2.include_odds,
                    tier2=w2.tier2,
                    include_structured_comment=w2.include_structured_comment,
                    include_structured_comment_split=w2.include_structured_comment_split,
                    lgbm_params=lgbm_params,
                    roi_proxy_weight_mode=w2.roi_proxy_weight_mode,
                    roi_proxy_max_odds_clip=w2.roi_proxy_max_odds_clip,
                    roi_proxy_normalize_weights=w2.roi_proxy_normalize_weights,
                )
                eval2 = _evaluate_selection_score(
                    wf2.predictions,
                    strategy=w2.strategy,
                    staking=w2.staking,
                    acceptance=w2.acceptance,
                )
                score = float(0.6 * eval1["objective"] + 0.4 * eval2["objective"])
                trial.set_user_attr("selection_score_2024_2025", float(eval1["selection_score"]))
                trial.set_user_attr("selection_score_2023_2024", float(eval2["selection_score"]))
                trial.set_user_attr("roi3_2024_2025", float(eval1["roi3_best"]))
                trial.set_user_attr("roi3_2023_2024", float(eval2["roi3_best"]))
                trial.set_user_attr("objective_score", score)
                trial.set_user_attr("logloss_2024_2025", float(wf1.mean_logloss_calibrated))
                trial.set_user_attr("logloss_2023_2024", float(wf2.mean_logloss_calibrated))
        else:
            if w2 is None:
                msg = "logloss モードでは第2窓設定が必要である"
                raise ValueError(msg)
            wf2 = run_walk_forward(
                w2.scoped_df,
                target_col="target_win",
                fold_size_days=w2.fold_size_days,
                calibration_method=calibration_method,  # type: ignore[arg-type]
                include_odds=w2.include_odds,
                tier2=w2.tier2,
                include_structured_comment=w2.include_structured_comment,
                include_structured_comment_split=w2.include_structured_comment_split,
                lgbm_params=lgbm_params,
                roi_proxy_weight_mode=w2.roi_proxy_weight_mode,
                roi_proxy_max_odds_clip=w2.roi_proxy_max_odds_clip,
                roi_proxy_normalize_weights=w2.roi_proxy_normalize_weights,
            )
            ll1 = float(wf1.mean_logloss_calibrated)
            ll2 = float(wf2.mean_logloss_calibrated)
            score = 0.6 * ll1 + 0.4 * ll2 + 0.2 * abs(ll1 - ll2)
            trial.set_user_attr("logloss_2024_2025", ll1)
            trial.set_user_attr("logloss_2023_2024", ll2)
            trial.set_user_attr("score", score)

        trial.set_user_attr("roi_proxy_weight_mode", w1.roi_proxy_weight_mode)
        trial.set_user_attr("roi_proxy_max_odds_clip", w1.roi_proxy_max_odds_clip)
        trial.set_user_attr("roi_proxy_normalize_weights", w1.roi_proxy_normalize_weights)
        logger.info(
            "モデル再最適化 trial 完了",
            trial=trial.number,
            calibration_method=calibration_method,
            objective_mode=objective_mode,
            score=score,
        )
        return float(score)

    timeout_seconds = timeout_minutes * 60 if timeout_minutes is not None else None
    study.optimize(objective, n_trials=n_trials, timeout=timeout_seconds, n_jobs=1)

    rows: list[dict[str, Any]] = []
    for t in study.trials:
        row: dict[str, Any] = {"trial": t.number, "value": t.value, "state": str(t.state), **t.params}
        row.update({f"attr_{k}": v for k, v in t.user_attrs.items()})
        rows.append(row)
    pd.DataFrame(rows).to_csv(output_root / "model_trials.csv", index=False)

    best_params = dict(study.best_params)
    calibration_method = str(best_params.pop("calibration_method"))
    typed_lgbm_params: dict[str, float | int] = {}
    int_keys = {"num_leaves", "max_depth", "min_child_samples", "n_estimators"}
    for k, v in best_params.items():
        typed_lgbm_params[k] = int(v) if k in int_keys else float(v)
    _write_best_toml(
        output_root / "best_model_config.toml",
        calibration_method=calibration_method,
        lgbm_params=typed_lgbm_params,
    )

    summary = {
        "best_trial": int(study.best_trial.number),
        "best_value": float(study.best_value),
        "best_calibration_method": calibration_method,
        "best_lgbm_params": typed_lgbm_params,
        "roi_proxy_weighting": {
            "mode": w1.roi_proxy_weight_mode,
            "max_odds_clip": w1.roi_proxy_max_odds_clip,
            "normalize_weights": w1.roi_proxy_normalize_weights,
        },
        "objective_mode": objective_mode,
        "single_window": single_window,
        "n_trials": len(study.trials),
    }
    (output_root / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("モデル再最適化が完了", output_root=str(output_root), best_trial=study.best_trial.number)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LightGBM + calibration 再最適化")
    parser.add_argument(
        "--config-2024-2025",
        type=Path,
        default=Path(
            "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2024_2025.toml"
        ),
        help="2024-2025 窓の設定ファイル",
    )
    parser.add_argument(
        "--config-2023-2024",
        type=Path,
        default=Path(
            "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_2023_2024.toml"
        ),
        help="2023-2024 窓の設定ファイル",
    )
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/model_opt"), help="成果物出力先")
    parser.add_argument("--trials", type=int, default=20, help="試行回数")
    parser.add_argument("--timeout-minutes", type=int, default=None, help="最適化タイムアウト(分)")
    parser.add_argument("--study-name", type=str, default="model_reoptimization_phase4", help="Optuna study 名")
    parser.add_argument("--storage", type=str, default=None, help="Optuna storage URL (例: sqlite:///...)")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument(
        "--objective-mode",
        type=str,
        choices=["logloss", "e2e"],
        default="logloss",
        help="目的関数モード(logloss or e2e)",
    )
    parser.add_argument(
        "--single-window",
        action="store_true",
        help="true の場合は第1窓のみで最適化する (主に e2e fail-fast 用)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_study(
        config_2024_2025=args.config_2024_2025,
        config_2023_2024=args.config_2023_2024,
        output_root=args.output_root,
        n_trials=args.trials,
        timeout_minutes=args.timeout_minutes,
        study_name=args.study_name,
        storage=args.storage,
        seed=args.seed,
        objective_mode=args.objective_mode,
        single_window=args.single_window,
    )


if __name__ == "__main__":
    main()
