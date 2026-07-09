"""CAL-LIVE-1 WP-3 純粋関数テスト."""

from __future__ import annotations

from vanguard.analysis.cal_live_1_wp3_live_resimulation import (
    confidence_gap,
    normalize_win_probs,
    summarize_gaps,
)


def test_normalize_win_probs_sums_to_one() -> None:
    normed = normalize_win_probs({1: 2.0, 2: 2.0, 3: 1.0})
    assert abs(sum(normed.values()) - 1.0) < 1e-9
    assert normed[1] == 0.4


def test_confidence_gap_top_two_diff() -> None:
    gap = confidence_gap({1: 0.35, 2: 0.25, 3: 0.10})
    assert gap is not None
    assert abs(gap - 0.10) < 1e-9


def test_summarize_gaps_fire_rate() -> None:
    stats = summarize_gaps([0.0, 0.05, 0.12], threshold=0.10)
    assert stats.n_races == 3
    assert stats.gap_zero_rate == 1 / 3
    assert abs(stats.min_confidence_gap_fire_rate - 2 / 3) < 1e-9
