"""auto-halt トリガの単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.auto_halt import (
    AutoHaltHistory,
    auto_halt_check,
    count_consecutive_losses,
    resolve_staking_mode_with_auto_halt,
    rolling_drawdown,
    rolling_roi,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams


class TestCountConsecutiveLosses:
    def test_empty(self) -> None:
        assert count_consecutive_losses([]) == 0

    def test_trailing_wins_reset(self) -> None:
        assert count_consecutive_losses([False, False, True, False]) == 1

    def test_twenty_losses(self) -> None:
        assert count_consecutive_losses([False] * 20) == 20


class TestRollingRoi:
    def test_insufficient_window(self) -> None:
        assert rolling_roi([0.9] * 49, window=50) is None

    def test_boundary_halt(self) -> None:
        assert rolling_roi([0.84] * 50, window=50) == pytest.approx(0.84)

    def test_boundary_ok(self) -> None:
        assert rolling_roi([0.86] * 50, window=50) == pytest.approx(0.86)


class TestAutoHaltCheck:
    def test_consecutive_losses_20_triggers_halt(self) -> None:
        history = AutoHaltHistory(bet_wins=[False] * 20)
        result = auto_halt_check(history)
        assert result.should_halt is True
        assert "consecutive_losses_20" in result.triggered
        assert result.status == "halt"

    def test_consecutive_losses_19_no_halt(self) -> None:
        history = AutoHaltHistory(bet_wins=[False] * 19)
        result = auto_halt_check(history)
        assert result.should_halt is False

    def test_rolling_50_roi_below_threshold(self) -> None:
        history = AutoHaltHistory(bet_rois=[0.84] * 50, equity_curve=[100.0] * 50)
        result = auto_halt_check(history)
        assert result.should_halt is True
        assert "rolling_50_roi_below_0_85" in result.triggered

    def test_rolling_50_roi_above_threshold(self) -> None:
        history = AutoHaltHistory(bet_rois=[0.86] * 50, equity_curve=[100.0] * 50)
        result = auto_halt_check(history)
        assert "rolling_50_roi_below_0_85" not in result.triggered
        assert result.should_halt is False

    def test_weekly_roi_warn(self) -> None:
        history = AutoHaltHistory(weekly_roi=0.69)
        result = auto_halt_check(history)
        assert result.status == "warn"
        assert result.should_halt is False
        assert "weekly_roi_below_0_7" in result.triggered

    def test_weekly_roi_ok(self) -> None:
        history = AutoHaltHistory(weekly_roi=0.71)
        result = auto_halt_check(history)
        assert result.status == "active"
        assert "weekly_roi_below_0_7" not in result.triggered


class TestRollingDrawdown:
    def test_deep_drawdown_triggers(self) -> None:
        curve = [100.0] + [70.0] * 99
        dd = rolling_drawdown(curve, window=100)
        assert dd is not None
        assert dd <= -0.25


class TestResolveStakingMode:
    def test_halt_overrides_fractional_kelly(self) -> None:
        params = PortfolioParams(staking_mode="fractional_kelly")
        history = AutoHaltHistory(bet_wins=[False] * 20)
        resolved, result = resolve_staking_mode_with_auto_halt(params, history)
        assert result.should_halt is True
        assert resolved.staking_mode == "halt"

    def test_active_keeps_mode(self) -> None:
        params = PortfolioParams(staking_mode="fixed")
        history = AutoHaltHistory(bet_wins=[True, False])
        resolved, result = resolve_staking_mode_with_auto_halt(params, history)
        assert resolved.staking_mode == "fixed"
        assert result.status == "active"
