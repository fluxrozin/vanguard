"""Release B runtime guard の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.release_b.contract import DEFAULT_CONTRACT
from vanguard.release_b.runtime_guard import HorseCandidateInput, ReleaseBGuard
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state, set_rollback_active


def _horses(*, calibrated: float = 0.2, odds: float = 5.0) -> list[HorseCandidateInput]:
    return [
        HorseCandidateInput(
            race_id="r0001",
            race_date="2023-08-01",
            horse_number=i,
            detection_score_raw=0.9 if i == 1 else 0.2,
            calibrated_score=calibrated,
            pre_race_odds_t6=odds,
            pre_race_popularity_t6=i,
        )
        for i in range(1, 6)
    ]


def test_top2_purchase_allowed(tmp_path: Path) -> None:
    """top2 で purchase_allowed が出ること."""
    state_path = tmp_path / "state.json"
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    decision = ReleaseBGuard(state_path=state_path).evaluate_race(_horses(), write_logs=False)
    assert any(h.action == "purchase_allowed" for h in decision.horses)
    assert decision.total_bet_jpy <= DEFAULT_CONTRACT.max_stake_per_race_jpy


def test_calibrated_floor_display_only(tmp_path: Path) -> None:
    """calibrated が低いと display_only になること."""
    state_path = tmp_path / "state.json"
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    decision = ReleaseBGuard(state_path=state_path).evaluate_race(
        _horses(calibrated=0.05),
        write_logs=False,
    )
    assert decision.race_action == "display_only"


def test_rollback_blocks_purchase(tmp_path: Path) -> None:
    """rollback 時は no_bet になること."""
    state_path = tmp_path / "state.json"
    set_rollback_active(active=True, path=state_path)
    decision = ReleaseBGuard(state_path=state_path).evaluate_race(_horses(), write_logs=False)
    assert decision.halted
    assert decision.race_action == "no_bet"
