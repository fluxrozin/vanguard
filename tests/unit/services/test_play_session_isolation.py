"""PLAY mode 統計分離の単体テスト (P17 Stage 1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.config import settings_api
from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary, PredictionTicket
from vanguard.models.session import SessionMode
from vanguard.services.play_session_service import (
    create_play_session,
    play_race_predictions_dir,
    play_session_dir,
    write_play_prediction_snapshot,
)
from vanguard.services.pro_mode_stats_filter import (
    aggregate_pro_mode_n_bets,
    exclude_play_from_mvp_weekly_bet_rows,
    filter_pro_mode_records,
    is_pro_mode_record,
    should_include_in_pro_bankroll_log,
)


def _sample_latest(*, session_mode: SessionMode, play_session_id: str | None) -> LatestPredictionResponse:
    return LatestPredictionResponse(
        race_id="202606010811",
        prediction_version="pred_test0001",
        generated_at="2026-06-01T12:00:00+00:00",
        data_version="dv_test",
        snapshot_at="2026-06-01T12:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id="202606010811",
                horse_number=1,
                horse_name="テストホース",
                bet_type="win",
                confidence=0.35,
                expected_return_index=1.2,
                recommended_bet_unit=300,
            )
        ],
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            strategy_mode="long_horizon",
            n_tickets=1,
            total_recommended_bet=300,
            budget_per_race=1000,
            budget_per_day=5000,
            caution_message="test",
        ),
        session_mode=session_mode,
        play_session_id=play_session_id,
    )


def test_play_mode_record_excluded_from_pro_aggregation() -> None:
    """PLAY mode レコードは PRO 集計から除外されること."""
    rows = [
        {"session_mode": "pro", "n_bets": 10},
        {"session_mode": "play", "n_bets": 99},
        {"n_bets": 5},
    ]
    assert filter_pro_mode_records(rows) == [{"session_mode": "pro", "n_bets": 10}, {"n_bets": 5}]
    assert aggregate_pro_mode_n_bets(rows) == 15
    assert not is_pro_mode_record({"session_mode": "play"})
    assert should_include_in_pro_bankroll_log({"session_mode": "play"}) is False
    assert exclude_play_from_mvp_weekly_bet_rows(rows) == filter_pro_mode_records(rows)


def test_play_session_rejects_path_traversal_session_id() -> None:
    """不正 session_id がパス構築前に拒否されること."""
    with pytest.raises(ValueError, match="session_id"):
        play_session_dir("../escape")


def test_play_race_predictions_dir_sanitizes_race_id(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """race_id に .. を含む場合も play_mode 配下に留まること."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    race_dir = play_race_predictions_dir(session_id=session.session_id, race_id="../../etc/passwd")
    assert race_dir.is_relative_to(tmp_path / "play_mode" / session.session_id)
    assert ".." not in race_dir.parts


def test_play_snapshot_not_written_to_pro_snapshot_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PLAY 予測は play_mode 専用ストレージに隔離され mvp_weekly 集計対象にならないこと."""
    play_dir = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "play_mode_dir", play_dir)
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    latest = _sample_latest(session_mode="play", play_session_id=session.session_id)
    path = write_play_prediction_snapshot(session_id=session.session_id, latest=latest)
    assert path.is_file()
    assert "play_mode" in str(path)
    assert "mvp_weekly" not in str(path)

    stored = path.read_text(encoding="utf-8")
    assert '"session_mode": "play"' in stored
    weekly_rows = [{"session_mode": "play", "n_bets": len(latest.tickets)}]
    assert aggregate_pro_mode_n_bets(weekly_rows) == 0
