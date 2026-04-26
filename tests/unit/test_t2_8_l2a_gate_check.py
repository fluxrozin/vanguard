"""`t2_8_l2a_gate_check` のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.t2_8_l2a_gate_check import enforced_types_fail, evaluate_bet_type_gates


def test_enforced_core_three_pass_on_synthetic() -> None:
    """主軸3券が母数・ROI・slip・安定を満たす合成例。"""
    rows_data: list[dict[str, object]] = []
    for _ in range(500):
        rows_data.append(
            {
                "bet_type": "exacta",
                "window": "p44_early",
                "bet_amount": 100,
                "profit": 50.0,
                "profit_slip_3pct": 30.0,
            },
        )
    for _ in range(400):
        rows_data.append(
            {
                "bet_type": "exacta",
                "window": "p44_late",
                "bet_amount": 100,
                "profit": 40.0,
                "profit_slip_3pct": 20.0,
            },
        )
    df = pd.DataFrame(rows_data)
    rows = evaluate_bet_type_gates(df, min_n=400)
    fail, _ = enforced_types_fail(
        rows,
        ("exacta",),
        min_n=400,
        require_slip=True,
        check_stability=True,
    )
    assert not fail


def test_enforced_fails_when_slip_below_one() -> None:
    """slip が 1 未満なら enforce で失敗する。"""
    rows_data: list[dict[str, object]] = []
    for _ in range(500):
        rows_data.append(
            {
                "bet_type": "show",
                "window": "p44_early",
                "bet_amount": 1000,
                "profit": 100.0,
                "profit_slip_3pct": -500.0,
            },
        )
    for _ in range(500):
        rows_data.append(
            {
                "bet_type": "show",
                "window": "p44_late",
                "bet_amount": 1000,
                "profit": 100.0,
                "profit_slip_3pct": -500.0,
            },
        )
    df = pd.DataFrame(rows_data)
    rows = evaluate_bet_type_gates(df, min_n=400)
    fail, reasons = enforced_types_fail(
        rows,
        ("show",),
        min_n=400,
        require_slip=True,
        check_stability=True,
    )
    assert fail
    assert reasons
