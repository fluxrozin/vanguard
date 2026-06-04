"""破産確率モンテカルロ推定の単体テスト."""

from __future__ import annotations

from vanguard.analysis.ruin_probability import (
    estimate_ruin_probability_monte_carlo,
    per_bet_roi_from_stakes,
)


def test_per_bet_roi_clamps_losses_to_zero() -> None:
    rois = per_bet_roi_from_stakes(bet_amounts=[1000.0, 500.0], profits=[-500.0, -500.0])
    assert rois == [0.5, 0.0]


def test_ruin_probability_deterministic_with_seed() -> None:
    bet_rois = [0.0] * 30 + [2.0] * 5
    a = estimate_ruin_probability_monte_carlo(bet_rois, initial_bankroll_jpy=100_000.0, n_trials=500, seed=1)
    b = estimate_ruin_probability_monte_carlo(bet_rois, initial_bankroll_jpy=100_000.0, n_trials=500, seed=1)
    assert a["available"] is True
    assert a["ruin_probability"] == b["ruin_probability"]
    assert 0.0 <= a["ruin_probability"] <= 1.0


def test_ruin_probability_unavailable_when_empty() -> None:
    result = estimate_ruin_probability_monte_carlo([], initial_bankroll_jpy=100_000.0)
    assert result["available"] is False
