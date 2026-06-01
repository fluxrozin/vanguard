"""BetTypeSpec (C#25) の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest

from vanguard.analysis.bet_type_spec import (
    MIN_STAKE_JPY,
    STAKE_UNIT_MULTIPLIER_V1,
    apply_bet_type_spec_if_enabled,
    apply_bet_type_spec_race_stake_profile,
    apply_stake_unit_multiplier,
    is_bet_type_spec_budget_neutral_enabled,
    is_bet_type_spec_enabled,
    stake_unit_multiplier,
)
from vanguard.models.prediction import ALL_BET_TYPES, BetType


@pytest.fixture(autouse=True)
def _clear_bet_type_spec_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_BET_TYPE_SPEC", raising=False)


@pytest.mark.parametrize("bet_type", ALL_BET_TYPES)
def test_stake_unit_multiplier_v1_table_covers_all_bet_types(bet_type: BetType) -> None:
    assert stake_unit_multiplier(bet_type) == STAKE_UNIT_MULTIPLIER_V1[bet_type]


def test_stake_unit_multiplier_unknown_bet_type_raises() -> None:
    with pytest.raises(ValueError, match="未知の bet_type"):
        stake_unit_multiplier(cast(BetType, "place"))


@pytest.mark.parametrize(
    ("base_jpy", "bet_type", "expected"),
    [
        (200, "show", 300),
        (200, "trifecta", 200),
        (150, "win", 200),
        (50, "wide", 100),
        (0, "win", 0),
    ],
)
def test_apply_stake_unit_multiplier_rounds_and_clamps(
    base_jpy: int,
    bet_type: str,
    expected: int,
) -> None:
    assert apply_stake_unit_multiplier(base_jpy, cast(BetType, bet_type)) == expected


def test_apply_bet_type_spec_if_enabled_off_preserves_base(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "0")
    assert not is_bet_type_spec_enabled()
    assert apply_bet_type_spec_if_enabled(500, "show") == 500


def test_apply_bet_type_spec_if_enabled_on_applies_multiplier(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    assert is_bet_type_spec_enabled()
    assert apply_bet_type_spec_if_enabled(200, "show") == 300


def test_apply_bet_type_spec_if_enabled_respects_max_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    assert apply_bet_type_spec_if_enabled(10_000, "show", max_cap_jpy=500) == 500


def test_apply_bet_type_spec_if_enabled_skips_when_base_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    assert apply_bet_type_spec_if_enabled(0, "show") == 0


def test_apply_bet_type_spec_if_enabled_without_bet_type_skips_multiplier(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    assert apply_bet_type_spec_if_enabled(400, None) == 400


def test_min_stake_jpy_matches_jra_unit() -> None:
    assert MIN_STAKE_JPY == 100


def test_budget_neutral_disabled_without_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "0")
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", "1")
    assert not is_bet_type_spec_budget_neutral_enabled()


def test_budget_neutral_preserves_race_total(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", "1")
    tickets = pd.DataFrame(
        {
            "bet_type": ["win", "show", "wide"],
            "bet_amount": [2000, 2000, 1000],
        }
    )
    out = apply_bet_type_spec_race_stake_profile(
        tickets,
        kelly_max_bet_per_ticket=5000,
        max_bet_per_race=5000,
    )
    assert int(out["bet_amount"].sum()) == 5000
    assert (out["bet_amount"] != tickets["bet_amount"]).any()


def test_budget_neutral_off_uses_race_cap_not_baseline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    monkeypatch.delenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", raising=False)
    tickets = pd.DataFrame({"bet_type": ["show"], "bet_amount": [4000]})
    out = apply_bet_type_spec_race_stake_profile(
        tickets,
        kelly_max_bet_per_ticket=5000,
        max_bet_per_race=3000,
    )
    assert int(out["bet_amount"].sum()) <= 3000
