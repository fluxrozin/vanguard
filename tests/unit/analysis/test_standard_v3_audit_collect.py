"""standard_v3_audit_collect のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.standard_v3_audit_collect import assign_ev_band


def test_bet_type_label_ja() -> None:
    assert bet_type_label_ja("exacta") == "馬単"
    assert bet_type_label_ja("win") == "単勝"


def test_assign_ev_band() -> None:
    assert assign_ev_band(0.75) == "0.80未満"
    assert assign_ev_band(0.95) == "0.80-1.00"
    assert assign_ev_band(1.05) == "1.00-1.10"
    assert assign_ev_band(1.30) == "1.25以上"
