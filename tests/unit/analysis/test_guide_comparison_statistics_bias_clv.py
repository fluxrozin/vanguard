"""guide_comparison_statistics の DSR/PBSR · CLV テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.guide_comparison_statistics import build_guide_comparison_statistics, compute_clv_summary


def test_build_guide_comparison_statistics_includes_selection_bias() -> None:
    purchased = {
        "standard": pd.DataFrame(
            {
                "race_date": ["2025-01-01", "2025-01-02", "2025-01-03"],
                "profit": [100.0, -50.0, 200.0],
                "bet_amount": [1000, 1000, 1000],
                "race_id": ["r1", "r2", "r3"],
                "odds_at_decision": [4.0, 5.0, 3.0],
                "final_odds": [3.5, 5.5, 2.8],
            }
        ),
        "focus": pd.DataFrame(
            {
                "race_date": ["2025-01-01", "2025-01-02"],
                "profit": [80.0, -30.0],
                "bet_amount": [800, 800],
                "race_id": ["r1", "r2"],
                "odds_at_decision": [4.2, 4.8],
                "final_odds": [4.0, 5.0],
            }
        ),
    }
    stats = build_guide_comparison_statistics(purchased, slot_labels={"standard": "標準", "focus": "集中"})
    bias = stats["selection_bias"]
    assert bias["available"] is True
    assert bias["n_trials"] == 2
    assert "deflated_sharpe_ratio" in bias
    clv = stats["clv_summary"]
    assert clv["available"] is True
    assert clv["n_valid_rows"] == 5


def test_compute_clv_summary_unavailable_without_columns() -> None:
    purchased = {
        "standard": pd.DataFrame({"race_date": ["2025-01-01"], "profit": [10.0], "bet_amount": [100]}),
    }
    summary = compute_clv_summary(purchased)
    assert summary["available"] is False
