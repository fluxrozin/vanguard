"""Layer1 ローカル局所探索 (Optuna).

H43 系のような固定比較レーン向けに、profitability_runner の設定をアンカーとして
一部パラメータのみを Optuna で探索するための軽量ランナーである。
初期実装では `ranking_aux_weight` の 1 次元探索を提供する。
"""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

import optuna
import pandas as pd
import structlog

from vanguard.analysis.features import build_features
from vanguard.analysis.model import run_walk_forward
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    ScenarioResult,
    _apply_structured_comment_ablation,
    _build_base_dataframe_with_retry,
    _compute_selection_score,
    _ensure_minimal_feature_columns,
    _filter_period,
    evaluate_scenario,
    load_config,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Layer1 固定条件の局所 Optuna 探索")
    parser.add_argument("--anchor-config", type=Path, required=True, help="探索の基準とする profitability TOML")
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/unified_opt/layer1_local_search"))
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--timeout-minutes", type=int, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--study-name", type=str, default="layer1_local_search")
    parser.add_argument("--ranking-aux-min", type=float, default=0.12)
    parser.add_argument("--ranking-aux-max", type=float, default=0.18)
    parser.add_argument("--search-ranking-aux", action="store_true")
    parser.add_argument("--search-ev-threshold", action="store_true")
    parser.add_argument("--ev-threshold-min", type=float, default=0.2)
    parser.add_argument("--ev-threshold-max", type=float, default=0.4)
    parser.add_argument("--train-start", type=str, default=None)
    parser.add_argument("--train-end", type=str, default=None)
    parser.add_argument("--test-start", type=str, default=None)
    parser.add_argument("--test-end", type=str, default=None)
    return parser.parse_args()


def _apply_period_overrides(cfg: ProfitabilityConfig, args: argparse.Namespace) -> ProfitabilityConfig:
    out = deepcopy(cfg)
    if args.train_start is not None:
        out.period.train_start = args.train_start
    if args.train_end is not None:
        out.period.train_end = args.train_end
    if args.test_start is not None:
        out.period.test_start = args.test_start
    if args.test_end is not None:
        out.period.test_end = args.test_end
    return out


def _prepare_scoped_df(cfg: ProfitabilityConfig) -> pd.DataFrame:
    base_df = _build_base_dataframe_with_retry(cfg)
    base_df = _ensure_minimal_feature_columns(base_df)
    feat_df = pd.DataFrame(base_df)
    feat_df = build_features(feat_df)
    feat_df = _apply_structured_comment_ablation(
        feat_df,
        enabled=cfg.model.include_structured_comment,
        mode=cfg.model.structured_comment_ablation,
        keep_features=cfg.model.structured_comment_keep_features,
    )
    return _filter_period(feat_df, cfg.period)


def _run_wf(trial_cfg: ProfitabilityConfig, scoped_df: pd.DataFrame) -> tuple[float, pd.DataFrame]:
    wf = run_walk_forward(
        scoped_df,
        target_col="target_win",
        fold_size_days=trial_cfg.period.fold_size_days,
        calibration_method=trial_cfg.model.calibration_method,
        include_odds=trial_cfg.model.include_odds,
        tier2=trial_cfg.model.tier2,
        include_structured_comment=trial_cfg.model.include_structured_comment,
        include_structured_comment_split=trial_cfg.model.include_structured_comment_split,
        include_expanded=trial_cfg.model.include_expanded,
        include_cross=trial_cfg.model.include_cross,
        include_sire_stats=trial_cfg.model.include_sire_stats,
        include_synthetic=trial_cfg.model.include_synthetic,
        include_prev_k_pilot=trial_cfg.model.include_prev_k_pilot,
        include_prev_scalar_block=trial_cfg.model.include_prev_scalar_block,
        include_interval_days=trial_cfg.model.include_interval_days,
        include_prev_position=trial_cfg.model.include_prev_position,
        include_prev_last_3f=trial_cfg.model.include_prev_last_3f,
        include_prev_speed_nishida=trial_cfg.model.include_prev_speed_nishida,
        include_mining=trial_cfg.model.include_mining,
        include_burden=trial_cfg.model.include_burden,
        lgbm_params=(trial_cfg.model.lgbm_params if trial_cfg.model.lgbm_params else None),
        roi_proxy_weight_mode=trial_cfg.model.roi_proxy_weight_mode,
        roi_proxy_max_odds_clip=trial_cfg.model.roi_proxy_max_odds_clip,
        roi_proxy_normalize_weights=trial_cfg.model.roi_proxy_normalize_weights,
        ensemble=trial_cfg.model.ensemble,
        ensemble_lgbm_weight=trial_cfg.model.ensemble_lgbm_weight,
        ensemble_mode=trial_cfg.model.ensemble_mode,
        catboost_params=(trial_cfg.model.catboost_params if trial_cfg.model.catboost_params else None),
        stage1_classifier=trial_cfg.model.stage1_classifier,
        xgboost_params=(trial_cfg.model.xgboost_params if trial_cfg.model.xgboost_params else None),
        ensemble_include_xgboost=trial_cfg.model.ensemble_include_xgboost,
        ensemble_catboost_share_of_secondary=trial_cfg.model.ensemble_catboost_share_of_secondary,
        ranking_aux_mode=trial_cfg.model.ranking_aux_mode,
        ranking_aux_weight=trial_cfg.model.ranking_aux_weight,
        random_state=trial_cfg.run.seed,
    )
    return float(wf.mean_logloss_calibrated), wf.predictions.copy()


def _evaluate_predictions(predictions: pd.DataFrame, cfg: ProfitabilityConfig) -> tuple[float, float, ScenarioResult]:
    best_result: ScenarioResult | None = None
    best_score = -1e18
    roi3_best = 0.0
    for slippage in cfg.strategy.odds_slippage_rates:
        for threshold in cfg.strategy.ev_thresholds:
            for bet_type in cfg.strategy.bet_types:
                result, _, _ = evaluate_scenario(
                    predictions,
                    bet_type=bet_type,
                    ev_threshold=threshold,
                    slippage_rate=slippage,
                    strategy=cfg.strategy,
                    staking=cfg.staking,
                )
                score = _compute_selection_score(result, cfg.acceptance)
                if score > best_score:
                    best_score = float(score)
                    best_result = result
                if abs(float(slippage) - 0.03) <= 1e-9:
                    roi3_best = max(roi3_best, float(result.roi))
    if best_result is None:
        msg = "シナリオ評価結果が空である"
        raise ValueError(msg)
    return best_score, roi3_best, best_result


def _penalty(best_result: ScenarioResult, roi3_best: float, cfg: ProfitabilityConfig) -> float:
    penalty = 0.0
    if best_result.n_bets < cfg.acceptance.min_bets:
        penalty += 1000.0 + float(cfg.acceptance.min_bets - best_result.n_bets)
    if best_result.max_drawdown < cfg.acceptance.max_drawdown:
        penalty += 1000.0 + float(abs(cfg.acceptance.max_drawdown - best_result.max_drawdown) * 1000.0)
    if roi3_best < cfg.acceptance.min_roi_under_slippage_3pct:
        penalty += 500.0 + float((cfg.acceptance.min_roi_under_slippage_3pct - roi3_best) * 500.0)
    return penalty


def main() -> None:
    args = _parse_args()
    anchor = load_config(args.anchor_config)
    cfg = _apply_period_overrides(anchor, args)

    if args.ranking_aux_min > args.ranking_aux_max:
        msg = "ranking-aux-min は ranking-aux-max 以下である必要がある"
        raise ValueError(msg)
    if args.ev_threshold_min > args.ev_threshold_max:
        msg = "ev-threshold-min は ev-threshold-max 以下である必要がある"
        raise ValueError(msg)

    if not args.search_ranking_aux and not args.search_ev_threshold:
        # 既存互換: 明示指定がなければ ranking_aux_weight を探索対象にする。
        args.search_ranking_aux = True

    scoped_df = _prepare_scoped_df(cfg)
    logger.info("Layer1 局所探索データを準備", rows=len(scoped_df), n_features=len(scoped_df.columns))

    output_dir = args.output_root / datetime.now().strftime("%Y%m%d-%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)

    sampler = optuna.samplers.TPESampler(seed=args.seed)
    study = optuna.create_study(study_name=args.study_name, direction="maximize", sampler=sampler)

    def objective(trial: optuna.Trial) -> float:
        trial_cfg = deepcopy(cfg)
        if args.search_ranking_aux:
            w = float(trial.suggest_float("ranking_aux_weight", args.ranking_aux_min, args.ranking_aux_max))
            trial_cfg.model.ranking_aux_weight = w
            trial_cfg.model.ranking_aux_mode = "blend" if w > 0.0 else "none"
        else:
            w = float(trial_cfg.model.ranking_aux_weight)

        if args.search_ev_threshold:
            ev = float(trial.suggest_float("ev_threshold", args.ev_threshold_min, args.ev_threshold_max))
            trial_cfg.strategy.ev_thresholds = [ev]
        else:
            ev = float(trial_cfg.strategy.ev_thresholds[0])

        mean_logloss, predictions = _run_wf(trial_cfg, scoped_df)
        selection_score, roi3_best, best_result = _evaluate_predictions(predictions, trial_cfg)
        penalty = _penalty(best_result, roi3_best, trial_cfg)
        objective_score = float(selection_score - penalty)

        trial.set_user_attr("mean_logloss_calibrated", mean_logloss)
        trial.set_user_attr("best_roi", float(best_result.roi))
        trial.set_user_attr("best_drawdown", float(best_result.max_drawdown))
        trial.set_user_attr("best_n_bets", int(best_result.n_bets))
        trial.set_user_attr("roi3_best", float(roi3_best))
        trial.set_user_attr("selection_score", float(selection_score))
        trial.set_user_attr("penalty", float(penalty))
        trial.set_user_attr("objective_score", float(objective_score))
        logger.info(
            "Layer1 局所探索 trial 完了",
            trial=trial.number,
            ranking_aux_weight=round(w, 6),
            ev_threshold=round(ev, 4),
            mean_logloss_calibrated=round(mean_logloss, 6),
            roi3_best=round(float(roi3_best), 6),
            score=round(objective_score, 6),
        )
        return objective_score

    timeout_seconds = args.timeout_minutes * 60 if args.timeout_minutes is not None else None
    study.optimize(objective, n_trials=args.trials, timeout=timeout_seconds, n_jobs=1)

    rows: list[dict[str, Any]] = []
    for trial in study.trials:
        row: dict[str, Any] = {
            "trial": int(trial.number),
            "value": trial.value,
            "state": str(trial.state),
            **trial.params,
        }
        row.update({f"attr_{k}": v for k, v in trial.user_attrs.items()})
        rows.append(row)
    pd.DataFrame(rows).to_csv(output_dir / "trials.csv", index=False)

    summary = {
        "anchor_config": str(args.anchor_config),
        "best_trial": int(study.best_trial.number),
        "best_value": float(study.best_value),
        "best_params": dict(study.best_trial.params),
        "best_user_attrs": dict(study.best_trial.user_attrs),
        "n_trials": len(study.trials),
        "period": {
            "train_start": cfg.period.train_start,
            "train_end": cfg.period.train_end,
            "test_start": cfg.period.test_start,
            "test_end": cfg.period.test_end,
            "fold_size_days": cfg.period.fold_size_days,
        },
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Layer1 局所探索完了", output_dir=str(output_dir), best_trial=study.best_trial.number)


if __name__ == "__main__":
    main()
