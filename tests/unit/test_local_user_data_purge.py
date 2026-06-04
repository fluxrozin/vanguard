"""local_user_data_purge のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.conftest import TEST_USER_ID
from vanguard.services.local_user_data_purge import (
    execute_local_user_data_purge,
    plan_local_user_data_purge,
)


def _write_play_session(
    *,
    play_root: Path,
    session_id: str,
    owner_user_id: str | None = None,
) -> Path:
    session_dir = play_root / session_id
    session_dir.mkdir(parents=True)
    payload = {
        "session_id": session_id,
        "owner_user_id": owner_user_id,
        "initial_budget_jpy": 1000,
        "remaining_budget_jpy": 1000,
        "created_at": "2026-05-29T00:00:00+00:00",
        "updated_at": "2026-05-29T00:00:00+00:00",
        "session_mode": "play",
        "race_decisions": {},
    }
    (session_dir / "session.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return session_dir


def test_plan_legacy_excludes_user_scoped_predictions(tmp_path: Path) -> None:
    """legacy スコープは UUID 配下の per-user PRO 予測を残すこと."""
    predictions_root = tmp_path / "predictions"
    legacy_dir = predictions_root / "202605010811"
    user_dir = predictions_root / TEST_USER_ID / "202605010812"
    legacy_dir.mkdir(parents=True)
    user_dir.mkdir(parents=True)

    plan = plan_local_user_data_purge(scope="legacy", predictions_dir=predictions_root, play_mode_dir=tmp_path / "play")

    assert plan.pro_prediction_dirs == [legacy_dir]
    assert plan.play_session_dirs == []


def test_plan_legacy_includes_ownerless_play_sessions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """legacy スコープは owner 未設定 PLAY セッションのみ対象とすること."""
    from vanguard.config import settings_api

    play_root = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "play_mode_dir", play_root)
    legacy = _write_play_session(play_root=play_root, session_id="play_legacy0001")
    owned = _write_play_session(
        play_root=play_root,
        session_id="play_owned00001",
        owner_user_id=TEST_USER_ID,
    )

    plan = plan_local_user_data_purge(scope="legacy", predictions_dir=tmp_path / "predictions", play_mode_dir=play_root)

    assert plan.play_session_dirs == [legacy]
    assert owned.exists()


def test_execute_all_removes_everything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """all スコープですべての PRO / PLAY データが削除されること."""
    from vanguard.config import settings_api

    predictions_root = tmp_path / "predictions"
    play_root = tmp_path / "play_mode"
    monkeypatch.setattr(settings_api, "play_mode_dir", play_root)
    (predictions_root / "202605010811").mkdir(parents=True)
    (predictions_root / TEST_USER_ID / "202605010812").mkdir(parents=True)
    _write_play_session(play_root=play_root, session_id="play_legacy0002")
    _write_play_session(
        play_root=play_root,
        session_id="play_owned00002",
        owner_user_id=TEST_USER_ID,
    )

    result = execute_local_user_data_purge(
        scope="all",
        dry_run=False,
        predictions_dir=predictions_root,
        play_mode_dir=play_root,
    )

    assert result.total_deleted == 4
    assert list(predictions_root.iterdir()) == []
    assert list(play_root.iterdir()) == []
