"""portfolio_no_bet_reason マッピングのユニットテスト."""

from __future__ import annotations

from vanguard.models.portfolio_no_bet_reason import (
    is_unanalyzable_no_bet_reason,
    parse_portfolio_no_bet_reason_field,
    resolve_no_bet_reason_code,
    resolve_race_level_primary_token,
)


def test_resolve_race_type_skip_priority() -> None:
    assert (
        resolve_no_bet_reason_code(
            gate_reasons=(),
            portfolio_tokens=("min_race_ev", "race_type_skip"),
        )
        == "RACE_TYPE_SKIP"
    )


def test_resolve_race_type_skip_over_feature_missing() -> None:
    assert (
        resolve_no_bet_reason_code(
            gate_reasons=("skip_if_feature_missing_rate_gt", "race_type_skip"),
        )
        == "RACE_TYPE_SKIP"
    )


def test_resolve_single_race_profit_gate() -> None:
    assert resolve_no_bet_reason_code(gate_reasons=("min_total_expected_profit_jpy",)) == "SINGLE_RACE_PROFIT_GATE"


def test_parse_portfolio_no_bet_reason_field() -> None:
    tokens = parse_portfolio_no_bet_reason_field("win:allocation_zero|show:min_confidence_gap")
    assert tokens == ("allocation_zero", "min_confidence_gap")
    assert resolve_no_bet_reason_code(portfolio_tokens=tokens) == "ALLOCATION_ZERO"


def test_resolve_staking_halt_priority() -> None:
    assert (
        resolve_no_bet_reason_code(
            gate_reasons=("min_race_ev", "staking_halt"),
        )
        == "STAKING_HALT"
    )


def test_resolve_defaults_to_ev_below() -> None:
    assert resolve_no_bet_reason_code() == "EV_BELOW_THRESHOLD"


def test_is_unanalyzable_no_bet_reason() -> None:
    assert is_unanalyzable_no_bet_reason("RACE_TYPE_SKIP") is True
    assert is_unanalyzable_no_bet_reason("STAKING_HALT") is True
    assert is_unanalyzable_no_bet_reason("MIN_CONFIDENCE_GAP") is False
    assert is_unanalyzable_no_bet_reason("EV_BELOW_THRESHOLD") is False
    assert is_unanalyzable_no_bet_reason(None) is False


def test_resolve_race_level_primary_prefers_gap_over_allocation() -> None:
    """レース単位監視では予測差を配分ゼロより先に主因とする."""
    assert (
        resolve_race_level_primary_token(
            "win:allocation_zero|show:min_confidence_gap",
            decision="NO_BET",
        )
        == "min_confidence_gap"
    )


def test_resolve_race_level_primary_bet() -> None:
    assert resolve_race_level_primary_token("", decision="BET") == "BET"
