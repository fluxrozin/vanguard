"""Decision Shadow の false negative rate 集計 (Plan §5.5 / P5 Phase 5.B)."""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

import pandas as pd


class FnrThresholdResult(TypedDict):
    threshold: float
    portfolio_bet_races: int
    false_negative_count: int
    false_negative_rate: float
    blocked_races: int


class FnrSummary(TypedDict):
    thresholds: list[FnrThresholdResult]
    all_pass_under_5pct: bool


def aggregate_race_profit_from_portfolio_bets(portfolio_bets: pd.DataFrame) -> pd.DataFrame:
    """portfolio_bets を race_id 単位の profit 合計に集約する."""
    if portfolio_bets.empty or "race_id" not in portfolio_bets.columns:
        return pd.DataFrame(columns=["race_id", "race_profit"])
    work = portfolio_bets.copy()
    work["race_id"] = work["race_id"].astype(str)
    work["profit"] = pd.to_numeric(work["profit"], errors="coerce").fillna(0.0)
    grouped = work.groupby("race_id", as_index=False)["profit"].sum()
    return grouped.rename(columns={"profit": "race_profit"})


def aggregate_race_max_decision_score(scored: pd.DataFrame) -> pd.DataFrame:
    """馬行 predictions に decision_score があるとき race_id 単位 max を返す."""
    if scored.empty or "race_id" not in scored.columns or "decision_score" not in scored.columns:
        return pd.DataFrame(columns=["race_id", "max_decision_score"])
    work = scored.copy()
    work["race_id"] = work["race_id"].astype(str)
    work["decision_score"] = pd.to_numeric(work["decision_score"], errors="coerce")
    grouped = work.groupby("race_id", as_index=False)["decision_score"].max()
    return grouped.rename(columns={"decision_score": "max_decision_score"})


DEFAULT_DECISION_SHADOW_MODEL_PATH = Path(
    "artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527/fnr_layer_b/decision_lgbm_v0_1.pkl"
)


def load_race_decision_scores_for_portfolio(
    predictions: pd.DataFrame,
    *,
    model_path: Path,
) -> pd.DataFrame:
    """週次 predictions から race 単位 decision_score を構築する (Portfolio Shadow 用)."""
    from vanguard.analysis.decision_read_shadow import normalize_weekly_predictions_for_decision
    from vanguard.analysis.decision_scorer import score_predictions

    preds = normalize_weekly_predictions_for_decision(predictions.copy())
    scored = score_predictions(preds, model_path=model_path)
    race_max = aggregate_race_max_decision_score(scored)
    return race_max.rename(columns={"max_decision_score": "decision_score"})


def compute_false_negative_rate(
    *,
    race_profits: pd.DataFrame,
    race_scores: pd.DataFrame,
    threshold: float,
) -> FnrThresholdResult:
    """Portfolio 購入レースに対する false negative rate を算出する.

    false negative = Decision が閾値未満で NO_BET 相当と判定したが、
    Portfolio 実績 profit > 0 だったレース。
    """
    if race_profits.empty:
        return {
            "threshold": threshold,
            "portfolio_bet_races": 0,
            "false_negative_count": 0,
            "false_negative_rate": 0.0,
            "blocked_races": 0,
        }
    merged = race_profits.merge(race_scores, on="race_id", how="left")
    merged["max_decision_score"] = pd.to_numeric(merged["max_decision_score"], errors="coerce").fillna(0.0)
    merged["race_profit"] = pd.to_numeric(merged["race_profit"], errors="coerce").fillna(0.0)
    n_bet = len(merged)
    blocked = merged["max_decision_score"] < threshold
    fn_mask = blocked & (merged["race_profit"] > 0.0)
    fn_count = int(fn_mask.sum())
    rate = fn_count / n_bet if n_bet > 0 else 0.0
    return {
        "threshold": threshold,
        "portfolio_bet_races": n_bet,
        "false_negative_count": fn_count,
        "false_negative_rate": rate,
        "blocked_races": int(blocked.sum()),
    }


def compute_false_negative_rate_sweep(
    *,
    race_profits: pd.DataFrame,
    race_scores: pd.DataFrame,
    thresholds: tuple[float, ...],
) -> FnrSummary:
    """複数閾値で FNR を一括算出する."""
    results = [
        compute_false_negative_rate(
            race_profits=race_profits,
            race_scores=race_scores,
            threshold=thr,
        )
        for thr in thresholds
    ]
    return {
        "thresholds": results,
        "all_pass_under_5pct": all(r["false_negative_rate"] < 0.05 for r in results),
    }
