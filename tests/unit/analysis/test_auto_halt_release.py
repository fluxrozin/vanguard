"""auto_halt 解除記録と equity_curve 構築のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.auto_halt import (
    AutoHaltReleaseRecord,
    build_auto_halt_history_from_bet_rows,
    validate_halt_release,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams


def test_validate_halt_release_requires_audit_fields() -> None:
    """解除記録に担当者とレビュー記述が必要であること."""
    ok = AutoHaltReleaseRecord(
        released_at="2026-06-04T12:00:00+00:00",
        released_by="ops@example.com",
        triggered_names=("consecutive_losses_20",),
        review_note="合議完了",
    )
    assert validate_halt_release(ok) is True

    missing = AutoHaltReleaseRecord(
        released_at="2026-06-04T12:00:00+00:00",
        released_by="",
        triggered_names=(),
        review_note="",
    )
    assert validate_halt_release(missing) is False


def test_build_auto_halt_history_uses_absolute_bankroll_pnl() -> None:
    """equity_curve が参照バンクロール起点で絶対損益を累積すること."""
    ref = 100_000.0
    history = build_auto_halt_history_from_bet_rows(
        [{"bet_amount": "1000", "profit": "-500"}],
        reference_bankroll_jpy=ref,
    )
    assert history.equity_curve[0] == pytest.approx(ref)
    assert history.equity_curve[-1] == pytest.approx(ref - 500.0)


def test_build_auto_halt_history_default_reference_bankroll() -> None:
    """reference 未指定時は PortfolioParams の kelly_bankroll を起点とすること."""
    expected = float(PortfolioParams().kelly_bankroll)
    history = build_auto_halt_history_from_bet_rows([{"bet_amount": "100", "profit": "0"}])
    assert history.equity_curve[0] == pytest.approx(expected)
