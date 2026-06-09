"""discretionary_budget の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.discretionary_budget import (
    DiscretionaryBetInput,
    DiscretionaryBudgetError,
    compute_weekly_cap_jpy,
    record_discretionary_bet,
    summarize_discretionary_week,
)


def test_weekly_cap_one_percent() -> None:
    assert compute_weekly_cap_jpy(reference_bankroll_jpy=100_000) == 1_000


def test_record_and_summarize(tmp_path) -> None:
    bet = DiscretionaryBetInput(
        week_label="2026w23",
        race_id="202606010101",
        bet_type="win",
        bet_amount_jpy=500,
    )
    record_discretionary_bet(bet, reference_bankroll_jpy=100_000, root=tmp_path)
    summary = summarize_discretionary_week(
        week_label="2026w23",
        reference_bankroll_jpy=100_000,
        root=tmp_path,
    )
    assert summary["used_jpy"] == 500
    assert summary["remaining_jpy"] == 500


def test_exceeding_cap_raises(tmp_path) -> None:
    bet = DiscretionaryBetInput(
        week_label="2026w24",
        race_id="202606010102",
        bet_type="win",
        bet_amount_jpy=2_000,
    )
    with pytest.raises(DiscretionaryBudgetError):
        record_discretionary_bet(bet, reference_bankroll_jpy=100_000, root=tmp_path)
