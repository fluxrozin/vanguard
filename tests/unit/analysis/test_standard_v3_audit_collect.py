"""standard_v3_audit_collect のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.standard_v3_audit_collect import (
    SKIP_PURCHASE_STATUS_BELOW_EV,
    SKIP_PURCHASE_STATUS_EXECUTABLE,
    assign_ev_band,
    filter_skipped_below_ev,
    filter_skipped_executable_not_selected,
)


def test_bet_type_label_ja() -> None:
    assert bet_type_label_ja("exacta") == "馬単"
    assert bet_type_label_ja("win") == "単勝"


def test_assign_ev_band() -> None:
    assert assign_ev_band(0.75) == "0.80未満"
    assert assign_ev_band(0.95) == "0.80-1.00"
    assert assign_ev_band(1.05) == "1.00-1.10"
    assert assign_ev_band(1.30) == "1.25以上"


def test_filter_skipped_by_purchase_status() -> None:
    """below_ev と executable_not_selected が purchase_status で分離できること."""
    df = pd.DataFrame(
        {
            "purchase_status": [
                SKIP_PURCHASE_STATUS_BELOW_EV,
                SKIP_PURCHASE_STATUS_EXECUTABLE,
            ],
            "skip_reason": ["期待値不足", "選抜未採用"],
            "bet_amount": [100, 200],
            "payout": [0, 0],
            "profit": [-100, -200],
            "is_hit": [0, 0],
        }
    )
    assert len(filter_skipped_below_ev(df)) == 1
    assert len(filter_skipped_executable_not_selected(df)) == 1
