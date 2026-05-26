"""PLAY mode セッション API の単体テスト (P17 Stage 1)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest
from dirty_equals import IsPartialDict, IsStr
from fastapi.testclient import TestClient

from vanguard.config import settings_api
from vanguard.main import app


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
