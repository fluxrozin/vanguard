"""Layer1 t6 診断/I1b 共通ヘルパー."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict

MARKET_FEATURES_FOCUS: tuple[str, ...] = (
    "log_odds",
    "implied_prob",
    "odds_rank_ratio",
    "ability_vs_market",
    "popularity",
    "extra_eval_vs_market",
    "extra_eval_x_odds_rank",
    "field_relative_implied_prob_t6",
    "t6_top3_prob_share",
    "t6_favorite_gap",
    "t6_market_entropy",
    "odds_rank_ratio_t6",
    "popularity_t6",
    "ability_vs_market_t6",
    "extra_eval_vs_market_t6",
    "extra_eval_x_odds_rank_t6",
)


def load_feature_importance(run_dir: Path) -> pd.DataFrame:
    path = run_dir / "feature_importance.csv"
    if not path.is_file():
        return pd.DataFrame(columns=["feature", "importance", "rank"])
    return pd.read_csv(path)


def market_importance_share(importance_df: pd.DataFrame) -> dict[str, object]:
    if importance_df.empty:
        return {"available": False}
    total = float(importance_df["importance"].sum())
    if total <= 0:
        return {"available": False}
    market = importance_df[importance_df["feature"].isin(MARKET_FEATURES_FOCUS)]
    share = float(market["importance"].sum() / total)
    top_market = [
        {
            "feature": str(row["feature"]),
            "importance": float(row["importance"]),
            "rank": int(row["rank"]) if pd.notna(row.get("rank")) else None,
        }
        for _, row in market.sort_values("importance", ascending=False).head(10).iterrows()
    ]
    return {
        "available": True,
        "market_feature_share": share,
        "top_market_features": top_market,
    }


def metric_delta(g1: dict[str, object], g2: dict[str, object]) -> dict[str, object]:
    a1 = as_dict(g1.get("aggregate"))
    a2 = as_dict(g2.get("aggregate"))
    keys = ("win_auc", "pr_auc", "log_loss", "brier_score")
    delta: dict[str, float | None] = {}
    for key in keys:
        v1 = a1.get(key)
        v2 = a2.get(key)
        delta[key] = float(v2) - float(v1) if isinstance(v1, (int, float)) and isinstance(v2, (int, float)) else None
    return cast(dict[str, object], delta)
