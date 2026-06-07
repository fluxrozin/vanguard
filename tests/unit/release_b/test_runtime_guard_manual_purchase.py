"""Release B runtime guard 手動購入ログの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.release_b.contract import DEFAULT_CONTRACT
from vanguard.release_b.runtime_guard import ReleaseBGuard
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state


def test_record_manual_purchase_submitted_updates_budget(tmp_path: Path) -> None:
    """submitted で日次予算が更新されること."""
    state_path = tmp_path / "state.json"
    log_path = tmp_path / "events.jsonl"
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    guard = ReleaseBGuard(state_path=state_path, log_path=log_path)
    result = guard.record_manual_purchase(
        race_id="202606081101",
        race_date="2026-06-08",
        horse_number=3,
        bet_amount_jpy=DEFAULT_CONTRACT.stake_per_ticket_jpy,
        bet_type="win",
        detection_score_raw=0.9,
        calibrated_score=0.2,
        pre_race_odds_t6=5.0,
        phase="submitted",
    )
    assert result.phase == "submitted"
    assert result.daily_stake_after_jpy == 100
    events = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(events) == 1
    assert '"event_type": "purchase_submitted"' in events[0]
    assert '"dry_run": false' in events[0]


def test_record_manual_purchase_result_updates_equity(tmp_path: Path) -> None:
    """result で equity が更新されること."""
    state_path = tmp_path / "state.json"
    log_path = tmp_path / "events.jsonl"
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    guard = ReleaseBGuard(state_path=state_path, log_path=log_path)
    result = guard.record_manual_purchase(
        race_id="202606081101",
        race_date="2026-06-08",
        horse_number=3,
        bet_amount_jpy=100,
        bet_type="win",
        detection_score_raw=0.9,
        calibrated_score=0.2,
        pre_race_odds_t6=5.0,
        phase="result",
        payout_jpy=250,
        is_hit=True,
    )
    assert result.equity_jpy == DEFAULT_CONTRACT.initial_bankroll_jpy + 150


def test_record_manual_purchase_rejects_invalid_amount(tmp_path: Path) -> None:
    """100 円以外は拒否されること."""
    state_path = tmp_path / "state.json"
    log_path = tmp_path / "events.jsonl"
    guard = ReleaseBGuard(state_path=state_path, log_path=log_path)
    with pytest.raises(ValueError, match="bet_amount_jpy"):
        guard.record_manual_purchase(
            race_id="202606081101",
            race_date="2026-06-08",
            horse_number=3,
            bet_amount_jpy=200,
            bet_type="win",
            detection_score_raw=0.9,
            calibrated_score=0.2,
            pre_race_odds_t6=5.0,
            phase="submitted",
        )
