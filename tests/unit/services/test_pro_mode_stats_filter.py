"""pro_mode_stats_filter の単体テスト."""

from __future__ import annotations

from vanguard.services.pro_mode_stats_filter import (
    aggregate_pro_mode_n_bets,
    exclude_play_from_mvp_weekly_bet_rows,
    is_pro_mode_record,
)


def test_play_rows_excluded_from_mvp_weekly() -> None:
    """PLAY 行が週次集計から除外されること."""
    rows = [
        {"session_mode": "pro", "n_bets": 3},
        {"session_mode": "play", "n_bets": 99},
    ]
    filtered = exclude_play_from_mvp_weekly_bet_rows(rows)
    assert len(filtered) == 1
    assert filtered[0]["n_bets"] == 3


def test_monitor_only_rows_excluded_from_adoption_gate_stats() -> None:
    """monitor_only 行が採用ゲート集計から除外されること."""
    rows = [
        {"session_mode": "pro", "n_bets": 5},
        {"session_mode": "pro", "monitor_only": True, "n_bets": 10},
        {"session_mode": "pro", "collection_mode": "monitor_only", "n_bets": 7},
    ]
    assert aggregate_pro_mode_n_bets(rows) == 5
    assert is_pro_mode_record(rows[1]) is False
