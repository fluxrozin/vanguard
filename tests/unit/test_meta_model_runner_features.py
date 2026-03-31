from __future__ import annotations

import pandas as pd

from vanguard.analysis.meta_model_runner import _build_feature_columns


def test_build_feature_columns_excludes_post_race_confirmed_odds() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2026-03-29"],
            "target_win": [1],
            "raw_return": [0.5],
            "target_return": [0.5],
            "is_profitable_bet": [1],
            "odds_t30": [4.2],
            "odds_confirmed": [3.8],
            "pred_proba": [0.2],
        }
    )

    features = _build_feature_columns(df, target_col="target_return", aux_target_col="is_profitable_bet")

    assert "odds_t30" in features
    assert "pred_proba" in features
    assert "odds_confirmed" not in features


def test_build_feature_columns_keeps_only_numeric_non_excluded_columns() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["r1"],
            "horse_number": [1],
            "race_date": ["2026-03-29"],
            "target_win": [0],
            "raw_return": [-1.0],
            "target_return": [-1.0],
            "is_profitable_bet": [0],
            "pred_rank": [2],
            "sc_comment": ["good"],
        }
    )

    features = _build_feature_columns(df, target_col="target_return", aux_target_col="is_profitable_bet")

    assert features == ["pred_rank"]
