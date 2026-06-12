"""M-14: live 推奨額への guardrail_multiplier 配線."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service


def test_apply_live_guardrail_multiplier_halves_1000_to_500() -> None:
    """§G / M-14: multiplier=0.5 が推奨額 1000 円を 500 円へ縮小する."""
    params = PortfolioParams(fixed_bet_amount=1000, guardrail_multiplier=0.5)
    assert prediction_service._apply_live_guardrail_multiplier(1000, params=params) == 500


def test_apply_live_guardrail_multiplier_skips_when_unity() -> None:
    params = PortfolioParams(fixed_bet_amount=1000, guardrail_multiplier=1.0)
    assert prediction_service._apply_live_guardrail_multiplier(1000, params=params) == 1000


def test_apply_live_guardrail_multiplier_floors_below_100_to_zero() -> None:
    params = PortfolioParams(fixed_bet_amount=150, guardrail_multiplier=0.5)
    assert prediction_service._apply_live_guardrail_multiplier(150, params=params) == 0


def test_compute_bet_amount_applies_guardrail_multiplier_end_to_end() -> None:
    """_compute_bet_amount 経路で shrink が live 推奨額に到達する (M-14)."""
    params = PortfolioParams(
        fixed_bet_amount=1000,
        guardrail_multiplier=0.5,
        staking_mode="fixed",
        high_odds_threshold=999.0,
    )
    amount = prediction_service._compute_bet_amount(2.0, params=params, p_hit=None)
    assert amount == 500
