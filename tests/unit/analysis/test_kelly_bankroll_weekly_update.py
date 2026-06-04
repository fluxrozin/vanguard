"""Kelly bankroll 週次更新 (m-P3)."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams, update_kelly_bankroll_from_weekly_pnl


def test_update_kelly_bankroll_respects_floor() -> None:
    params = PortfolioParams(kelly_bankroll=100_000)
    updated = update_kelly_bankroll_from_weekly_pnl(params, -80_000, floor_ratio=0.5)
    assert updated.kelly_bankroll == 50_000


def test_update_kelly_bankroll_adds_positive_pnl() -> None:
    params = PortfolioParams(kelly_bankroll=100_000)
    updated = update_kelly_bankroll_from_weekly_pnl(params, 5_000)
    assert updated.kelly_bankroll == 105_000
