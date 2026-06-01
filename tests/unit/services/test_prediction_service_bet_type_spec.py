"""prediction_service の BetTypeSpec 配線テスト."""

from __future__ import annotations

from typing import Literal

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service

_StakingMode = Literal["fixed", "fractional_kelly", "halt"]


@pytest.fixture(autouse=True)
def _clear_bet_type_spec_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_BET_TYPE_SPEC", raising=False)


def _params(*, staking_mode: _StakingMode = "fixed") -> PortfolioParams:
    return PortfolioParams(
        staking_mode=staking_mode,
        fixed_bet_amount=200,
        kelly_fraction=0.125,
        kelly_bankroll=857_000,
        kelly_max_bet_per_ticket=5_000,
    )


def test_compute_bet_amount_off_ignores_bet_type(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "0")
    params = _params()
    assert prediction_service._compute_bet_amount(5.0, params=params, bet_type="show") == 200
    assert prediction_service._compute_bet_amount(5.0, params=params, bet_type="trifecta") == 200


def test_compute_bet_amount_on_applies_multiplier_by_bet_type(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    params = _params()
    assert prediction_service._compute_bet_amount(5.0, params=params, bet_type="show") == 300
    assert prediction_service._compute_bet_amount(5.0, params=params, bet_type="trifecta") == 200


def test_compute_bet_amount_kelly_zero_skips_multiplier(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "1")
    params = _params(staking_mode="fractional_kelly")
    amount = prediction_service._compute_bet_amount(
        1.01,
        params=params,
        p_hit=0.01,
        bet_type="show",
    )
    assert amount == 0
