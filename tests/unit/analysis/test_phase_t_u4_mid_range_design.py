"""Phase T U4 中穴設計のユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.phase_t_u4_mid_range_design import (
    MID_RANGE_V0_SPECS,
    WINDOWS,
    assert_window_allowed,
    filter_mid_range_v0_candidates,
)
from vanguard.models.prediction import BetType, PredictionTicket


def _ticket(
    *,
    bet_type: str = "win",
    confidence: float = 0.1,
    eri: float = 1.5,
    horse: int = 1,
) -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        bet_type=cast(BetType, bet_type),
        horse_number=horse,
        horse_name=f"H{horse}",
        horse_number_2=0,
        horse_number_3=0,
        confidence=confidence,
        expected_return_index=eri,
        recommended_bet_unit=100,
    )


def test_filter_mid_range_v0_keeps_high_ev_percentile() -> None:
    spec = MID_RANGE_V0_SPECS[0]
    candidates = [
        _ticket(confidence=0.12, eri=1.8, horse=1),
        _ticket(confidence=0.08, eri=1.2, horse=2),
        _ticket(confidence=0.15, eri=2.0, horse=3),
    ]
    kept = filter_mid_range_v0_candidates(candidates, spec)
    assert len(kept) >= 1
    assert all(t.bet_type == "win" for t in kept)


def test_sealed_window_blocked_without_unlock() -> None:
    try:
        assert_window_allowed(WINDOWS["sealed_test"], unlock_sealed=False)
        raised = False
    except ValueError:
        raised = True
    assert raised
