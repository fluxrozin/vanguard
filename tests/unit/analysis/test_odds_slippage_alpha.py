"""券種別 effective alpha (M-S1)."""

from __future__ import annotations

from vanguard.analysis.odds_slippage_alpha import (
    DEFAULT_EFFECTIVE_ALPHA_BY_BET_TYPE,
    effective_alpha_for_bet_type,
)


def test_trifecta_alpha_matches_portfolio_slippage() -> None:
    assert effective_alpha_for_bet_type("trifecta") == DEFAULT_EFFECTIVE_ALPHA_BY_BET_TYPE["trifecta"]
    assert abs(effective_alpha_for_bet_type("trifecta") - 0.92) < 1e-9


def test_win_alpha_is_097() -> None:
    assert abs(effective_alpha_for_bet_type("win") - 0.97) < 1e-9
