"""Phase I1b legacy vs t6 比較ロジックのユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.layer1_t6_i1b_comparison import (
    HIGH_MARKET_SHARE_THRESHOLD,
    LOW_MARKET_SHARE_THRESHOLD,
    _importance_rank_delta,
    interpret_i1b_comparison,
)


def test_importance_rank_delta_market_features() -> None:
    """market 系特徴量の rank 変化が算出されること."""
    legacy_df = pd.DataFrame(
        {
            "feature": ["log_odds", "speed_trend_3r"],
            "importance": [300.0, 400.0],
            "rank": [2, 1],
        }
    )
    t6_df = pd.DataFrame(
        {
            "feature": ["log_odds", "speed_trend_3r"],
            "importance": [250.0, 420.0],
            "rank": [5, 1],
        }
    )
    rows = _importance_rank_delta(legacy_df, t6_df, features=("log_odds",))
    assert len(rows) == 1
    assert rows[0]["legacy_rank"] == 2
    assert rows[0]["t6_rank"] == 5
    assert rows[0]["rank_delta_t6_minus_legacy"] == 3


def test_interpret_i1b_hypothesis_a_legacy_high_t6_low() -> None:
    """legacy market share が高く t6 が低い場合は仮説 A となること."""
    result = interpret_i1b_comparison(
        legacy_market={"available": True, "mean_share": HIGH_MARKET_SHARE_THRESHOLD + 0.05},
        t6_market={"available": True, "mean_share": LOW_MARKET_SHARE_THRESHOLD - 0.01},
        performance_delta={"win_auc": -0.05},
    )
    assert result["primary_hypothesis"] == "A_t6_feature_or_information_weakness"


def test_interpret_i1b_hypothesis_b_both_low() -> None:
    """legacy/t6 とも market share が低い場合は仮説 B となること."""
    result = interpret_i1b_comparison(
        legacy_market={"available": True, "mean_share": LOW_MARKET_SHARE_THRESHOLD - 0.02},
        t6_market={"available": True, "mean_share": LOW_MARKET_SHARE_THRESHOLD - 0.01},
        performance_delta={"win_auc": -0.03},
    )
    assert result["primary_hypothesis"] == "B_non_market_model_structure"
