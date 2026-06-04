"""指南書 §6 複数系比較統計の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.guide_comparison_statistics import (
    benjamini_hochberg_q,
    bet_overlap_metrics,
    bet_selection_keys,
    build_guide_comparison_statistics,
    pearson_return_correlation,
    roi_z_test_one_system,
)


def _tickets(
    rows: list[tuple[str, str, int, int, str, int, int, int]],
) -> pd.DataFrame:
    """race_id, race_date, bet_amount, profit, bet_type, h1, h2, h3."""
    return pd.DataFrame(
        [
            {
                "race_id": r[0],
                "race_date": r[1],
                "bet_amount": r[2],
                "profit": r[3],
                "bet_type": r[4],
                "horse_number": r[5],
                "horse_number_2": r[6],
                "horse_number_3": r[7],
            }
            for r in rows
        ]
    )


def test_benjamini_hochberg_q_orders() -> None:
    q = benjamini_hochberg_q([0.01, 0.04, 0.03])
    assert q[0] is not None
    assert q[0] <= 0.05
    assert all(x is None or x <= 1.0 for x in q)


def test_bet_overlap_and_correlation() -> None:
    a = _tickets(
        [
            ("R1", "2024-01-01", 1000, 500, "win", 1, 0, 0),
            ("R2", "2024-01-02", 1000, -1000, "win", 2, 0, 0),
        ]
    )
    b = _tickets(
        [
            ("R1", "2024-01-01", 1000, 500, "win", 1, 0, 0),
            ("R3", "2024-02-01", 1000, 200, "win", 3, 0, 0),
        ]
    )
    keys_a = bet_selection_keys(a)
    keys_b = bet_selection_keys(b)
    ov = bet_overlap_metrics(keys_a, keys_b)
    assert ov["overlap_n"] == 1
    assert ov["overlap_pct_of_a"] == 0.5
    corr = pearson_return_correlation(a, b)
    assert corr is not None
    assert -1.0 <= corr <= 1.0


def test_build_guide_comparison_statistics_smoke() -> None:
    base = _tickets(
        [
            ("R1", "2024-01-01", 1000, -200, "win", 1, 0, 0),
            ("R2", "2024-02-01", 1000, -300, "win", 2, 0, 0),
            ("R3", "2024-03-01", 1000, 100, "win", 3, 0, 0),
        ]
    )
    other = _tickets(
        [
            ("R1", "2024-01-01", 1000, -100, "win", 1, 0, 0),
            ("R4", "2024-04-01", 1000, -400, "win", 4, 0, 0),
            ("R5", "2024-05-01", 1000, 50, "win", 5, 0, 0),
        ]
    )
    stats = build_guide_comparison_statistics(
        {"s1": base, "s2": other},
        slot_labels={"s1": "系1", "s2": "系2"},
        by_window={
            "2024_2025": [
                {"key": "s1", "roi": 0.9, "total_profit": -400, "purchase_rate": 0.1, "n_bet_races": 3},
                {"key": "s2", "roi": 0.85, "total_profit": -450, "purchase_rate": 0.1, "n_bet_races": 3},
            ],
        },
        n_bootstrap=200,
    )
    assert stats["n_systems"] == 2
    assert len(stats["pairwise"]) == 1
    assert stats["diebold_mariano"]["available"] is False
    holdout = stats["holdout_proxy"]
    assert isinstance(holdout, dict)
    holdout_rows = holdout.get("rows", [])
    assert isinstance(holdout_rows, list)
    assert len(holdout_rows) == 2


def test_roi_z_test_available() -> None:
    t = _tickets([("R1", "2024-01-01", 1000, -100, "win", 1, 0, 0)])
    out = roi_z_test_one_system(t)
    assert out["available"] is True
    assert out["n_races"] == 1
