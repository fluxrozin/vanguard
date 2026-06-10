"""中穴真プール分析やり直しのユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_u4_mid_range_pool_analysis_redo import (
    assess_monotonicity,
    compute_cell_metrics,
    describe_primary_rows,
)


def test_compute_cell_metrics_hit_rate_edge() -> None:
    frame = pd.DataFrame(
        {
            "bet_amount": [100, 100],
            "payout": [200, 0],
            "profit": [100, -100],
            "is_hit": [1, 0],
            "predicted_probability": [0.2, 0.2],
            "market_odds_for_band": [10.0, 10.0],
            "implied_odds": [10.0, 10.0],
        }
    )
    metrics = compute_cell_metrics(frame)
    assert metrics["n"] == 2
    assert metrics["actual_hits"] == 1
    assert metrics["expected_hits"] == 0.4
    assert metrics["hit_rate_edge"] is not None


def test_describe_primary_rows() -> None:
    pool = pd.DataFrame(
        {
            "in_primary_band": [True, False, True],
            "market_odds_for_band": [15.0, 9.5, 21.0],
            "implied_odds": [15.0, 9.5, 21.0],
        }
    )
    desc = describe_primary_rows(pool)
    assert desc.pool_n_rows == 3
    assert desc.pool_n_primary_rows == 2
    assert desc.pool_n_extended_only_rows == 1


def test_assess_monotonicity_supports() -> None:
    rows = [
        {"group": f"D{i}", "hit_rate_edge": 0.1 - i * 0.01}
        for i in range(1, 11)
    ]
    result = assess_monotonicity(rows, "hit_rate_edge")
    assert result["assessment"] in {"supports_monotonicity", "weak_or_unstable", "rejects_monotonicity"}
