"""予測結果のディスク永続化 (再起動後の履歴復元用)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import structlog
from pydantic import ValidationError

from vanguard.config import settings_api
from vanguard.models.prediction import (
    LatestPredictionResponse,
    PredictionSnapshotListItem,
    refresh_no_bet_display_labels,
)
from vanguard.models.session import PlayRaceDecisionStatus

logger = structlog.get_logger(__name__)

_SAFE_RACE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")
_SAFE_PREDICTION_VERSION_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")


def _race_dir_name(race_id: str) -> str:
    """race_id をディレクトリ名として安全にする."""
    if _SAFE_RACE_ID_PATTERN.fullmatch(race_id) and ".." not in race_id:
        return race_id
    digest = hashlib.sha256(race_id.encode("utf-8")).hexdigest()[:24]
    return f"rid_{digest}"


def _race_snapshot_dir(race_id: str) -> Path:
    base = settings_api.prediction_snapshots_dir
    return base / _race_dir_name(race_id)


def race_snapshot_dir_for_race(race_id: str) -> Path:
    """レース単位の予測スナップショットディレクトリ (評価サイドカー等とパスを共有する)."""
    return _race_snapshot_dir(race_id)


def validate_prediction_version(prediction_version: str) -> None:
    if not _SAFE_PREDICTION_VERSION_PATTERN.fullmatch(prediction_version) or ".." in prediction_version:
        msg = "prediction_version が不正である"
        raise ValueError(msg)


def _unlink_prediction_snapshot_files(*, race_dir: Path, prediction_version: str) -> bool:
    path = race_dir / f"{prediction_version}.json"
    if not path.is_file():
        return False
    path.unlink()
    evaluation_path = race_dir / f"{prediction_version}.evaluation.json"
    if evaluation_path.is_file():
        evaluation_path.unlink()
    return True


def delete_prediction_snapshot(*, race_id: str, prediction_version: str) -> bool:
    """単一予測スナップショット (評価サイドカー含む) を削除する."""
    validate_prediction_version(prediction_version)
    race_dir = _race_snapshot_dir(race_id)
    deleted = _unlink_prediction_snapshot_files(race_dir=race_dir, prediction_version=prediction_version)
    if deleted:
        logger.info(
            "予測スナップショットを削除",
            race_id=race_id,
            prediction_version=prediction_version,
        )
    return deleted


def delete_all_prediction_snapshots(*, race_id: str) -> list[str]:
    """レース単位の予測スナップショットをすべて削除する."""
    race_dir = _race_snapshot_dir(race_id)
    if not race_dir.is_dir():
        return []
    deleted_versions: list[str] = []
    for path in sorted(race_dir.glob("*.json")):
        if path.name.endswith(".evaluation.json"):
            continue
        prediction_version = path.stem
        if _unlink_prediction_snapshot_files(race_dir=race_dir, prediction_version=prediction_version):
            deleted_versions.append(prediction_version)
    if deleted_versions:
        logger.info(
            "予測スナップショットを一括削除",
            race_id=race_id,
            deleted_count=len(deleted_versions),
        )
    return deleted_versions


def write_prediction_snapshot(latest: LatestPredictionResponse) -> None:
    """予測結果を JSON で原子書き込みする."""
    race_dir = _race_snapshot_dir(latest.race_id)
    race_dir.mkdir(parents=True, exist_ok=True)
    path = race_dir / f"{latest.prediction_version}.json"
    payload = latest.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)
    logger.info(
        "予測スナップショットを保存",
        path=str(path),
        race_id=latest.race_id,
        prediction_version=latest.prediction_version,
    )


def read_prediction_snapshot(*, race_id: str, prediction_version: str) -> LatestPredictionResponse | None:
    """ディスクから単一スナップショットを読む."""
    path = _race_snapshot_dir(race_id) / f"{prediction_version}.json"
    if not path.is_file():
        return None
    return _parse_snapshot_file(path=path, expected_race_id=race_id)


def _parse_snapshot_file(*, path: Path, expected_race_id: str) -> LatestPredictionResponse | None:
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        latest = LatestPredictionResponse.model_validate(data)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "予測スナップショット JSON の読込に失敗したため無視する",
            path=str(path),
            error=str(exc),
        )
        return None
    if latest.race_id != expected_race_id:
        logger.warning(
            "予測スナップショットの race_id が一致しないため無視する",
            path=str(path),
            expected_race_id=expected_race_id,
            file_race_id=latest.race_id,
        )
        return None
    return refresh_no_bet_display_labels(latest)


def snapshot_list_item_from_latest(
    latest: LatestPredictionResponse,
    *,
    purchase_status: PlayRaceDecisionStatus | None = None,
) -> PredictionSnapshotListItem:
    """保存済み予測 JSON から一覧行を組み立てる."""
    tickets = latest.tickets if latest.decision == "BET" else (latest.reference_tickets or [])
    return PredictionSnapshotListItem(
        prediction_version=latest.prediction_version,
        generated_at=latest.generated_at,
        snapshot_at=latest.snapshot_at,
        decision=latest.decision,
        strategy_mode=latest.strategy_summary.strategy_mode,
        single_race_preset=latest.single_race_preset,
        session_mode=latest.session_mode,
        pro_race_tactic=latest.pro_race_tactic,
        purchase_status=purchase_status,
        total_recommended_bet=latest.strategy_summary.total_recommended_bet,
        ticket_count=len(tickets),
    )


def list_prediction_snapshots(*, race_id: str) -> list[PredictionSnapshotListItem]:
    """レース単位の保存済みスナップショット一覧を新しい順で返す."""
    race_dir = _race_snapshot_dir(race_id)
    if not race_dir.is_dir():
        return []
    rows: list[PredictionSnapshotListItem] = []
    for path in sorted(race_dir.glob("*.json")):
        if path.name.endswith(".evaluation.json"):
            continue
        latest = _parse_snapshot_file(path=path, expected_race_id=race_id)
        if latest is None:
            continue
        rows.append(snapshot_list_item_from_latest(latest))
    rows.sort(key=lambda r: r.generated_at, reverse=True)
    return rows


def load_latest_prediction_snapshot_from_disk(*, race_id: str) -> LatestPredictionResponse | None:
    """保存済みのうち generated_at が最大のスナップショットを返す."""
    items = list_prediction_snapshots(race_id=race_id)
    if not items:
        return None
    return read_prediction_snapshot(
        race_id=race_id,
        prediction_version=items[0].prediction_version,
    )
