"""PLAY mode セッション管理 (P17 Stage 1)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import structlog
from pydantic import ValidationError

from vanguard.config import settings_api
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionSnapshotListItem,
    refresh_no_bet_display_labels,
)
from vanguard.models.session import (
    PLAY_RACE_BUDGET_RATIO,
    PlayRaceDecision,
    PlayRaceDecisionStatus,
    PlaySessionRecord,
)
from vanguard.services.prediction_snapshot_store import (
    safe_race_dir_name,
    snapshot_list_item_from_latest,
    validate_play_session_id,
    validate_prediction_version,
    validate_user_id,
)

logger = structlog.get_logger(__name__)


def _now_iso() -> str:
    return datetime.now(tz=UTC).isoformat()


def play_session_dir(session_id: str) -> Path:
    """PLAY セッションのルートディレクトリ."""
    validate_play_session_id(session_id)
    return settings_api.play_mode_dir / session_id


def play_predictions_dir(session_id: str) -> Path:
    """PLAY 予測スナップショットディレクトリ."""
    return play_session_dir(session_id) / "predictions"


def play_session_state_path(session_id: str) -> Path:
    """セッション状態 JSON パス."""
    return play_session_dir(session_id) / "session.json"


def play_race_predictions_dir(*, session_id: str, race_id: str) -> Path:
    """PLAY セッション内の race 別予測ディレクトリ."""
    return play_predictions_dir(session_id) / safe_race_dir_name(race_id)


def create_play_session(*, owner_user_id: str, initial_budget_jpy: int) -> PlaySessionRecord:
    """PLAY セッションを新規作成する."""
    validate_user_id(owner_user_id)
    session_id = f"play_{uuid.uuid4().hex[:12]}"
    now = _now_iso()
    record = PlaySessionRecord(
        session_id=session_id,
        owner_user_id=owner_user_id,
        initial_budget_jpy=initial_budget_jpy,
        remaining_budget_jpy=initial_budget_jpy,
        created_at=now,
        updated_at=now,
    )
    path = play_session_state_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")
    logger.info(
        "PLAY セッションを作成",
        session_id=session_id,
        owner_user_id=owner_user_id,
        initial_budget_jpy=initial_budget_jpy,
    )
    return record


def is_play_session_owned_by(*, session_id: str, user_id: str) -> bool:
    """セッションが指定ユーザー所有か判定する."""
    record = load_play_session(session_id)
    return record is not None and record.owner_user_id == user_id


def require_play_session_for_user(*, session_id: str, user_id: str) -> PlaySessionRecord:
    """所有者一致の PLAY セッションを返す (不一致・レガシーは PLAY_SESSION_NOT_FOUND)."""
    validate_user_id(user_id)
    record = load_play_session(session_id)
    if record is None or record.owner_user_id != user_id:
        raise PlaySessionServiceError("PLAY_SESSION_NOT_FOUND", "PLAY セッションが存在しない")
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


def compute_play_all_in_race_budget_jpy(*, remaining_budget_jpy: int) -> int:
    """PLAY 勝負モード: 残額をそのレースの予算上限とする."""
    return max(0, remaining_budget_jpy)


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


class PlaySessionServiceError(Exception):
    """PLAY セッション操作のドメインエラー."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


def load_play_prediction_snapshot(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> LatestPredictionResponse | None:
    """PLAY セッション専用ストレージから予測スナップショットを読み込む."""
    path = play_race_predictions_dir(session_id=session_id, race_id=race_id) / f"{prediction_version}.json"
    if not path.is_file():
        return None
    try:
        latest = LatestPredictionResponse.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "PLAY 予測スナップショットの読込に失敗",
            session_id=session_id,
            race_id=race_id,
            prediction_version=prediction_version,
            error=str(exc),
        )
        return None
    return refresh_no_bet_display_labels(latest)


def get_play_race_decision(record: PlaySessionRecord, race_id: str) -> PlayRaceDecision | None:
    """レース単位の分析・購入確定状態を返す."""
    return record.race_decisions.get(race_id)


def is_play_race_resolved(record: PlaySessionRecord, race_id: str) -> bool:
    """レースがユーザー確定済みか (購入確定 committed / 見送り確定 passed)."""
    decision = get_play_race_decision(record, race_id)
    return decision is not None and decision.status in ("committed", "passed")


def _upsert_play_race_decision(
    record: PlaySessionRecord,
    *,
    race_id: str,
    prediction_version: str,
    status: PlayRaceDecisionStatus,
    spent_jpy: int = 0,
) -> PlaySessionRecord:
    now = _now_iso()
    decisions = dict(record.race_decisions)
    decisions[race_id] = PlayRaceDecision(
        race_id=race_id,
        prediction_version=prediction_version,
        status=status,
        spent_jpy=spent_jpy,
        updated_at=now,
    )
    updated = record.model_copy(update={"race_decisions": decisions, "updated_at": now})
    save_play_session(updated)
    return updated


def _clear_play_race_decision(record: PlaySessionRecord, race_id: str) -> PlaySessionRecord:
    """未確定の race_decisions エントリを削除する."""
    if race_id not in record.race_decisions:
        return record
    decisions = dict(record.race_decisions)
    decisions.pop(race_id, None)
    updated = record.model_copy(update={"race_decisions": decisions, "updated_at": _now_iso()})
    save_play_session(updated)
    return updated


def register_play_prediction_outcome(
    *,
    session_id: str,
    latest: LatestPredictionResponse,
) -> PlaySessionRecord:
    """予測完了後に BET のみ pending として記録する.

    NO_BET は分析結果でありユーザー確定ではない。pending が残っている場合は解除する。
    再予測のロックは購入確定 (committed) または見送り確定 (passed) のみ。
    """
    record = load_play_session(session_id)
    if record is None:
        msg = f"PLAY セッションが存在しない: {session_id}"
        raise ValueError(msg)
    if is_play_race_resolved(record, latest.race_id):
        return record
    if latest.decision == "BET":
        return _upsert_play_race_decision(
            record,
            race_id=latest.race_id,
            prediction_version=latest.prediction_version,
            status="pending",
        )
    existing = get_play_race_decision(record, latest.race_id)
    if existing is not None and existing.status == "pending":
        return _clear_play_race_decision(record, latest.race_id)
    return record


def commit_play_race_purchase(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> PlaySessionRecord:
    """BET 予測に対する購入確定。推奨額合計を残額から控除する."""
    record = load_play_session(session_id)
    if record is None:
        raise PlaySessionServiceError("PLAY_SESSION_NOT_FOUND", "PLAY セッションが存在しない")

    existing = get_play_race_decision(record, race_id)
    if existing is not None and existing.status in ("committed", "passed"):
        raise PlaySessionServiceError("PLAY_RACE_ALREADY_RESOLVED", "このレースは確定済みである")

    snapshot = load_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if snapshot is None:
        raise PlaySessionServiceError("PLAY_PREDICTION_NOT_FOUND", "指定の予測スナップショットが存在しない")
    if snapshot.decision != "BET":
        raise PlaySessionServiceError("PLAY_PURCHASE_NOT_APPLICABLE", "BET 判定以外では購入確定できない")

    spent_jpy = sum(ticket.recommended_bet_unit for ticket in snapshot.tickets)
    if spent_jpy <= 0:
        raise PlaySessionServiceError("PLAY_PURCHASE_NOT_APPLICABLE", "推奨馬券が存在しない")

    if spent_jpy > record.remaining_budget_jpy:
        raise PlaySessionServiceError("PLAY_INSUFFICIENT_BALANCE", "残額が推奨購入額を下回る")

    deducted = deduct_play_session_budget(session_id=session_id, spent_jpy=spent_jpy)
    return _upsert_play_race_decision(
        deducted,
        race_id=race_id,
        prediction_version=prediction_version,
        status="committed",
        spent_jpy=spent_jpy,
    )


def pass_play_race_purchase(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> PlaySessionRecord:
    """BET 予測を見送り確定する。残額は控除しない."""
    record = load_play_session(session_id)
    if record is None:
        raise PlaySessionServiceError("PLAY_SESSION_NOT_FOUND", "PLAY セッションが存在しない")

    existing = get_play_race_decision(record, race_id)
    if existing is not None and existing.status in ("committed", "passed"):
        raise PlaySessionServiceError("PLAY_RACE_ALREADY_RESOLVED", "このレースは確定済みである")

    snapshot = load_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if snapshot is None:
        raise PlaySessionServiceError("PLAY_PREDICTION_NOT_FOUND", "指定の予測スナップショットが存在しない")
    if snapshot.decision != "BET":
        raise PlaySessionServiceError("PLAY_PURCHASE_NOT_APPLICABLE", "BET 判定以外では見送り確定できない")

    return _upsert_play_race_decision(
        record,
        race_id=race_id,
        prediction_version=prediction_version,
        status="passed",
    )


def write_play_prediction_snapshot(*, session_id: str, latest: LatestPredictionResponse) -> Path:
    """PLAY 予測を session 専用ストレージへ保存する (本格統計と分離)."""
    race_dir = play_race_predictions_dir(session_id=session_id, race_id=latest.race_id)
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


def _parse_play_snapshot_file(*, path: Path, expected_race_id: str) -> LatestPredictionResponse | None:
    try:
        latest = LatestPredictionResponse.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "PLAY 予測スナップショット JSON の読込に失敗したため無視する",
            path=str(path),
            error=str(exc),
        )
        return None
    if latest.race_id != expected_race_id:
        logger.warning(
            "PLAY 予測スナップショットの race_id が一致しないため無視する",
            path=str(path),
            expected_race_id=expected_race_id,
            file_race_id=latest.race_id,
        )
        return None
    return latest


def list_play_prediction_snapshots(*, session_id: str, race_id: str) -> list[PredictionSnapshotListItem]:
    """PLAY セッション内のレース別予測スナップショット一覧 (新しい順)."""
    record = load_play_session(session_id)
    if record is None:
        return []
    race_dir = play_race_predictions_dir(session_id=session_id, race_id=race_id)
    if not race_dir.is_dir():
        return []
    decision = record.race_decisions.get(race_id)
    rows: list[PredictionSnapshotListItem] = []
    for path in sorted(race_dir.glob("*.json")):
        latest = _parse_play_snapshot_file(path=path, expected_race_id=race_id)
        if latest is None:
            continue
        purchase_status = None
        if decision is not None and decision.prediction_version == latest.prediction_version:
            purchase_status = decision.status
        rows.append(snapshot_list_item_from_latest(latest, purchase_status=purchase_status))
    rows.sort(key=lambda row: row.generated_at, reverse=True)
    return rows


def get_latest_play_prediction(*, session_id: str, race_id: str) -> LatestPredictionResponse | None:
    """PLAY セッション内の当該レースで最新の予測スナップショットを返す."""
    items = list_play_prediction_snapshots(session_id=session_id, race_id=race_id)
    if not items:
        return None
    return load_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=items[0].prediction_version,
    )


def get_play_prediction_by_version(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> LatestPredictionResponse | None:
    """PLAY セッション内の指定版予測を返す."""
    return load_play_prediction_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )


def _play_race_decision_for_version(
    record: PlaySessionRecord,
    *,
    race_id: str,
    prediction_version: str,
) -> PlayRaceDecision | None:
    decision = record.race_decisions.get(race_id)
    if decision is None or decision.prediction_version != prediction_version:
        return None
    return decision


def _assert_play_snapshot_deletable(
    record: PlaySessionRecord,
    *,
    race_id: str,
    prediction_version: str,
) -> None:
    decision = _play_race_decision_for_version(
        record,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if decision is not None and decision.status in ("committed", "passed"):
        raise PlaySessionServiceError(
            "PLAY_PREDICTION_HISTORY_LOCKED",
            "購入確定または見送り確定済みの履歴は削除できない",
        )


def _clear_play_race_decision_if_version(
    record: PlaySessionRecord,
    *,
    race_id: str,
    prediction_version: str,
) -> PlaySessionRecord:
    decision = _play_race_decision_for_version(
        record,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if decision is None:
        return record
    decisions = dict(record.race_decisions)
    decisions.pop(race_id, None)
    updated = record.model_copy(update={"race_decisions": decisions, "updated_at": _now_iso()})
    save_play_session(updated)
    return updated


def _unlink_play_prediction_snapshot_file(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> bool:
    path = play_race_predictions_dir(session_id=session_id, race_id=race_id) / f"{prediction_version}.json"
    if not path.is_file():
        return False
    path.unlink()
    return True


def remove_play_prediction_snapshot(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> bool:
    """PLAY セッション内の単一予測スナップショットを削除する."""
    record = load_play_session(session_id)
    if record is None:
        raise PlaySessionServiceError("PLAY_SESSION_NOT_FOUND", "PLAY セッションが存在しない")
    validate_prediction_version(prediction_version)
    _assert_play_snapshot_deletable(
        record,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    deleted = _unlink_play_prediction_snapshot_file(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if deleted:
        _clear_play_race_decision_if_version(
            record,
            race_id=race_id,
            prediction_version=prediction_version,
        )
        logger.info(
            "PLAY 予測スナップショットを削除",
            session_id=session_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    return deleted


def remove_all_play_prediction_snapshots(*, session_id: str, race_id: str) -> list[str]:
    """PLAY セッション内のレース別予測スナップショットをすべて削除する."""
    record = load_play_session(session_id)
    if record is None:
        raise PlaySessionServiceError("PLAY_SESSION_NOT_FOUND", "PLAY セッションが存在しない")
    decision = record.race_decisions.get(race_id)
    if decision is not None and decision.status in ("committed", "passed"):
        raise PlaySessionServiceError(
            "PLAY_PREDICTION_HISTORY_LOCKED",
            "購入確定または見送り確定済みの履歴は削除できない",
        )
    race_dir = play_race_predictions_dir(session_id=session_id, race_id=race_id)
    if not race_dir.is_dir():
        return []
    deleted_versions: list[str] = []
    for path in sorted(race_dir.glob("*.json")):
        prediction_version = path.stem
        if _unlink_play_prediction_snapshot_file(
            session_id=session_id,
            race_id=race_id,
            prediction_version=prediction_version,
        ):
            deleted_versions.append(prediction_version)
    if deleted_versions:
        if decision is not None:
            decisions = dict(record.race_decisions)
            decisions.pop(race_id, None)
            save_play_session(
                record.model_copy(update={"race_decisions": decisions, "updated_at": _now_iso()}),
            )
        logger.info(
            "PLAY 予測スナップショットを一括削除",
            session_id=session_id,
            race_id=race_id,
            deleted_count=len(deleted_versions),
        )
    return deleted_versions
