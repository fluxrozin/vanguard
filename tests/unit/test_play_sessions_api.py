"""PLAY mode セッション API の単体テスト (P17 Stage 1)."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Literal

import pytest
from dirty_equals import IsPartialDict, IsStr
from fastapi.testclient import TestClient

from tests.conftest import TEST_USER_ID
from vanguard.config import settings_api
from vanguard.main import app
from vanguard.models.prediction import LatestPredictionResponse


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_start_play_session_api_creates_session(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /api/play/sessions が 201 とセッション JSON を返すこと."""
    play_dir = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "play_mode_dir", play_dir)

    response = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000})

    assert response.status_code == 201
    data = response.json()
    assert data == IsPartialDict(
        session_id=IsStr(regex=r"^play_[a-f0-9]{12}$"),
        owner_user_id=TEST_USER_ID,
        initial_budget_jpy=5000,
        remaining_budget_jpy=5000,
        session_mode="play",
    )
    session_path = play_dir / data["session_id"] / "session.json"
    assert session_path.is_file()


def test_fetch_play_session_api_returns_created_session(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/play/sessions/{session_id} が作成済みセッションを返すこと."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    created = client.post("/api/play/sessions", json={"initial_budget_jpy": 3000}).json()

    response = client.get(f"/api/play/sessions/{created['session_id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_fetch_play_session_api_returns_404_for_unknown_session(client: TestClient) -> None:
    """存在しない session_id は 404 であること."""
    response = client.get("/api/play/sessions/play_doesnotexist")

    assert response.status_code == 404
    assert response.json() == IsPartialDict(
        detail=IsPartialDict(code="PLAY_SESSION_NOT_FOUND"),
    )


def test_fetch_play_session_api_rejects_other_users_session(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """他人所有の PLAY セッションは 404 であること."""
    from vanguard.services.play_session_service import create_play_session

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    other_user = "22222222-2222-4222-8222-222222222222"
    session = create_play_session(owner_user_id=other_user, initial_budget_jpy=3000)

    response = client.get(f"/api/play/sessions/{session.session_id}")

    assert response.status_code == 404
    assert response.json() == IsPartialDict(
        detail=IsPartialDict(code="PLAY_SESSION_NOT_FOUND"),
    )


def test_fetch_play_session_api_rejects_legacy_session_without_owner(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """owner_user_id 未設定のレガシーセッションは 404 であること."""
    import json

    from vanguard.services.play_session_service import create_play_session, play_session_state_path

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=3000)
    path = play_session_state_path(session.session_id)
    legacy_data = json.loads(path.read_text(encoding="utf-8"))
    legacy_data.pop("owner_user_id", None)
    path.write_text(json.dumps(legacy_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    response = client.get(f"/api/play/sessions/{session.session_id}")

    assert response.status_code == 404


def test_start_play_session_api_rejects_invalid_budget(client: TestClient) -> None:
    """initial_budget_jpy が下限未満の場合 422 であること."""
    response = client.post("/api/play/sessions", json={"initial_budget_jpy": 50})

    assert response.status_code == 422


def test_start_play_session_api_writes_to_configured_dir_not_readonly_artifacts(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PLAY セッションは artifacts ではなく設定された書き込み可能ディレクトリへ保存されること."""
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    os.chmod(artifacts, stat.S_IRUSR | stat.S_IXUSR)
    writable = tmp_path / "var" / "play_mode"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings_api, "play_mode_dir", writable)

    response = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000})

    assert response.status_code == 201
    session_id = response.json()["session_id"]
    assert (writable / session_id / "session.json").is_file()
    assert not (artifacts / "play_mode").exists()


def test_play_purchase_api_deducts_on_commit(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /purchase で購入確定すると残額が減ること."""
    from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary, PredictionTicket
    from vanguard.services.play_session_service import (
        register_play_prediction_outcome,
        write_play_prediction_snapshot,
    )

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    created = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000}).json()
    session_id = created["session_id"]
    latest = LatestPredictionResponse(
        race_id="202605230412",
        prediction_version="pv_test",
        generated_at="2026-05-26T00:00:00+00:00",
        data_version="dv1",
        snapshot_at="2026-05-26T00:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id="202605230412",
                horse_number=1,
                horse_name="テスト",
                bet_type="win",
                confidence=0.4,
                expected_return_index=1.1,
                recommended_bet_unit=400,
            ),
        ],
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            strategy_mode="long_horizon",
            n_tickets=1,
            total_recommended_bet=400,
            budget_per_race=1500,
            budget_per_day=5000,
            caution_message="test",
        ),
        session_mode="play",
        play_session_id=session_id,
    )
    write_play_prediction_snapshot(session_id=session_id, latest=latest)
    register_play_prediction_outcome(session_id=session_id, latest=latest)

    response = client.post(
        f"/api/play/sessions/{session_id}/purchase",
        json={"race_id": "202605230412", "prediction_version": "pv_test"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["remaining_budget_jpy"] == 4600
    assert data["race_decisions"]["202605230412"]["status"] == "committed"


def test_play_pass_api_keeps_balance(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """POST /pass で見送り確定しても残額が変わらないこと."""
    from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary, PredictionTicket
    from vanguard.services.play_session_service import (
        register_play_prediction_outcome,
        write_play_prediction_snapshot,
    )

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    created = client.post("/api/play/sessions", json={"initial_budget_jpy": 3000}).json()
    session_id = created["session_id"]
    latest = LatestPredictionResponse(
        race_id="R1",
        prediction_version="pv1",
        generated_at="2026-05-26T00:00:00+00:00",
        data_version="dv1",
        snapshot_at="2026-05-26T00:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[
            PredictionTicket(
                race_id="R1",
                horse_number=2,
                horse_name="テスト",
                bet_type="win",
                confidence=0.4,
                expected_return_index=1.1,
                recommended_bet_unit=300,
            ),
        ],
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            strategy_mode="long_horizon",
            n_tickets=1,
            total_recommended_bet=300,
            budget_per_race=900,
            budget_per_day=3000,
            caution_message="test",
        ),
        session_mode="play",
        play_session_id=session_id,
    )
    write_play_prediction_snapshot(session_id=session_id, latest=latest)
    register_play_prediction_outcome(session_id=session_id, latest=latest)

    response = client.post(
        f"/api/play/sessions/{session_id}/pass",
        json={"race_id": "R1", "prediction_version": "pv1"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["remaining_budget_jpy"] == 3000
    assert data["race_decisions"]["R1"]["status"] == "passed"


def _minimal_play_prediction(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
    generated_at: str,
    decision: Literal["BET", "NO_BET"] = "BET",
) -> LatestPredictionResponse:
    from vanguard.models.prediction import PredictionStrategySummary, PredictionTicket

    tickets = (
        [
            PredictionTicket(
                race_id=race_id,
                horse_number=1,
                horse_name="テスト",
                bet_type="win",
                confidence=0.4,
                expected_return_index=1.1,
                recommended_bet_unit=500,
            ),
        ]
        if decision == "BET"
        else []
    )
    return LatestPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        generated_at=generated_at,
        data_version="dv1",
        snapshot_at=generated_at,
        fallback_used=False,
        decision=decision,
        tickets=tickets,
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            strategy_mode="long_horizon",
            n_tickets=len(tickets),
            total_recommended_bet=500 if tickets else 0,
            budget_per_race=1500,
            budget_per_day=5000,
            caution_message="test",
        ),
        session_mode="play",
        play_session_id=session_id,
    )


def test_play_prediction_snapshots_api_lists_and_loads_after_restart(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PLAY 予測スナップショット API が一覧・latest・版指定取得を提供すること."""
    from vanguard.services.play_session_service import write_play_prediction_snapshot

    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    created = client.post("/api/play/sessions", json={"initial_budget_jpy": 5000}).json()
    session_id = created["session_id"]
    race_id = "202605230412"
    older = _minimal_play_prediction(
        session_id=session_id,
        race_id=race_id,
        prediction_version="pv_old",
        generated_at="2026-05-26T10:00:00+00:00",
    )
    newer = _minimal_play_prediction(
        session_id=session_id,
        race_id=race_id,
        prediction_version="pv_new",
        generated_at="2026-05-26T12:00:00+00:00",
    )
    write_play_prediction_snapshot(session_id=session_id, latest=older)
    write_play_prediction_snapshot(session_id=session_id, latest=newer)

    list_resp = client.get(f"/api/play/sessions/{session_id}/races/{race_id}/prediction/snapshots")
    assert list_resp.status_code == 200
    rows = list_resp.json()
    assert len(rows) == 2
    assert rows[0]["prediction_version"] == "pv_new"
    assert rows[0]["session_mode"] == "play"
    assert rows[0]["ticket_count"] == 1

    latest_resp = client.get(f"/api/play/sessions/{session_id}/races/{race_id}/prediction/latest")
    assert latest_resp.status_code == 200
    assert latest_resp.json()["prediction_version"] == "pv_new"

    by_version = client.get(
        f"/api/play/sessions/{session_id}/races/{race_id}/prediction/pv_old",
    )
    assert by_version.status_code == 200
    assert by_version.json()["prediction_version"] == "pv_old"
