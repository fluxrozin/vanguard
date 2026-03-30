"""portfolio_simulator の見送り理由フォーマットテスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import _format_no_bet_reason


def test_format_no_bet_reason_prefixes_all_bet_types_by_default() -> None:
    """券種未指定時は全券種へ理由が付与されること."""
    out = _format_no_bet_reason(reason_codes=["min_race_ev"])
    expected = (
        "win:min_race_ev|show:min_race_ev|wide:min_race_ev"
        "|quinella:min_race_ev|exacta:min_race_ev"
        "|trio:min_race_ev|trifecta:min_race_ev"
    )
    assert out == expected


def test_format_no_bet_reason_uses_provided_bet_types() -> None:
    """券種指定時は対象券種のみへ理由が付与されること."""
    out = _format_no_bet_reason(
        reason_codes=["allocation_zero", "min_confidence_gap"],
        bet_types=["show", "wide"],
    )
    assert out == ("show:allocation_zero|show:min_confidence_gap|wide:allocation_zero|wide:min_confidence_gap")
