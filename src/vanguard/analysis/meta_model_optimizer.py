"""T4.5-03: メタモデル E2E 最適化(Optuna).

メタデータセットを入力に、以下を同時探索する。
- LightGBMRegressor のハイパーパラメータ
- trigger_mode (absolute / race_top1 / daily_top_ratio)
- threshold
- daily_top_ratio (daily_top_ratio モード時)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, cast

import numpy as np
import optuna
import pandas as pd
import structlog
from pydantic import BaseModel, Field

from vanguard.analysis.meta_model_runner import (
    FeatureControlConfig,
    ModelConfig,
    StrategyConfig,
    TextEmbeddingConfig,
    _apply_feature_control,
    _attach_comment_embeddings,
    evaluate_meta_scenario,
    run_walk_forward_regression,
)
from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()

TriggerMode = Literal["absolute", "race_top1", "race_topk", "daily_top_ratio"]


class RunConfig(BaseModel):
    name: str
    seed: int = 42


class DataConfig(BaseModel):
    input_path: str
    target_column: str = "target_return"
    aux_target_column: str = "is_profitable_bet"


class PeriodConfig(BaseModel):
    train_start: str
    test_end: str
    fold_size_days: int = 30
    min_train_days: int = 120


class SearchConfig(BaseModel):
    trigger_modes: list[TriggerMode] = cast(
        list[TriggerMode],
        Field(default_factory=lambda: ["absolute", "race_top1", "race_topk", "daily_top_ratio"]),
    )
    threshold_min: float = -0.95
    threshold_max: float = -0.4
    daily_top_ratio_min: float = 0.05
    daily_top_ratio_max: float = 0.40
    trigger_topk_min: int = 1
    trigger_topk_max: int = 5
    max_depth_min: int = 2
    max_depth_max: int = 5
    num_leaves_min: int = 7
    num_leaves_max: int = 31
    min_child_samples_min: int = 50
    min_child_samples_max: int = 300
    learning_rate_min: float = 0.01
    learning_rate_max: float = 0.05
    reg_alpha_min: float = 1.0
    reg_alpha_max: float = 100.0
    reg_lambda_min: float = 1.0
    reg_lambda_max: float = 100.0
    subsample_min: float = 0.6
    subsample_max: float = 1.0
    colsample_bytree_min: float = 0.6
    colsample_bytree_max: float = 1.0
    n_estimators_min: int = 300
    n_estimators_max: int = 900
    max_bets_per_race_min: int = 1
    max_bets_per_race_max: int = 3
    daily_top_ratio_threshold_fixed: float = -0.99
    min_odds_min: float = 1.1
    min_odds_max: float = 5.0
    max_odds_min: float = 30.0
    max_odds_max: float = 100.0
    max_odds_gap_min: float = 1.0


class StrategyFixedConfig(BaseModel):
    odds_slippage_rates: list[float] = Field(default_factory=lambda: [0.0, 0.03])
    band_slippage_rates: dict[str, float] = Field(default_factory=dict)
    max_bets_per_race: int = 2
    min_odds: float = 1.1
    max_odds: float = 80.0
    fixed_bet_amount: int = 100


class AcceptanceConfig(BaseModel):
    min_roi_under_slippage_3pct: float = 1.00
    max_drawdown: float = -0.30
    min_bets: int = 150
    best_selection_roi_weight: float = 0.6
    best_selection_drawdown_weight: float = 0.3
    best_selection_bets_weight: float = 0.1
    roi_correction_factor: float = 1.0
    use_corrected_roi_for_objective: bool = False
    penalty_under_bets_base: float = 1000.0
    penalty_under_drawdown_base: float = 1000.0
    penalty_under_roi_base: float = 500.0
    penalty_under_bets_per_unit: float = 1.0
    min_bets_per_week_floor: int = 0
    weekly_bets_quantile: float = 0.0
    weekly_bets_quantile_floor: float = 0.0
    penalty_under_weekly_bets_quantile_base: float = 0.0
    penalty_under_weekly_bets_quantile_per_unit: float = 0.0
    penalty_under_weekly_bets_base: float = 0.0
    penalty_under_weekly_bets_per_unit: float = 0.0
    penalty_under_drawdown_per_unit: float = 1000.0
    penalty_under_roi_per_unit: float = 500.0
    correction_factor_warn_drift_pct: float = 0.08
    correction_factor_stop_drift_pct: float = 0.12
    correction_factor_warn_consecutive_limit: int = 2
    daily_stop_loss_rate: float = -0.03
    daily_stop_consecutive_losses: int = 6
    phase2_unlock_window_weeks: int = 8
    phase2_unlock_min_roi_proxy_corrected: float = 1.03
    phase2_unlock_max_drawdown: float = -0.05
    phase2_unlock_min_bets: int = 150
    manual_resume_required: bool = True


class OptimizeConfig(BaseModel):
    trials: int = 30
    timeout_minutes: int | None = None
    study_name: str = "meta_model_t503_optimizer"


class TwoStageConfig(BaseModel):
    enabled: bool = False
    reference_bets_path: str | None = None
    reference_lane: Literal["t60", "t30"] = "t60"
    optimize_lane: Literal["t30", "t60"] = "t30"
    t60_bets_path: str | None = None
    dedupe_mode: Literal["skip", "prefer_t30", "allow_both"] = "prefer_t30"
    stop_scope: Literal["global", "t60_only", "t30_only"] = "t60_only"
    global_daily_stop_loss_rate: float = -0.03
    global_daily_stop_consecutive_losses: int = 6
    combined_min_roi_under_slippage_3pct: float = 1.00
    combined_max_drawdown: float = -0.30
    combined_min_bets: int = 150
    prune_under_min_bets: bool = False


class MetaModelOptimizerConfig(BaseModel):
    run: RunConfig
    data: DataConfig
    period: PeriodConfig
    search: SearchConfig = Field(default_factory=SearchConfig)
    strategy: StrategyFixedConfig = Field(default_factory=StrategyFixedConfig)
    acceptance: AcceptanceConfig = Field(default_factory=AcceptanceConfig)
    optimize: OptimizeConfig = Field(default_factory=OptimizeConfig)
    two_stage: TwoStageConfig = Field(default_factory=TwoStageConfig)
    text_embedding: TextEmbeddingConfig = Field(default_factory=TextEmbeddingConfig)
    feature_control: FeatureControlConfig = Field(default_factory=FeatureControlConfig)


@dataclass
class TrialEvalResult:
    objective: float
    selection_score: float
    penalty: float
    roi3_best: float
    roi3_corrected_best: float
    best_roi: float
    best_roi_corrected: float
    best_max_drawdown: float
    best_n_bets: int
    best_min_weekly_bets: int
    best_weekly_bets_quantile_value: float
    best_slippage: float
    mean_pr_auc: float
    mean_mae: float
    best_combined_roi: float
    best_combined_max_drawdown: float
    best_combined_n_bets: int
    best_combined_deduped_count: int
    best_combined_blocked_count: int


def _compute_drawdown(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_ratio = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown_ratio.min())


def _load_reference_bets(path: Path, *, lane: Literal["t60", "t30"]) -> pd.DataFrame:
    df = pd.read_csv(path).copy()
    required = {"race_id", "horse_number", "race_date", "bet_amount", "payout", "profit", "is_hit"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"reference_bets_path の必須列が不足: {missing}"
        raise ValueError(msg)
    out = df.copy()
    out["lane"] = lane
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce").dt.normalize()
    out = out.dropna(subset=["race_date"]).copy()
    out["bet_amount"] = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0).astype(int)
    out["payout"] = pd.to_numeric(out["payout"], errors="coerce").fillna(0.0)
    out["profit"] = pd.to_numeric(out["profit"], errors="coerce").fillna(0.0)
    out["is_hit"] = pd.to_numeric(out["is_hit"], errors="coerce").fillna(0).astype(int)
    out["ticket_key"] = out["race_id"] + ":" + out["horse_number"].astype(str)
    return out


def _normalize_bets_for_lane(bets: pd.DataFrame, *, lane: Literal["t60", "t30"]) -> pd.DataFrame:
    if bets.empty:
        columns = [
            "race_id",
            "horse_number",
            "race_date",
            "bet_amount",
            "payout",
            "profit",
            "is_hit",
            "lane",
            "ticket_key",
        ]
        return pd.DataFrame(columns=columns)
    out = bets.copy()
    out["lane"] = lane
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    out["race_date"] = pd.to_datetime(out["race_date"], errors="coerce").dt.normalize()
    out = out.dropna(subset=["race_date"]).copy()
    out["bet_amount"] = pd.to_numeric(out["bet_amount"], errors="coerce").fillna(0).astype(int)
    out["payout"] = pd.to_numeric(out["payout"], errors="coerce").fillna(0.0)
    out["profit"] = pd.to_numeric(out["profit"], errors="coerce").fillna(0.0)
    out["is_hit"] = pd.to_numeric(out["is_hit"], errors="coerce").fillna(0).astype(int)
    out["ticket_key"] = out["race_id"] + ":" + out["horse_number"].astype(str)
    return out


def _apply_dedupe(
    combined: pd.DataFrame, *, mode: Literal["skip", "prefer_t30", "allow_both"]
) -> tuple[pd.DataFrame, int]:
    if mode == "allow_both":
        return combined.copy(), 0
    if mode == "skip":
        before = len(combined)
        kept = combined.drop_duplicates(subset=["ticket_key"], keep="first").copy()
        return kept, before - len(kept)
    pref = combined.copy()
    pref["lane_pref"] = np.where(pref["lane"] == "t30", 0, 1)
    pref = pref.sort_values(["race_date", "lane_pref", "race_id"]).drop(columns=["lane_pref"])
    before = len(pref)
    kept = pref.drop_duplicates(subset=["ticket_key"], keep="first").copy()
    return kept, before - len(kept)


def _apply_stop(
    bets: pd.DataFrame,
    *,
    daily_stop_loss_rate: float,
    daily_stop_consecutive_losses: int,
    stop_scope: Literal["global", "t60_only", "t30_only"],
) -> tuple[pd.DataFrame, int]:
    if bets.empty:
        return bets, 0
    ordered = bets.sort_values(["race_date", "lane_order", "race_id", "horse_number"]).copy()
    kept_rows: list[pd.Series] = []
    blocked = 0
    current_date: pd.Timestamp | None = None
    day_bet = 0.0
    day_profit = 0.0
    loss_streak = 0
    global_halted = False
    t60_halted = False
    t30_halted = False
    for _, bet in ordered.iterrows():
        race_day = as_normalized_timestamp(bet["race_date"])
        if current_date is None or race_day != current_date:
            current_date = race_day
            day_bet = 0.0
            day_profit = 0.0
            loss_streak = 0
            global_halted = False
            t60_halted = False
            t30_halted = False
        lane = str(bet["lane"])
        if stop_scope == "global" and global_halted:
            blocked += 1
            continue
        if stop_scope == "t60_only" and lane == "t60" and t60_halted:
            blocked += 1
            continue
        if stop_scope == "t30_only" and lane == "t30" and t30_halted:
            blocked += 1
            continue
        kept_rows.append(bet)
        should_track = stop_scope == "global"
        if stop_scope == "t60_only":
            should_track = lane == "t60"
        if stop_scope == "t30_only":
            should_track = lane == "t30"
        if not should_track:
            continue
        day_bet += float(bet["bet_amount"])
        day_profit += float(bet["profit"])
        if float(bet["profit"]) < 0.0:
            loss_streak += 1
        else:
            loss_streak = 0
        triggered = day_bet > 0.0 and (day_profit / day_bet) <= daily_stop_loss_rate
        triggered = triggered or (loss_streak >= daily_stop_consecutive_losses)
        if triggered:
            if stop_scope == "global":
                global_halted = True
            elif stop_scope == "t60_only":
                t60_halted = True
            else:
                t30_halted = True
    out = pd.DataFrame(kept_rows).reset_index(drop=True) if kept_rows else ordered.iloc[0:0].copy()
    return out, blocked


def _compute_combined_metrics(
    t60_bets: pd.DataFrame, t30_bets: pd.DataFrame, *, cfg: TwoStageConfig
) -> tuple[float, float, int, int, int]:
    combined = pd.concat([t60_bets, t30_bets], ignore_index=True)
    combined["lane_order"] = np.where(combined["lane"] == "t60", 0, 1)
    combined = combined.sort_values(["race_date", "lane_order", "race_id"]).reset_index(drop=True)
    deduped, deduped_count = _apply_dedupe(combined, mode=cfg.dedupe_mode)
    executed, blocked_count = _apply_stop(
        deduped,
        daily_stop_loss_rate=float(cfg.global_daily_stop_loss_rate),
        daily_stop_consecutive_losses=int(cfg.global_daily_stop_consecutive_losses),
        stop_scope=cfg.stop_scope,
    )
    total_bet = int(executed["bet_amount"].sum()) if not executed.empty else 0
    total_return = int(executed["payout"].sum()) if not executed.empty else 0
    combined_roi = total_return / total_bet if total_bet > 0 else 0.0
    daily = (
        executed.groupby("race_date", as_index=False).agg(profit_sum=("profit", "sum")).sort_values("race_date")
        if not executed.empty
        else pd.DataFrame(columns=["race_date", "profit_sum"])
    )
    combined_dd = _compute_drawdown(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    combined_bets = len(executed)
    return float(combined_roi), float(combined_dd), combined_bets, deduped_count, blocked_count


def _split_combined_lanes(
    *,
    reference_bets: pd.DataFrame,
    current_bets: pd.DataFrame,
    reference_lane: Literal["t60", "t30"],
    optimize_lane: Literal["t60", "t30"],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    if reference_lane == optimize_lane:
        msg = "two_stage.reference_lane と two_stage.optimize_lane は異なる必要がある"
        raise ValueError(msg)
    if reference_lane == "t60":
        return reference_bets, current_bets
    return current_bets, reference_bets


def load_config(path: Path) -> MetaModelOptimizerConfig:
    """TOML 設定をロードする."""
    import tomllib

    cfg_dict = tomllib.loads(path.read_text(encoding="utf-8"))
    return MetaModelOptimizerConfig.model_validate(cfg_dict)


def _compute_selection_score(roi: float, max_drawdown: float, n_bets: int, acc: AcceptanceConfig) -> float:
    roi_component = max(0.0, roi - 1.0)
    dd_limit = abs(acc.max_drawdown) if acc.max_drawdown < 0 else 1.0
    dd_component = 1.0 - min(abs(max_drawdown) / max(dd_limit, 1e-9), 1.0)
    bets_component = min(n_bets / max(acc.min_bets, 1), 1.0)
    return float(
        acc.best_selection_roi_weight * roi_component
        + acc.best_selection_drawdown_weight * dd_component
        + acc.best_selection_bets_weight * bets_component
    )


def _compute_min_weekly_bets(bets: pd.DataFrame) -> int:
    if bets.empty:
        return 0
    race_date = pd.to_datetime(bets["race_date"], errors="coerce").dt.normalize()
    valid = pd.DataFrame({"race_date": race_date}).dropna()
    if valid.empty:
        return 0
    iso = valid["race_date"].dt.isocalendar()
    week_key = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    counts = week_key.value_counts()
    return int(counts.min()) if not counts.empty else 0


def _compute_weekly_bets_quantile(bets: pd.DataFrame, *, quantile: float) -> float:
    if bets.empty:
        return 0.0
    q = float(np.clip(quantile, 0.0, 1.0))
    race_date = pd.to_datetime(bets["race_date"], errors="coerce").dt.normalize()
    valid = pd.DataFrame({"race_date": race_date}).dropna()
    if valid.empty:
        return 0.0
    iso = valid["race_date"].dt.isocalendar()
    week_key = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    counts = week_key.value_counts().astype(float)
    if counts.empty:
        return 0.0
    return float(np.quantile(counts.to_numpy(dtype=float), q))


def _evaluate_trial(
    scoped_df: pd.DataFrame,
    *,
    feature_cols: list[str],
    target_col: str,
    aux_target_col: str,
    fold_size_days: int,
    min_train_days: int,
    model_cfg: ModelConfig,
    threshold: float,
    trigger_mode: TriggerMode,
    trigger_topk: int,
    daily_top_ratio: float,
    max_bets_per_race: int,
    min_odds: float,
    max_odds: float,
    strategy_fixed: StrategyFixedConfig,
    acceptance: AcceptanceConfig,
    two_stage: TwoStageConfig,
    reference_bets_fixed: pd.DataFrame | None,
    text_embedding_cfg: TextEmbeddingConfig,
    seed: int,
) -> TrialEvalResult:
    predictions, fold_results, _ = run_walk_forward_regression(
        scoped_df,
        feature_cols=feature_cols,
        target_col=target_col,
        aux_target_col=aux_target_col,
        fold_size_days=fold_size_days,
        min_train_days=min_train_days,
        model_cfg=model_cfg,
        text_embedding_cfg=text_embedding_cfg,
        seed=seed,
    )

    strategy = StrategyConfig(
        thresholds=[threshold],
        odds_slippage_rates=strategy_fixed.odds_slippage_rates,
        band_slippage_rates=strategy_fixed.band_slippage_rates,
        max_bets_per_race=max(1, int(max_bets_per_race)),
        min_odds=float(min_odds),
        max_odds=float(max_odds),
        fixed_bet_amount=strategy_fixed.fixed_bet_amount,
        trigger_mode=trigger_mode,
        trigger_topk=max(1, int(trigger_topk)),
        trigger_daily_top_ratio=daily_top_ratio,
    )

    best_score = -1e18
    best_roi = 0.0
    best_roi_corrected = 0.0
    best_dd = 0.0
    best_bets = 0
    best_min_weekly_bets = 0
    best_weekly_bets_quantile_value = 0.0
    best_slippage = 0.0
    roi3_best = 0.0
    roi3_corrected_best = 0.0
    best_combined_roi = 0.0
    best_combined_max_drawdown = 0.0
    best_combined_n_bets = 0
    best_combined_deduped_count = 0
    best_combined_blocked_count = 0
    apply_current_stop = True
    if two_stage.enabled:
        if two_stage.optimize_lane == "t30":
            apply_current_stop = two_stage.stop_scope in {"global", "t30_only"}
        else:
            apply_current_stop = two_stage.stop_scope in {"global", "t60_only"}

    for slippage in strategy.odds_slippage_rates:
        result, bets = evaluate_meta_scenario(
            predictions,
            threshold=threshold,
            slippage_rate=float(slippage),
            strategy=strategy,
            daily_stop_loss_rate=acceptance.daily_stop_loss_rate if apply_current_stop else None,
            daily_stop_consecutive_losses=acceptance.daily_stop_consecutive_losses if apply_current_stop else None,
            manual_resume_required=acceptance.manual_resume_required,
        )
        eval_roi = float(result.roi)
        eval_dd = float(result.max_drawdown)
        eval_bets = int(result.n_bets)
        combined_deduped_count = 0
        combined_blocked_count = 0
        if two_stage.enabled:
            if reference_bets_fixed is None:
                msg = "two_stage.enabled=true だが reference_bets_fixed が未設定である"
                raise ValueError(msg)
            current_norm = _normalize_bets_for_lane(bets, lane=two_stage.optimize_lane)
            t60_bets, t30_bets = _split_combined_lanes(
                reference_bets=reference_bets_fixed,
                current_bets=current_norm,
                reference_lane=two_stage.reference_lane,
                optimize_lane=two_stage.optimize_lane,
            )
            (
                combined_roi,
                combined_dd,
                combined_bets,
                combined_deduped_count,
                combined_blocked_count,
            ) = _compute_combined_metrics(t60_bets, t30_bets, cfg=two_stage)
            eval_roi = combined_roi
            eval_dd = combined_dd
            eval_bets = combined_bets
        roi_corrected = float(eval_roi) * float(acceptance.roi_correction_factor)
        min_weekly_bets = _compute_min_weekly_bets(bets)
        weekly_bets_quantile_value = _compute_weekly_bets_quantile(
            bets,
            quantile=float(acceptance.weekly_bets_quantile),
        )
        roi_for_objective = roi_corrected if acceptance.use_corrected_roi_for_objective else float(eval_roi)
        score = _compute_selection_score(roi_for_objective, eval_dd, eval_bets, acceptance)
        if score > best_score:
            best_score = float(score)
            best_roi = float(eval_roi)
            best_roi_corrected = float(roi_corrected)
            best_dd = float(eval_dd)
            best_bets = int(eval_bets)
            best_min_weekly_bets = int(min_weekly_bets)
            best_weekly_bets_quantile_value = float(weekly_bets_quantile_value)
            best_slippage = float(slippage)
            best_combined_roi = float(eval_roi) if two_stage.enabled else 0.0
            best_combined_max_drawdown = float(eval_dd) if two_stage.enabled else 0.0
            best_combined_n_bets = int(eval_bets) if two_stage.enabled else 0
            best_combined_deduped_count = int(combined_deduped_count) if two_stage.enabled else 0
            best_combined_blocked_count = int(combined_blocked_count) if two_stage.enabled else 0
        if abs(float(slippage) - 0.03) <= 1e-9:
            roi3_best = max(roi3_best, float(eval_roi))
            roi3_corrected_best = max(roi3_corrected_best, float(roi_corrected))

    penalty = 0.0
    if best_bets < acceptance.min_bets:
        penalty += float(acceptance.penalty_under_bets_base) + float(acceptance.min_bets - best_bets) * float(
            acceptance.penalty_under_bets_per_unit
        )
    if acceptance.min_bets_per_week_floor > 0 and best_min_weekly_bets < acceptance.min_bets_per_week_floor:
        penalty += float(acceptance.penalty_under_weekly_bets_base) + float(
            acceptance.min_bets_per_week_floor - best_min_weekly_bets
        ) * float(acceptance.penalty_under_weekly_bets_per_unit)
    if (
        acceptance.weekly_bets_quantile > 0.0
        and acceptance.weekly_bets_quantile_floor > 0.0
        and best_weekly_bets_quantile_value < acceptance.weekly_bets_quantile_floor
    ):
        penalty += float(acceptance.penalty_under_weekly_bets_quantile_base) + float(
            acceptance.weekly_bets_quantile_floor - best_weekly_bets_quantile_value
        ) * float(acceptance.penalty_under_weekly_bets_quantile_per_unit)
    if best_dd < acceptance.max_drawdown:
        penalty += float(acceptance.penalty_under_drawdown_base) + float(
            abs(acceptance.max_drawdown - best_dd) * float(acceptance.penalty_under_drawdown_per_unit)
        )
    roi3_for_gate = roi3_corrected_best if acceptance.use_corrected_roi_for_objective else roi3_best
    if roi3_for_gate < acceptance.min_roi_under_slippage_3pct:
        penalty += float(acceptance.penalty_under_roi_base) + float(
            acceptance.min_roi_under_slippage_3pct - roi3_for_gate
        ) * float(acceptance.penalty_under_roi_per_unit)
    if two_stage.enabled:
        if best_bets < two_stage.combined_min_bets:
            under_bets_penalty = float(acceptance.penalty_under_bets_base) + float(
                two_stage.combined_min_bets - best_bets
            ) * float(acceptance.penalty_under_bets_per_unit)
            penalty += under_bets_penalty
        if best_dd < two_stage.combined_max_drawdown:
            penalty += float(acceptance.penalty_under_drawdown_base) + float(
                abs(two_stage.combined_max_drawdown - best_dd) * float(acceptance.penalty_under_drawdown_per_unit)
            )
        if roi3_for_gate < two_stage.combined_min_roi_under_slippage_3pct:
            penalty += float(acceptance.penalty_under_roi_base) + float(
                two_stage.combined_min_roi_under_slippage_3pct - roi3_for_gate
            ) * float(acceptance.penalty_under_roi_per_unit)

    objective = best_score - penalty
    mean_pr_auc = float(np.mean([fr.pr_auc for fr in fold_results])) if fold_results else 0.0
    mean_mae = float(np.mean([fr.mae for fr in fold_results])) if fold_results else 0.0
    return TrialEvalResult(
        objective=float(objective),
        selection_score=float(best_score),
        penalty=float(penalty),
        roi3_best=float(roi3_best),
        roi3_corrected_best=float(roi3_corrected_best),
        best_roi=float(best_roi),
        best_roi_corrected=float(best_roi_corrected),
        best_max_drawdown=float(best_dd),
        best_n_bets=int(best_bets),
        best_min_weekly_bets=int(best_min_weekly_bets),
        best_weekly_bets_quantile_value=float(best_weekly_bets_quantile_value),
        best_slippage=float(best_slippage),
        mean_pr_auc=mean_pr_auc,
        mean_mae=mean_mae,
        best_combined_roi=float(best_combined_roi),
        best_combined_max_drawdown=float(best_combined_max_drawdown),
        best_combined_n_bets=int(best_combined_n_bets),
        best_combined_deduped_count=int(best_combined_deduped_count),
        best_combined_blocked_count=int(best_combined_blocked_count),
    )


def _to_date(s: str) -> pd.Timestamp:
    return as_normalized_timestamp(s)


def _filter_period(df: pd.DataFrame, period: PeriodConfig) -> pd.DataFrame:
    start = _to_date(period.train_start)
    end = _to_date(period.test_end)
    race_date = pd.to_datetime(df["race_date"]).dt.normalize()
    out = df[(race_date >= start) & (race_date <= end)].copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    return out.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)


def _build_feature_columns(df: pd.DataFrame, *, target_col: str, aux_target_col: str) -> list[str]:
    exclude = {
        "race_id",
        "horse_number",
        "race_date",
        "target_win",
        "raw_return",
        target_col,
        aux_target_col,
    }
    cols = [c for c in df.columns if c not in exclude]
    return sorted([c for c in cols if pd.api.types.is_numeric_dtype(df[c])])


def run(config_path: Path, output_root: Path) -> Path:
    """Optuna による執行パラメータ最適化を実行する."""
    cfg = load_config(config_path)
    started_at = datetime.now()
    df = pd.read_csv(cfg.data.input_path)
    scoped_df = _filter_period(df, cfg.period)
    scoped_df = _attach_comment_embeddings(scoped_df, emb_cfg=cfg.text_embedding)
    feature_cols = _build_feature_columns(
        scoped_df,
        target_col=cfg.data.target_column,
        aux_target_col=cfg.data.aux_target_column,
    )
    feature_cols = _apply_feature_control(feature_cols, cfg.feature_control)
    if not feature_cols:
        msg = "学習に使用可能な数値特徴量が存在しない"
        raise ValueError(msg)
    reference_bets_fixed: pd.DataFrame | None = None
    if cfg.two_stage.enabled:
        reference_path = cfg.two_stage.reference_bets_path or cfg.two_stage.t60_bets_path
        reference_lane = cfg.two_stage.reference_lane
        if cfg.two_stage.reference_bets_path is None and cfg.two_stage.t60_bets_path is not None:
            reference_lane = "t60"
        if reference_path is None:
            msg = "two_stage.enabled=true の場合は two_stage.reference_bets_path が必須である"
            raise ValueError(msg)
        if reference_lane == cfg.two_stage.optimize_lane:
            msg = "two_stage.reference_lane と two_stage.optimize_lane は異なる必要がある"
            raise ValueError(msg)
        reference_bets_fixed = _load_reference_bets(Path(reference_path), lane=reference_lane)

    run_dir = output_root / cfg.run.name / started_at.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)

    sampler = optuna.samplers.TPESampler(seed=cfg.run.seed)
    study = optuna.create_study(
        study_name=cfg.optimize.study_name,
        direction="maximize",
        sampler=sampler,
    )

    def objective(trial: optuna.Trial) -> float:
        trigger_mode_raw = trial.suggest_categorical("trigger_mode", cfg.search.trigger_modes)
        trigger_mode = cast(TriggerMode, str(trigger_mode_raw))
        if trigger_mode == "daily_top_ratio":
            threshold = float(cfg.search.daily_top_ratio_threshold_fixed)
        else:
            threshold = trial.suggest_float("threshold", cfg.search.threshold_min, cfg.search.threshold_max)
        if trigger_mode == "race_topk":
            trigger_topk = trial.suggest_int(
                "trigger_topk",
                int(cfg.search.trigger_topk_min),
                int(cfg.search.trigger_topk_max),
            )
        else:
            trigger_topk = 1
        if trigger_mode == "daily_top_ratio":
            daily_top_ratio = trial.suggest_float(
                "daily_top_ratio",
                cfg.search.daily_top_ratio_min,
                cfg.search.daily_top_ratio_max,
            )
        else:
            daily_top_ratio = 0.05
        max_bets_per_race = trial.suggest_int(
            "max_bets_per_race",
            int(cfg.search.max_bets_per_race_min),
            int(cfg.search.max_bets_per_race_max),
        )
        min_odds = trial.suggest_float(
            "min_odds",
            float(cfg.search.min_odds_min),
            float(cfg.search.min_odds_max),
            step=0.1,
        )
        max_odds_lower = max(float(cfg.search.max_odds_min), float(min_odds) + float(cfg.search.max_odds_gap_min))
        max_odds = trial.suggest_float(
            "max_odds",
            max_odds_lower,
            float(cfg.search.max_odds_max),
            step=1.0,
        )

        model_cfg = ModelConfig(
            objective="huber",
            metric="l1",
            n_estimators=trial.suggest_int(
                "n_estimators",
                cfg.search.n_estimators_min,
                cfg.search.n_estimators_max,
            ),
            learning_rate=trial.suggest_float(
                "learning_rate",
                cfg.search.learning_rate_min,
                cfg.search.learning_rate_max,
                log=True,
            ),
            max_depth=trial.suggest_int("max_depth", cfg.search.max_depth_min, cfg.search.max_depth_max),
            num_leaves=trial.suggest_int("num_leaves", cfg.search.num_leaves_min, cfg.search.num_leaves_max),
            min_child_samples=trial.suggest_int(
                "min_child_samples",
                cfg.search.min_child_samples_min,
                cfg.search.min_child_samples_max,
            ),
            subsample=trial.suggest_float("subsample", cfg.search.subsample_min, cfg.search.subsample_max),
            colsample_bytree=trial.suggest_float(
                "colsample_bytree",
                cfg.search.colsample_bytree_min,
                cfg.search.colsample_bytree_max,
            ),
            reg_alpha=trial.suggest_float("reg_alpha", cfg.search.reg_alpha_min, cfg.search.reg_alpha_max, log=True),
            reg_lambda=trial.suggest_float(
                "reg_lambda",
                cfg.search.reg_lambda_min,
                cfg.search.reg_lambda_max,
                log=True,
            ),
            min_child_weight=1e-3,
            early_stopping_rounds=100,
        )

        ev = _evaluate_trial(
            scoped_df,
            feature_cols=feature_cols,
            target_col=cfg.data.target_column,
            aux_target_col=cfg.data.aux_target_column,
            fold_size_days=cfg.period.fold_size_days,
            min_train_days=cfg.period.min_train_days,
            model_cfg=model_cfg,
            threshold=float(threshold),
            trigger_mode=trigger_mode,
            trigger_topk=int(trigger_topk),
            daily_top_ratio=float(daily_top_ratio),
            max_bets_per_race=int(max_bets_per_race),
            min_odds=float(min_odds),
            max_odds=float(max_odds),
            strategy_fixed=cfg.strategy,
            acceptance=cfg.acceptance,
            two_stage=cfg.two_stage,
            reference_bets_fixed=reference_bets_fixed,
            text_embedding_cfg=cfg.text_embedding,
            seed=cfg.run.seed,
        )
        trial.set_user_attr("selection_score", float(ev.selection_score))
        trial.set_user_attr("penalty", float(ev.penalty))
        trial.set_user_attr("roi3_best", float(ev.roi3_best))
        trial.set_user_attr("roi3_corrected_best", float(ev.roi3_corrected_best))
        trial.set_user_attr("best_roi", float(ev.best_roi))
        trial.set_user_attr("best_roi_corrected", float(ev.best_roi_corrected))
        trial.set_user_attr("best_max_drawdown", float(ev.best_max_drawdown))
        trial.set_user_attr("best_n_bets", int(ev.best_n_bets))
        trial.set_user_attr("best_min_weekly_bets", int(ev.best_min_weekly_bets))
        trial.set_user_attr("best_weekly_bets_quantile_value", float(ev.best_weekly_bets_quantile_value))
        trial.set_user_attr("best_slippage", float(ev.best_slippage))
        trial.set_user_attr("mean_pr_auc", float(ev.mean_pr_auc))
        trial.set_user_attr("mean_mae", float(ev.mean_mae))
        trial.set_user_attr("best_combined_roi", float(ev.best_combined_roi))
        trial.set_user_attr("best_combined_max_drawdown", float(ev.best_combined_max_drawdown))
        trial.set_user_attr("best_combined_n_bets", int(ev.best_combined_n_bets))
        trial.set_user_attr("best_combined_deduped_count", int(ev.best_combined_deduped_count))
        trial.set_user_attr("best_combined_blocked_count", int(ev.best_combined_blocked_count))
        phase2_roi = ev.roi3_corrected_best if cfg.acceptance.use_corrected_roi_for_objective else ev.roi3_best
        phase2_ready = (
            float(phase2_roi) >= float(cfg.acceptance.phase2_unlock_min_roi_proxy_corrected)
            and float(ev.best_max_drawdown) >= float(cfg.acceptance.phase2_unlock_max_drawdown)
            and int(ev.best_n_bets) >= int(cfg.acceptance.phase2_unlock_min_bets)
        )
        trial.set_user_attr("phase2_unlock_roi_proxy_corrected", float(phase2_roi))
        trial.set_user_attr("phase2_unlock_ready", bool(phase2_ready))
        if (
            cfg.two_stage.enabled
            and cfg.two_stage.prune_under_min_bets
            and int(ev.best_combined_n_bets) < int(cfg.two_stage.combined_min_bets)
        ):
            trial.set_user_attr("pruned_reason", "combined_min_bets")
            raise optuna.TrialPruned("combined_n_bets が下限未達のため prune")
        return float(ev.objective)

    timeout_seconds = cfg.optimize.timeout_minutes * 60 if cfg.optimize.timeout_minutes is not None else None
    study.optimize(objective, n_trials=cfg.optimize.trials, timeout=timeout_seconds, n_jobs=1)

    rows: list[dict[str, object]] = []
    for t in study.trials:
        row: dict[str, object] = {
            "trial": int(t.number),
            "value": float(t.value) if t.value is not None else None,
            "state": str(t.state),
            **t.params,
        }
        row.update({f"attr_{k}": v for k, v in t.user_attrs.items()})
        rows.append(row)
    pd.DataFrame(rows).to_csv(run_dir / "meta_opt_trials.csv", index=False)

    best_trial = study.best_trial
    summary = {
        "run_name": cfg.run.name,
        "config_path": str(config_path),
        "input_path": cfg.data.input_path,
        "text_embedding": cfg.text_embedding.model_dump(),
        "feature_control": cfg.feature_control.model_dump(),
        "best_trial": int(best_trial.number),
        "best_value": float(study.best_value),
        "best_params": best_trial.params,
        "best_user_attrs": best_trial.user_attrs,
        "acceptance_thresholds": cfg.acceptance.model_dump(),
        "n_trials": len(study.trials),
        "finished_at": datetime.now().isoformat(),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("メタモデル最適化が完了", run_dir=str(run_dir), best_trial=int(best_trial.number))
    return run_dir


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="T4.5-03 メタモデルE2E最適化")
    parser.add_argument(
        "--config",
        default="configs/backtest/meta_model_optimizer_t503_2024_2025.toml",
        help="実行設定 TOML パス",
    )
    parser.add_argument(
        "--output-root",
        default="artifacts/meta_model_opt",
        help="成果物出力ルート",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(Path(args.config), Path(args.output_root))


if __name__ == "__main__":
    main()
