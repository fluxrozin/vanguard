"""予測結果のディスク永続化 (再起動後の履歴復元用)."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import structlog
from pydantic import ValidationError

from vanguard.config import settings_api
from vanguard.models.prediction import (
    AdoptedPredictionSource,
    LatestPredictionResponse,
    LegacyPurchaseStatus,
    PredictionSnapshotListItem,
    ProAdoptedPredictionResponse,
    refresh_no_bet_display_labels,
)

logger = structlog.get_logger(__name__)

_SAFE_RACE_ID_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")
_PLAY_SESSION_ID_PATTERN = re.compile(r"^play_[0-9a-f]{12}$")
_PREVIEW_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_SAFE_PREDICTION_VERSION_PATTERN = re.compile(r"^[a-zA-Z0-9._-]+$")
_SAFE_USER_ID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)
_ADOPTED_FILENAME = "adopted.json"
_SNAPSHOT_SKIP_FILENAMES = frozenset({_ADOPTED_FILENAME})


def validate_user_id(user_id: str) -> None:
    """user_id をディレクトリ名として安全か検証する."""
    if not _SAFE_USER_ID_PATTERN.fullmatch(user_id):
        msg = "user_id が不正である"
        raise ValueError(msg)


def is_user_scoped_prediction_dirname(name: str) -> bool:
    """predictions 直下のディレクトリ名が per-user スコープ (UUID) か判定する."""
    return _SAFE_USER_ID_PATTERN.fullmatch(name) is not None


def _adopted_path(race_dir: Path) -> Path:
    return race_dir / _ADOPTED_FILENAME


def _user_race_snapshot_dir(*, user_id: str, race_id: str) -> Path:
    validate_user_id(user_id)
    base = settings_api.prediction_snapshots_dir
    return base / user_id / _race_dir_name(race_id)


def _legacy_race_snapshot_dir(race_id: str) -> Path:
    """マルチユーザー化前のグローバル共有パス (読取専用アーカイブ)."""
    base = settings_api.prediction_snapshots_dir
    return base / _race_dir_name(race_id)


def read_pro_adopted_prediction(*, user_id: str, race_id: str) -> ProAdoptedPredictionResponse | None:
    """PRO レースの採用予測メタデータを読む."""
    path = _adopted_path(_user_race_snapshot_dir(user_id=user_id, race_id=race_id))
    if not path.is_file():
        return None
    try:
        record = ProAdoptedPredictionResponse.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        logger.warning(
            "採用予測 JSON の読込に失敗したため無視する",
            path=str(path),
            error=str(exc),
        )
        return None
    if record.race_id != race_id:
        logger.warning(
            "採用予測の race_id が一致しないため無視する",
            path=str(path),
            expected_race_id=race_id,
            file_race_id=record.race_id,
        )
        return None
    return record


def write_pro_adopted_prediction(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
    source: AdoptedPredictionSource,
) -> ProAdoptedPredictionResponse:
    """PRO レースの採用予測を原子書き込みする."""
    validate_prediction_version(prediction_version)
    if (
        read_prediction_snapshot(
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
        is None
    ):
        msg = "指定 prediction_version のスナップショットが存在しない"
        raise ValueError(msg)
    race_dir = _user_race_snapshot_dir(user_id=user_id, race_id=race_id)
    race_dir.mkdir(parents=True, exist_ok=True)
    record = ProAdoptedPredictionResponse(
        race_id=race_id,
        prediction_version=prediction_version,
        adopted_at=datetime.now(tz=UTC).isoformat(),
        source=source,
    )
    path = _adopted_path(race_dir)
    payload = record.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)
    logger.info(
        "採用予測を保存",
        user_id=user_id,
        race_id=race_id,
        prediction_version=prediction_version,
        source=source,
    )
    return record


def clear_pro_adopted_prediction(*, user_id: str, race_id: str) -> None:
    """採用予測メタデータを削除する."""
    path = _adopted_path(_user_race_snapshot_dir(user_id=user_id, race_id=race_id))
    if path.is_file():
        path.unlink()
        logger.info("採用予測を削除", user_id=user_id, race_id=race_id)


def clear_pro_adopted_prediction_if_matches(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> None:
    """削除対象版が採用版のときのみ採用メタデータを消す."""
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    if adopted is not None and adopted.prediction_version == prediction_version:
        clear_pro_adopted_prediction(user_id=user_id, race_id=race_id)


def auto_adopt_pro_prediction_on_bet(*, user_id: str, latest: LatestPredictionResponse) -> None:
    """BET 予測保存時に自動採用する (NO_BET は採用を変更しない)."""
    if latest.decision != "BET":
        return
    try:
        write_pro_adopted_prediction(
            user_id=user_id,
            race_id=latest.race_id,
            prediction_version=latest.prediction_version,
            source="auto",
        )
    except ValueError as exc:
        logger.warning(
            "BET 予測の自動採用に失敗した",
            user_id=user_id,
            race_id=latest.race_id,
            prediction_version=latest.prediction_version,
            error=str(exc),
        )


def resolve_default_pro_prediction_version(*, user_id: str, race_id: str) -> str | None:
    """pv 省略時の表示対象版 (採用版 → なければ最新の自動予測)."""
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    if (
        adopted is not None
        and read_prediction_snapshot(
            user_id=user_id,
            race_id=race_id,
            prediction_version=adopted.prediction_version,
        )
        is not None
    ):
        return adopted.prediction_version
    for item in list_prediction_snapshots(user_id=user_id, race_id=race_id):
        snapshot = read_prediction_snapshot(
            user_id=user_id,
            race_id=race_id,
            prediction_version=item.prediction_version,
        )
        if snapshot is not None and snapshot.prediction_source == "auto":
            return item.prediction_version
    return None


def safe_race_dir_name(race_id: str) -> str:
    """race_id をディレクトリ名として安全にする."""
    if _SAFE_RACE_ID_PATTERN.fullmatch(race_id) and ".." not in race_id:
        return race_id
    digest = hashlib.sha256(race_id.encode("utf-8")).hexdigest()[:24]
    return f"rid_{digest}"


def _race_dir_name(race_id: str) -> str:
    return safe_race_dir_name(race_id)


def validate_play_session_id(session_id: str) -> None:
    """PLAY session_id をディレクトリ名として安全か検証する."""
    if not _SAFE_RACE_ID_PATTERN.fullmatch(session_id) or ".." in session_id:
        msg = "session_id が不正である"
        raise ValueError(msg)


def validate_preview_hash(preview_hash: str) -> str:
    """mutation preview_hash を検証し正規化する."""
    normalized = preview_hash.strip().lower()
    if not _PREVIEW_HASH_PATTERN.fullmatch(normalized):
        msg = "preview_hash が不正である"
        raise ValueError(msg)
    return normalized


def race_snapshot_dir_for_race(*, user_id: str, race_id: str) -> Path:
    """ユーザー単位の予測スナップショットディレクトリ (評価サイドカー等とパスを共有する)."""
    return _user_race_snapshot_dir(user_id=user_id, race_id=race_id)


def legacy_race_snapshot_dir_for_race(race_id: str) -> Path:
    """マルチユーザー化前のグローバル予測ディレクトリ (管理・分析用)."""
    return _legacy_race_snapshot_dir(race_id)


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


def delete_prediction_snapshot(*, user_id: str, race_id: str, prediction_version: str) -> bool:
    """単一予測スナップショット (評価サイドカー含む) を削除する."""
    validate_prediction_version(prediction_version)
    race_dir = _user_race_snapshot_dir(user_id=user_id, race_id=race_id)
    deleted = _unlink_prediction_snapshot_files(race_dir=race_dir, prediction_version=prediction_version)
    if deleted:
        clear_pro_adopted_prediction_if_matches(
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
        logger.info(
            "予測スナップショットを削除",
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    return deleted


def delete_all_prediction_snapshots(*, user_id: str, race_id: str) -> list[str]:
    """レース単位の予測スナップショットをすべて削除する."""
    race_dir = _user_race_snapshot_dir(user_id=user_id, race_id=race_id)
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
        clear_pro_adopted_prediction(user_id=user_id, race_id=race_id)
        logger.info(
            "予測スナップショットを一括削除",
            user_id=user_id,
            race_id=race_id,
            deleted_count=len(deleted_versions),
        )
    return deleted_versions


def write_prediction_snapshot(*, user_id: str, latest: LatestPredictionResponse) -> None:
    """予測結果を JSON で原子書き込みする."""
    race_dir = _user_race_snapshot_dir(user_id=user_id, race_id=latest.race_id)
    race_dir.mkdir(parents=True, exist_ok=True)
    path = race_dir / f"{latest.prediction_version}.json"
    payload = latest.model_dump_json(indent=2)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload + "\n", encoding="utf-8")
    tmp.replace(path)
    logger.info(
        "予測スナップショットを保存",
        path=str(path),
        user_id=user_id,
        race_id=latest.race_id,
        prediction_version=latest.prediction_version,
    )
    auto_adopt_pro_prediction_on_bet(user_id=user_id, latest=latest)


def read_prediction_snapshot(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str,
) -> LatestPredictionResponse | None:
    """ディスクから単一スナップショットを読む."""
    path = _user_race_snapshot_dir(user_id=user_id, race_id=race_id) / f"{prediction_version}.json"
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
    purchase_status: LegacyPurchaseStatus | None = None,
) -> PredictionSnapshotListItem:
    """保存済み予測 JSON から一覧行を組み立てる."""
    if latest.decision == "BET":
        ticket_count = len(latest.tickets)
        total_recommended_bet = latest.strategy_summary.total_recommended_bet
    else:
        # 見送り時の reference_tickets は購入非推奨参考表示用であり履歴の点数・金額に含めない
        ticket_count = 0
        total_recommended_bet = 0
    return PredictionSnapshotListItem(
        prediction_version=latest.prediction_version,
        generated_at=latest.generated_at,
        data_version=latest.data_version,
        snapshot_at=latest.snapshot_at,
        decision=latest.decision,
        strategy_mode=latest.strategy_summary.strategy_mode,
        single_race_preset=latest.single_race_preset,
        session_mode=latest.session_mode,
        pro_race_tactic=latest.pro_race_tactic,
        tactic_profile_version=latest.tactic_profile_version,
        play_race_stance=latest.play_race_stance,
        purchase_status=purchase_status,
        total_recommended_bet=total_recommended_bet,
        ticket_count=ticket_count,
        bet_recommendation_stars=latest.bet_recommendation_stars,
        prediction_confidence_stars=latest.prediction_confidence_stars,
        prediction_source=latest.prediction_source,
    )


def list_prediction_snapshots(*, user_id: str, race_id: str) -> list[PredictionSnapshotListItem]:
    """レース単位の保存済みスナップショット一覧を新しい順で返す."""
    race_dir = _user_race_snapshot_dir(user_id=user_id, race_id=race_id)
    if not race_dir.is_dir():
        return []
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    adopted_version = adopted.prediction_version if adopted else None
    rows: list[PredictionSnapshotListItem] = []
    for path in sorted(race_dir.glob("*.json")):
        if path.name in _SNAPSHOT_SKIP_FILENAMES or path.name.endswith(".evaluation.json"):
            continue
        latest = _parse_snapshot_file(path=path, expected_race_id=race_id)
        if latest is None:
            continue
        item = snapshot_list_item_from_latest(latest)
        rows.append(
            item.model_copy(
                update={"is_adopted": item.prediction_version == adopted_version},
            ),
        )
    rows.sort(key=lambda r: r.generated_at, reverse=True)
    return rows


def load_adopted_prediction_snapshot_from_disk(*, user_id: str, race_id: str) -> LatestPredictionResponse | None:
    """採用版を優先し、未設定時は最新スナップショットを返す."""
    version = resolve_default_pro_prediction_version(user_id=user_id, race_id=race_id)
    if version is None:
        return None
    return read_prediction_snapshot(user_id=user_id, race_id=race_id, prediction_version=version)


def load_latest_prediction_snapshot_from_disk(*, user_id: str, race_id: str) -> LatestPredictionResponse | None:
    """保存済みのうち generated_at が最大のスナップショットを返す."""
    items = list_prediction_snapshots(user_id=user_id, race_id=race_id)
    if not items:
        return None
    return read_prediction_snapshot(
        user_id=user_id,
        race_id=race_id,
        prediction_version=items[0].prediction_version,
    )


def _read_legacy_pro_adopted_prediction(*, race_id: str) -> ProAdoptedPredictionResponse | None:
    path = _adopted_path(_legacy_race_snapshot_dir(race_id))
    if not path.is_file():
        return None
    try:
        record = ProAdoptedPredictionResponse.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ValidationError):
        return None
    if record.race_id != race_id:
        return None
    return record


def _read_legacy_prediction_snapshot(*, race_id: str, prediction_version: str) -> LatestPredictionResponse | None:
    path = _legacy_race_snapshot_dir(race_id) / f"{prediction_version}.json"
    if not path.is_file():
        return None
    return _parse_snapshot_file(path=path, expected_race_id=race_id)


def load_legacy_adopted_prediction_snapshot_from_disk(*, race_id: str) -> LatestPredictionResponse | None:
    """マルチユーザー化前のグローバル予測から採用版 (または最新) を返す (管理・分析用)."""
    adopted = _read_legacy_pro_adopted_prediction(race_id=race_id)
    if adopted is not None:
        snapshot = _read_legacy_prediction_snapshot(
            race_id=race_id,
            prediction_version=adopted.prediction_version,
        )
        if snapshot is not None:
            return snapshot
    race_dir = _legacy_race_snapshot_dir(race_id)
    if not race_dir.is_dir():
        return None
    rows: list[LatestPredictionResponse] = []
    for path in sorted(race_dir.glob("*.json")):
        if path.name in _SNAPSHOT_SKIP_FILENAMES or path.name.endswith(".evaluation.json"):
            continue
        latest = _parse_snapshot_file(path=path, expected_race_id=race_id)
        if latest is not None:
            rows.append(latest)
    if not rows:
        return None
    rows.sort(key=lambda row: row.generated_at, reverse=True)
    return rows[0]
