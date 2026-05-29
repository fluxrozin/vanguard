"""PRO / PLAY 予測メモリキャッシュの分離テスト (R-010)."""

from __future__ import annotations

from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary
from vanguard.models.session import SessionMode
from vanguard.services.prediction_service import (
    _latest_predictions,
    _prediction_cache_key,
    _predictions_by_race,
    _store_lock,
)


def _minimal_latest(
    *,
    race_id: str,
    session_mode: SessionMode,
    play_session_id: str | None,
) -> LatestPredictionResponse:
    generated_at = "2026-05-29T00:00:00+00:00"
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=f"pred_{session_mode}",
        generated_at=generated_at,
        data_version="dv_test",
        snapshot_at=generated_at,
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="unit_test",
            strategy_mode="long_horizon",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=2000,
            budget_per_day=30000,
            caution_message="",
        ),
        bet_recommendation_score=0,
        bet_recommendation_stars=0,
        session_mode=session_mode,
        play_session_id=play_session_id,
    )


def test_prediction_cache_keys_separate_pro_and_play() -> None:
    """同一 user+race でも session_mode 別にキャッシュキーが分離されること."""
    pro_key = _prediction_cache_key(user_id="user-1", race_id="202605290101", session_mode="pro")
    play_key = _prediction_cache_key(
        user_id="user-1",
        race_id="202605290101",
        session_mode="play",
        play_session_id="play-session-1",
    )
    assert pro_key == "user-1:pro:202605290101"
    assert play_key == "user-1:play:play-session-1:202605290101"
    assert pro_key != play_key


def test_pro_and_play_predictions_do_not_overwrite_in_memory_cache() -> None:
    """PRO と PLAY の latest キャッシュが互いに上書きしないこと."""
    race_id = "202605290101"
    pro_latest = _minimal_latest(race_id=race_id, session_mode="pro", play_session_id=None)
    play_latest = _minimal_latest(
        race_id=race_id,
        session_mode="play",
        play_session_id="play-session-1",
    )
    pro_key = _prediction_cache_key(user_id="user-1", race_id=race_id, session_mode="pro")
    play_key = _prediction_cache_key(
        user_id="user-1",
        race_id=race_id,
        session_mode="play",
        play_session_id="play-session-1",
    )

    with _store_lock:
        _latest_predictions[pro_key] = pro_latest
        _latest_predictions[play_key] = play_latest
        _predictions_by_race[pro_key] = {pro_latest.prediction_version: pro_latest}
        _predictions_by_race[play_key] = {play_latest.prediction_version: play_latest}

        assert _latest_predictions[pro_key].prediction_version == "pred_pro"
        assert _latest_predictions[play_key].prediction_version == "pred_play"
