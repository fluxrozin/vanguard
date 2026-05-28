"""PLAY セッション所有者分離のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.config import settings_api
from vanguard.services.play_session_service import (
    PlaySessionServiceError,
    create_play_session,
    play_session_state_path,
    require_play_session_for_user,
)

OTHER_USER_ID = "22222222-2222-4222-8222-222222222222"


def test_require_play_session_for_user_accepts_owner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """所有者一致のセッションは読み込めること."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)

    loaded = require_play_session_for_user(session_id=session.session_id, user_id=TEST_USER_ID)

    assert loaded.session_id == session.session_id
    assert loaded.owner_user_id == TEST_USER_ID


def test_require_play_session_for_user_rejects_other_user(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """他人所有セッションは PLAY_SESSION_NOT_FOUND であること."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)

    with pytest.raises(PlaySessionServiceError, match="PLAY セッションが存在しない") as exc_info:
        require_play_session_for_user(session_id=session.session_id, user_id=OTHER_USER_ID)

    assert exc_info.value.code == "PLAY_SESSION_NOT_FOUND"


def test_require_play_session_for_user_rejects_legacy_without_owner(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """owner_user_id 未設定のレガシーセッションは誰からも見えないこと."""
    monkeypatch.setattr(settings_api, "play_mode_dir", tmp_path / "play_mode")
    session = create_play_session(owner_user_id=TEST_USER_ID, initial_budget_jpy=5000)
    path = play_session_state_path(session.session_id)
    legacy_data = json.loads(path.read_text(encoding="utf-8"))
    legacy_data.pop("owner_user_id", None)
    path.write_text(json.dumps(legacy_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(PlaySessionServiceError) as exc_info:
        require_play_session_for_user(session_id=session.session_id, user_id=TEST_USER_ID)

    assert exc_info.value.code == "PLAY_SESSION_NOT_FOUND"
