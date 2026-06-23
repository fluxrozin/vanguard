"""COMP-P2 生存ゲートの単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_comp_p2_def03_survival_screen import (
    evaluate_survival_gates,
    reference_band_decimal,
)


def test_reference_band_decimal_defensive() -> None:
    low, high = reference_band_decimal("DEF-03-A")
    assert low == 0.10
    assert high == 0.14


def test_reference_band_decimal_defensive_sparse() -> None:
    low, high = reference_band_decimal("DEF-03-D")
    assert low == 0.08
    assert high == 0.12


def test_evaluate_survival_gates_independent_but_low_pr() -> None:
    tickets = pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3"],
            "race_date": ["2025-02-01", "2025-03-01", "2025-04-01"],
            "bet_amount": [100, 100, 100],
            "profit": [50, 60, 70],
            "bet_type": ["win", "win", "win"],
            "horse_number": [1, 2, 3],
        }
    )
    std = tickets.copy()
    std["race_id"] = ["r9", "r10", "r11"]
    result = evaluate_survival_gates(
        variant_id="DEF-03-A",
        trial_row={"trial": 0, "params": {}},
        full_metrics={
            "purchase_rate": 0.05,
            "roi_pct": 200.0,
            "total_profit_jpy": 1000,
            "n_bets": 120,
            "utility_pr_x_excess_roi": 5.0,
        },
        holdout_metrics={"roi_pct": 140.0, "purchase_rate": 0.05, "total_profit_jpy": 500, "n_bets": 40},
        full_purchased=tickets,
        standard_purchased=std,
    )
    gate_ids = {g["id"]: g["passed"] for g in result["gates"]["full_audit"]}
    assert gate_ids["G-SURV-1"] is True
    assert gate_ids["G-SURV-2"] is False
    assert gate_ids["G-SURV-5"] is True
    assert result["survived"] is False
