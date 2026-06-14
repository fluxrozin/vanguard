"""portfolio_no_bet_reason マッピングのユニットテスト."""

from __future__ import annotations

from vanguard.models.portfolio_no_bet_reason import (
    parse_portfolio_no_bet_reason_field,
    resolve_no_bet_reason_code,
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
