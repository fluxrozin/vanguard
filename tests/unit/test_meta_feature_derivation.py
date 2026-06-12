"""meta_feature_derivation のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.meta_feature_derivation import (
    META_TAU_FEATURE_COLUMNS,
    append_meta_derived_features,
    append_meta_minutes_before_features,
    meta_scores_from_pred_return,
)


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


def test_append_meta_minutes_before_features_from_applied() -> None:
    """applied_minutes_before から τ 派生列が付与されること."""
    df = pd.DataFrame(
        {
            "race_id": ["r1", "r1"],
            "horse_number": [1, 2],
            "pred_proba": [0.5, 0.3],
            "odds_t30": [2.0, 5.0],
            "applied_minutes_before": [20, 50],
        }
    )
    out = append_meta_minutes_before_features(df)
    for col in META_TAU_FEATURE_COLUMNS:
        assert col in out.columns
    assert int(out.loc[out["horse_number"] == 1, "minutes_before_snapshot"].iloc[0]) == 20
    assert int(out.loc[out["horse_number"] == 1, "tau_offset_from_t30_reference"].iloc[0]) == -10
    assert int(out.loc[out["horse_number"] == 1, "runtime_minutes_is_t30_band"].iloc[0]) == 1
    assert int(out.loc[out["horse_number"] == 2, "runtime_minutes_is_t60_band"].iloc[0]) == 1


def test_append_meta_derived_features_includes_tau_columns() -> None:
    """append_meta_derived_features が τ 列を含むこと."""
    df = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "pred_proba": [0.5],
            "odds_t30": [3.0],
            "applied_minutes_before": [30],
        }
    )
    out = append_meta_derived_features(df)
    assert "minutes_before_snapshot" in out.columns


def test_meta_scores_from_pred_return_is_non_negative() -> None:
    """Meta スコア写像が非負であること."""
    import numpy as np

    raw = np.array([-0.5, 0.0, 0.3])
    scores = meta_scores_from_pred_return(raw)
    assert (scores >= 0).all()
    assert scores.sum() > 0


def test_meta_scores_from_pred_return_are_not_probabilities() -> None:
    """M-10: 一様 pred_return でも正規化すると擬似一様だが校正勝率ではない."""
    import numpy as np

    raw = np.array([1.0, 1.0, 1.0])
    scores = meta_scores_from_pred_return(raw)
    normalized = scores / scores.sum()
    assert np.allclose(normalized, np.array([1 / 3, 1 / 3, 1 / 3]))
    assert not np.allclose(normalized, np.array([0.1, 0.2, 0.7]))
