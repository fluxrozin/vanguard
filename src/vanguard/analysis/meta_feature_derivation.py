"""メタモデル入力向けの派生特徴量を付与する.

``build_meta_dataset`` とリアルタイム Meta live で共通利用する。
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def append_meta_derived_features(merged: pd.DataFrame) -> pd.DataFrame:
    """pred_proba・odds_t30 を含む DataFrame にメタ派生列を付与する.

    Args:
        merged: 必須列 ``race_id``, ``horse_number``, ``pred_proba``, ``odds_t30``。
            任意で ``race_date``, ``popularity``, ``course_cd`` 等。

    Returns:
        派生列を付与したコピー。
    """
    out = merged.copy()
    out["implied_prob"] = 1.0 / out["odds_t30"]
    out["confidence_gap"] = out["pred_proba"] - out["implied_prob"]
    out["base_ev"] = out["pred_proba"] * out["odds_t30"]

    if "race_date" in out.columns:
        race_dates = pd.to_datetime(out["race_date"], errors="coerce")
        out["month"] = race_dates.dt.month
    else:
        out["month"] = 0

    out["pred_rank"] = out.groupby("race_id")["pred_proba"].rank(method="min", ascending=False)
    out["base_pred_proba_rank"] = out["pred_rank"]
    out["odds_rank_t30"] = out.groupby("race_id")["odds_t30"].rank(method="min", ascending=True)
    out["odds_rank"] = out["odds_rank_t30"]
    out["rank_gap"] = out["pred_rank"] - out["odds_rank_t30"]
    out["odds_t30_log"] = np.log1p(out["odds_t30"].clip(lower=0.0))
    out["confidence_gap_rank_pct"] = out.groupby("race_id")["confidence_gap"].rank(
        method="average", pct=True, ascending=False
    )
    out["implied_prob_rank_pct"] = out.groupby("race_id")["implied_prob"].rank(
        method="average", pct=True, ascending=False
    )
    out["base_ev_rank_pct"] = out.groupby("race_id")["base_ev"].rank(method="average", pct=True, ascending=False)
    out["race_confidence_gap_max"] = out.groupby("race_id")["confidence_gap"].transform("max")
    out["gap_to_race_confidence_gap_max"] = out["race_confidence_gap_max"] - out["confidence_gap"]
    out["race_confidence_gap_p75"] = out.groupby("race_id")["confidence_gap"].transform(lambda s: s.quantile(0.75))
    out["race_confidence_gap_p90"] = out.groupby("race_id")["confidence_gap"].transform(lambda s: s.quantile(0.90))
    pred_std = out.groupby("race_id")["pred_proba"].transform(lambda s: s.std(ddof=0)).replace(0.0, np.nan)
    race_pred_mean = out.groupby("race_id")["pred_proba"].transform("mean")
    out["pred_proba_zscore_race"] = ((out["pred_proba"] - race_pred_mean) / pred_std).fillna(0.0)
    gap_std = out.groupby("race_id")["confidence_gap"].transform(lambda s: s.std(ddof=0)).replace(0.0, np.nan)
    out["confidence_gap_zscore_race"] = (
        (out["confidence_gap"] - out.groupby("race_id")["confidence_gap"].transform("mean")) / gap_std
    ).fillna(0.0)
    top2 = out.groupby("race_id")["confidence_gap"].nlargest(2).reset_index(level=0)
    top2_spread = top2.groupby("race_id")["confidence_gap"].agg(
        lambda s: float(s.iloc[0] - s.iloc[1]) if len(s) >= 2 else 0.0
    )
    out = out.merge(top2_spread.rename("race_confidence_gap_top2_spread"), on="race_id", how="left")
    out["race_confidence_gap_top2_spread"] = out["race_confidence_gap_top2_spread"].fillna(0.0)
    out["race_implied_prob_std"] = out.groupby("race_id")["implied_prob"].transform(lambda s: s.std(ddof=0)).fillna(0.0)
    race_implied_prob_mean = out.groupby("race_id")["implied_prob"].transform("mean")
    out["race_odds_cv"] = (out["race_implied_prob_std"] / race_implied_prob_mean.replace(0.0, np.nan)).fillna(0.0)
    if "venue_cd" not in out.columns and "course_cd" in out.columns:
        out["venue_cd"] = out["course_cd"]
    if "popularity" in out.columns:
        pop = pd.to_numeric(out["popularity"], errors="coerce")
        out["loss_domain_odds5to10_pop4to6"] = (
            (out["odds_t30"] >= 5.0) & (out["odds_t30"] < 10.0) & (pop >= 4.0) & (pop <= 6.0)
        ).astype(int)
    else:
        out["loss_domain_odds5to10_pop4to6"] = 0
    return out


def meta_scores_from_pred_return(pred_return: np.ndarray) -> np.ndarray:
    """Meta 回帰出力を Portfolio 用の非負スコアに写像する."""
    shifted = pred_return - float(np.min(pred_return)) + 1e-6
    return shifted
