"""Meta 学習特徴から確定人気 popularity を除外するテスト (M-6 / §G-7)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.meta_model_optimizer import _build_feature_columns as _build_feature_columns_optimizer
from vanguard.analysis.meta_model_runner import _build_feature_columns


def test_build_feature_columns_excludes_confirmed_popularity() -> None:
    """§G-7: popularity 列があっても特徴量候補に含まれないこと."""
    df = pd.DataFrame(
        {
            "race_id": ["r1", "r2"],
            "horse_number": [1, 2],
            "race_date": ["2024-01-01", "2024-01-02"],
            "target_win": [1, 0],
            "raw_return": [2.0, 0.0],
            "popularity": [1, 5],
            "pred_proba": [0.2, 0.1],
            "odds_t30": [3.0, 8.0],
        }
    )
    cols = _build_feature_columns(df, target_col="meta_target", aux_target_col="meta_aux")
    assert "popularity" not in cols
    assert "pred_proba" in cols
    assert "odds_t30" in cols


def test_optimizer_build_feature_columns_excludes_confirmed_popularity() -> None:
    """meta_model_optimizer 側も popularity を除外すること."""
    df = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2024-01-01"],
            "target_win": [1],
            "raw_return": [2.0],
            "popularity": [3],
            "feature_a": [0.5],
        }
    )
    cols = _build_feature_columns_optimizer(df, target_col="meta_target", aux_target_col="meta_aux")
    assert "popularity" not in cols
    assert "feature_a" in cols
