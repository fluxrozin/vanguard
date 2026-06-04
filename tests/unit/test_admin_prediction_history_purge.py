"""admin_prediction_history_purge のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary
from vanguard.services.admin_prediction_history_purge import (
    purge_prediction_history_all_users,
    purge_prediction_history_for_user,
)
from vanguard.services.prediction_service import (
    _latest_predictions,
    _store_lock,
)


def _minimal_latest(*, race_id: str, prediction_version: str) -> LatestPredictionResponse:
    generated_at = "2026-05-29T00:00:00+00:00"
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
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
    )


def _write_pro_snapshot(*, predictions_root: Path, user_id: str, race_id: str, version: str) -> None:
    race_dir = predictions_root / user_id / race_id
    race_dir.mkdir(parents=True, exist_ok=True)
    (race_dir / f"{version}.json").write_text(
        _minimal_latest(race_id=race_id, prediction_version=version).model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )


def _write_play_session(
    *,
    play_root: Path,
    session_id: str,
    owner_user_id: str,
) -> Path:
    session_dir = play_root / session_id
    session_dir.mkdir(parents=True)
    payload = {
        "session_id": session_id,
        "owner_user_id": owner_user_id,
        "initial_budget_jpy": 10_000,
        "remaining_budget_jpy": 10_000,
        "created_at": "2026-05-29T00:00:00+00:00",
        "updated_at": "2026-05-29T00:00:00+00:00",
        "session_mode": "play",
        "race_decisions": {},
    }
    (session_dir / "session.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return session_dir


def test_purge_for_user_removes_pro_and_play(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """ユーザー単位で PRO / 旧 PLAY 予測のみ削除し PLAY セッション本体は残すこと."""
    from vanguard.config import settings_api

    predictions_root = tmp_path / "predictions"
    play_root = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", predictions_root)
    monkeypatch.setattr(settings_api, "play_mode_dir", play_root)

    other_user = "22222222-2222-4222-8222-222222222222"
    _write_pro_snapshot(
        predictions_root=predictions_root,
        user_id=TEST_USER_ID,
        race_id="202605290101",
        version="v1",
    )
    _write_pro_snapshot(
        predictions_root=predictions_root,
        user_id=other_user,
        race_id="202605290102",
        version="v2",
    )

    session_dir = _write_play_session(
        play_root=play_root,
        session_id="play_test000001",
        owner_user_id=TEST_USER_ID,
    )
    play_pred = session_dir / "predictions" / "202605290103"
    play_pred.mkdir(parents=True)
    (play_pred / "v3.json").write_text("{}", encoding="utf-8")

    with _store_lock:
        _latest_predictions[f"{TEST_USER_ID}:pro:202605290101"] = _minimal_latest(
            race_id="202605290101",
            prediction_version="v1",
        )

    result = purge_prediction_history_for_user(user_id=TEST_USER_ID)

    assert result.pro_snapshots_removed == 1
    assert result.play_snapshots_removed == 1
    assert not (predictions_root / TEST_USER_ID).exists()
    assert (predictions_root / other_user).is_dir()
    assert (session_dir / "session.json").is_file()
    assert not (session_dir / "predictions").exists()
    with _store_lock:
        assert f"{TEST_USER_ID}:pro:202605290101" not in _latest_predictions


def test_purge_all_users_includes_legacy_pro(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """全ユーザー削除は per-user PRO・legacy PRO・全 PLAY 予測を対象とすること."""
    from vanguard.config import settings_api

    predictions_root = tmp_path / "predictions"
    play_root = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", predictions_root)
    monkeypatch.setattr(settings_api, "play_mode_dir", play_root)

    legacy_dir = predictions_root / "202605290201"
    legacy_dir.mkdir(parents=True)
    (legacy_dir / "v0.json").write_text("{}", encoding="utf-8")
    _write_pro_snapshot(
        predictions_root=predictions_root,
        user_id=TEST_USER_ID,
        race_id="202605290101",
        version="v1",
    )

    session_dir = play_root / "play_legacy0003"
    session_dir.mkdir(parents=True)
    payload = {
        "session_id": "play_legacy0003",
        "initial_budget_jpy": 1000,
        "remaining_budget_jpy": 1000,
        "created_at": "2026-05-29T00:00:00+00:00",
        "updated_at": "2026-05-29T00:00:00+00:00",
        "session_mode": "play",
        "race_decisions": {},
    }
    (session_dir / "session.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    pred_dir = session_dir / "predictions" / "202605290104"
    pred_dir.mkdir(parents=True)
    (pred_dir / "v4.json").write_text("{}", encoding="utf-8")

    result = purge_prediction_history_all_users()

    assert result.pro_snapshots_removed == 1
    assert result.legacy_pro_snapshots_removed == 1
    assert result.play_snapshots_removed == 1
    assert list(predictions_root.iterdir()) == []
    assert (play_root / "play_legacy0003" / "session.json").is_file()
    assert not (play_root / "play_legacy0003" / "predictions").exists()
