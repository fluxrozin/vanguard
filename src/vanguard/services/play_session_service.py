"""PLAY mode セッション管理 (P17 Stage 1)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import structlog
from pydantic import ValidationError

from vanguard.models.prediction import LatestPredictionResponse
from vanguard.models.session import PLAY_RACE_BUDGET_RATIO, PlaySessionRecord

logger = structlog.get_logger(__name__)

PLAY_MODE_BASE_DIR = Path("artifacts/play_mode")


def _now_iso() -> str:
    return datetime.now(tz=UTC).isoformat()


def play_session_dir(session_id: str) -> Path:
    """PLAY セッションのルートディレクトリ."""
    return PLAY_MODE_BASE_DIR / session_id


def play_session_state_path(session_id: str) -> Path:
    """セッション状態 JSON パス."""
    return play_session_dir(session_id) / "session.json"


def play_predictions_dir(session_id: str) -> Path:
    """PLAY 予測スナップショットディレクトリ."""
    return play_session_dir(session_id) / "predictions"


def create_play_session(*, initial_budget_jpy: int) -> PlaySessionRecord:
    """PLAY セッションを新規作成する."""
    session_id = f"play_{uuid.uuid4().hex[:12]}"
    now = _now_iso()
    record = PlaySessionRecord(
        session_id=session_id,
        initial_budget_jpy=initial_budget_jpy,
        remaining_budget_jpy=initial_budget_jpy,
        created_at=now,
        updated_at=now,
    )
    path = play_session_state_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")
    logger.info("PLAY セッションを作成", session_id=session_id, initial_budget_jpy=initial_budget_jpy)
    return record


def load_play_session(session_id: str) -> PlaySessionRecord | None:
    """PLAY セッション状態を読み込む."""
    path = play_session_state_path(session_id)
    if not path.is_file():
        return None
    try:
        return PlaySessionRecord.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning("PLAY セッション JSON の読込に失敗", session_id=session_id, error=str(exc))
        return None


def save_play_session(record: PlaySessionRecord) -> None:
    """PLAY セッション状態を保存する."""
    path = play_session_state_path(record.session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")


def compute_play_race_budget_jpy(*, remaining_budget_jpy: int) -> int:
    """PLAY 1 レース予算 = min(残額, 残額 x 30%)."""
    if remaining_budget_jpy <= 0:
        return 0
    capped = int(remaining_budget_jpy * PLAY_RACE_BUDGET_RATIO)
    return min(remaining_budget_jpy, max(capped, 100))


def deduct_play_session_budget(*, session_id: str, spent_jpy: int) -> PlaySessionRecord:
    """PLAY セッション残額を減算する."""
    record = load_play_session(session_id)
    if record is None:
        msg = f"PLAY セッションが存在しない: {session_id}"
        raise ValueError(msg)
    new_remaining = max(0, record.remaining_budget_jpy - spent_jpy)
    updated = record.model_copy(update={"remaining_budget_jpy": new_remaining, "updated_at": _now_iso()})
    save_play_session(updated)
    return updated


def write_play_prediction_snapshot(*, session_id: str, latest: LatestPredictionResponse) -> Path:
    """PLAY 予測を session 専用ストレージへ保存する (本格統計と分離)."""
    race_dir = play_predictions_dir(session_id) / latest.race_id
    race_dir.mkdir(parents=True, exist_ok=True)
    path = race_dir / f"{latest.prediction_version}.json"
    payload = latest.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)
    logger.info(
        "PLAY 予測スナップショットを保存",
        session_id=session_id,
        path=str(path),
        race_id=latest.race_id,
    )
    return path
