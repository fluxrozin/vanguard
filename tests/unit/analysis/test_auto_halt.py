"""auto-halt トリガの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.auto_halt import (
    AutoHaltHistory,
    auto_halt_check,
    build_auto_halt_history_from_bet_rows,
    build_auto_halt_precheck_audit,
    count_consecutive_losses,
    load_auto_halt_history_from_mvp_weekly,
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
    """resolve_staking_mode_with_auto_halt はレガシー (監視専用化後の週次経路では未使用)."""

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


class TestBuildAutoHaltPrecheckAudit:
    def test_monitoring_only_does_not_imply_halt_mode(self) -> None:
        history = AutoHaltHistory(bet_wins=[False] * 20)
        audit = build_auto_halt_precheck_audit(
            week_label="2026w22",
            variant_label="primary",
            history=history,
            staking_mode_for_simulation="fractional_kelly",
        )
        assert audit["monitoring_only"] is True
        assert audit["should_halt"] is True
        assert audit["staking_mode_for_simulation"] == "fractional_kelly"
        assert audit["status"] == "halt"


class TestBuildAutoHaltHistoryFromBetRows:
    def test_appends_to_base(self) -> None:
        base = AutoHaltHistory(bet_wins=[True], bet_rois=[1.2], equity_curve=[1.0, 1.1])
        extended = build_auto_halt_history_from_bet_rows(
            [{"bet_amount": "1000", "profit": "-1000"}],
            weekly_roi=0.8,
            base=base,
        )
        assert len(extended.bet_wins) == 2
        assert extended.bet_wins[-1] is False
        assert extended.weekly_roi == 0.8


class TestLoadAutoHaltHistoryFromMvpWeekly:
    def test_loads_prior_weeks_only(self, tmp_path: Path) -> None:
        import json

        monitoring_dir = tmp_path / "mvp_weekly"
        monitoring_dir.mkdir()
        (monitoring_dir / "2026w10_portfolio_bets.csv").write_text(
            "bet_amount,profit,is_hit\n1000,-1000,0\n",
            encoding="utf-8",
        )
        (monitoring_dir / "2026w11_portfolio_bets.csv").write_text(
            "bet_amount,profit,is_hit\n1000,500,1\n",
            encoding="utf-8",
        )
        progress_path = monitoring_dir / "progress.json"
        progress_path.write_text(
            json.dumps(
                {
                    "entries": [
                        {"week_label": "2026w10", "roi_proxy_corrected": 0.65},
                        {"week_label": "2026w11", "roi_proxy_corrected": 1.05},
                        {"week_label": "2026w12", "roi_proxy_corrected": 1.10},
                    ]
                }
            ),
            encoding="utf-8",
        )

        history = load_auto_halt_history_from_mvp_weekly(
            monitoring_dir=monitoring_dir,
            progress_path=progress_path,
            before_week_label="2026w12",
        )
        assert len(history.bet_wins) == 2
        assert history.weekly_roi == pytest.approx(1.05)

    def test_excludes_play_mode_rows(self, tmp_path: Path) -> None:
        import json

        monitoring_dir = tmp_path / "mvp_weekly"
        monitoring_dir.mkdir()
        (monitoring_dir / "2026w10_portfolio_bets.csv").write_text(
            "bet_amount,profit,is_hit,session_mode\n1000,-1000,0,pro\n2000,-2000,0,play\n",
            encoding="utf-8",
        )
        progress_path = monitoring_dir / "progress.json"
        progress_path.write_text(
            json.dumps({"entries": [{"week_label": "2026w10", "roi_proxy_corrected": 0.8}]}),
            encoding="utf-8",
        )

        history = load_auto_halt_history_from_mvp_weekly(
            monitoring_dir=monitoring_dir,
            progress_path=progress_path,
            before_week_label="2026w11",
        )
        assert len(history.bet_wins) == 1
        assert history.bet_wins[0] is False
