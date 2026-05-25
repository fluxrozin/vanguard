"""meta_feature_derivation のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.meta_feature_derivation import append_meta_derived_features, meta_scores_from_pred_return


def test_append_meta_derived_features_adds_rank_columns() -> None:
    """派生列がレース内で付与されること."""
    df = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r1"],
            "horse_number": [1, 2, 3],
            "pred_proba": [0.5, 0.3, 0.2],
            "odds_t30": [2.0, 5.0, 10.0],
            "race_date": ["2026-05-01", "2026-05-01", "2026-05-01"],
        }
    )
    out = append_meta_derived_features(df)
    assert "confidence_gap" in out.columns
    assert "pred_rank" in out.columns
    assert int(out.loc[out["horse_number"] == 1, "pred_rank"].iloc[0]) == 1


def test_meta_scores_from_pred_return_is_non_negative() -> None:
    """Meta スコア写像が非負であること."""
    import numpy as np

    raw = np.array([-0.5, 0.0, 0.3])
    scores = meta_scores_from_pred_return(raw)
    assert (scores >= 0).all()
    assert scores.sum() > 0
