"""裁量予算 vessel サービスのユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.models.discretionary_budget_ops import DiscretionaryBetRecordRequest
from vanguard.models.portfolio_mutation import WeeklyKellySyncInfo
from vanguard.services.discretionary_budget_service import (
    get_discretionary_budget_snapshot,
    record_discretionary_bet_for_user,
)


@pytest.fixture
def discretionary_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "discretionary"
    monkeypatch.setattr(
        "vanguard.analysis.discretionary_budget.settings_api.discretionary_budget_dir",
        root,
    )
    monkeypatch.setattr(
        "vanguard.services.discretionary_budget_service.get_latest_weekly_kelly_sync",
        lambda: WeeklyKellySyncInfo(
            available=True,
            reason="test",
            week_label="2026w23",
            recommended_kelly_bankroll_jpy=100_000,
            current_kelly_bankroll_jpy=100_000,
        ),
    )
    return root


def test_discretionary_budget_snapshot_cap_is_one_percent(discretionary_root: Path) -> None:
    """週次上限が bankroll の 1% であること."""
    snapshot = get_discretionary_budget_snapshot(week_label="2026w23")
    assert snapshot.cap_jpy == 1000
    assert snapshot.used_jpy == 0
    assert snapshot.remaining_jpy == 1000
    assert snapshot.isolated_vessel is True


def test_record_discretionary_bet_updates_ledger(discretionary_root: Path) -> None:
    """裁量購入記録が ledger に追記されること."""
    response = record_discretionary_bet_for_user(
        request=DiscretionaryBetRecordRequest(
            week_label="2026w23",
            race_id="209901010101",
            bet_type="win",
            bet_amount_jpy=500,
            note="unit_test",
        )
    )
    assert response.bet_amount_jpy == 500
    assert response.loss_class == "DISCRETIONARY_OVERRIDE"
    after = get_discretionary_budget_snapshot(week_label="2026w23")
    assert after.used_jpy == 500
    assert after.remaining_jpy == 500
