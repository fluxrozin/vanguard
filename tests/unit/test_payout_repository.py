"""payout_repository の補助関数検証."""

from __future__ import annotations

from vanguard.repositories.payout_repository import _coerce_payout_amount


def test_coerce_payout_amount_none_is_zero() -> None:
    assert _coerce_payout_amount(None) == 0
    assert _coerce_payout_amount(120) == 120
