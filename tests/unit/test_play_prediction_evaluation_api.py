"""PLAY 予測評価 GET API のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from tests.unit.test_prediction_snapshot_store import _bet_latest
from vanguard.config import settings_api
from vanguard.main import app
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.play_session_service import write_play_prediction_snapshot


def _mock_payouts(mocker: MockerFixture, *, race_id: str) -> None:
    rows: list[PayoutRow] = [
        {"race_id": race_id, "payout_type": "win", "horse_numbers": [1], "payout_amount": 450},
    ]
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_payouts_for_race",
        return_value=rows,
    )
    mocker.patch(
        "vanguard.services.prediction_evaluation_service.fetch_race_result_top_places",
        return_value=[
            {
                "finish_position": 1,
                "horse_number": 1,
                "horse_name": "勝ち馬",
            },
        ],
    )


def test_fetch_play_stored_evaluation_returns_hit(
    mocker: MockerFixture,
    tmp_path: Path,
    monkeypatch,
) -> None:
    """PLAY 評価 GET が保存済み評価を返すこと."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    race_id = "202605010811"
    _mock_payouts(mocker, race_id=race_id)
    client = TestClient(app)
    created = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000}).json()
    session_id = created["session_id"]
    latest = _bet_latest(
        race_id=race_id,
        prediction_version="pred_play_eval",
        generated_at="2026-05-10T12:00:00+09:00",
    )
    latest = latest.model_copy(
        update={"session_mode": "play", "play_session_id": session_id},
    )
    write_play_prediction_snapshot(session_id=session_id, latest=latest)

    response = client.get(
        f"/api/play/sessions/{session_id}/races/{race_id}/prediction/pred_play_eval/evaluation",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["prediction_version"] == "pred_play_eval"
    assert body["total_return_jpy"] > 0
