"""管理者向け — 全ユーザ / ユーザー単位の予測履歴一括削除."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import structlog

from vanguard.config import settings_api
from vanguard.services.prediction_service import (
    clear_prediction_cache,
    evict_prediction_cache_for_user,
)
from vanguard.services.prediction_snapshot_store import (
    is_user_scoped_prediction_dirname,
    validate_user_id,
)

logger = structlog.get_logger(__name__)

_ADOPTED_FILENAME = "adopted.json"


def _legacy_play_session_state_path(play_root: Path, session_id: str) -> Path:
    return play_root / session_id / "session.json"


def _legacy_play_predictions_dir(play_root: Path, session_id: str) -> Path:
    return play_root / session_id / "predictions"


@dataclass(slots=True)
class AdminPredictionHistoryPurgeResult:
    """予測履歴削除の集計結果."""

    user_id: str | None = None
    pro_race_dirs_removed: int = 0
    pro_snapshots_removed: int = 0
    legacy_pro_race_dirs_removed: int = 0
    legacy_pro_snapshots_removed: int = 0
    play_sessions_cleared: int = 0
    play_snapshots_removed: int = 0
    failed_paths: list[str] = field(default_factory=list)

    @property
    def total_snapshots_removed(self) -> int:
        return self.pro_snapshots_removed + self.legacy_pro_snapshots_removed + self.play_snapshots_removed


def _count_snapshot_json_files(directory: Path) -> int:
    return sum(
        1
        for path in directory.glob("*.json")
        if not path.name.endswith(".evaluation.json") and path.name != _ADOPTED_FILENAME
    )


def _count_pro_snapshots_in_tree(root: Path) -> tuple[int, int]:
    """race ディレクトリ数とスナップショット JSON 数を数える (削除前)."""
    if not root.is_dir():
        return 0, 0
    direct_snapshots = _count_snapshot_json_files(root)
    if direct_snapshots > 0:
        return 1, direct_snapshots
    race_dirs = 0
    snapshots = 0
    for race_dir in root.iterdir():
        if not race_dir.is_dir():
            continue
        race_dirs += 1
        snapshots += _count_snapshot_json_files(race_dir)
    return race_dirs, snapshots


def _count_play_snapshots(predictions_root: Path) -> tuple[int, int]:
    """PLAY predictions 配下の race ディレクトリ数とスナップショット数."""
    if not predictions_root.is_dir():
        return 0, 0
    race_dirs = 0
    snapshots = 0
    for race_dir in predictions_root.iterdir():
        if not race_dir.is_dir():
            continue
        race_dirs += 1
        for path in race_dir.glob("*.json"):
            if path.name.endswith(".evaluation.json"):
                continue
            snapshots += 1
    return race_dirs, snapshots


def _remove_tree(path: Path, *, result: AdminPredictionHistoryPurgeResult) -> bool:
    if not path.exists():
        return True
    try:
        shutil.rmtree(path)
    except OSError as exc:
        rel = str(path)
        result.failed_paths.append(rel)
        logger.error("予測履歴ディレクトリの削除に失敗", path=rel, error=str(exc))
        return False
    return True


def _purge_play_predictions_in_session(
    *,
    play_root: Path,
    session_id: str,
    result: AdminPredictionHistoryPurgeResult,
) -> None:
    pred_dir = _legacy_play_predictions_dir(play_root, session_id)
    if not pred_dir.is_dir():
        return
    race_dirs, snapshots = _count_play_snapshots(pred_dir)
    if not _remove_tree(pred_dir, result=result):
        return
    result.play_sessions_cleared += 1
    result.play_snapshots_removed += snapshots
    logger.info(
        "PLAY 予測履歴を削除",
        session_id=session_id,
        race_dirs=race_dirs,
        snapshots=snapshots,
    )


def _load_play_session_owner(play_root: Path, session_id: str) -> str | None:
    path = _legacy_play_session_state_path(play_root, session_id)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    owner = data.get("owner_user_id")
    return owner if isinstance(owner, str) else None


def _purge_play_predictions_for_owner(
    *,
    owner_user_id: str,
    play_root: Path,
    result: AdminPredictionHistoryPurgeResult,
) -> None:
    if not play_root.is_dir():
        return
    for child in sorted(play_root.iterdir()):
        if not child.is_dir():
            continue
        if not _legacy_play_session_state_path(play_root, child.name).is_file():
            continue
        owner = _load_play_session_owner(play_root, child.name)
        if owner != owner_user_id:
            continue
        _purge_play_predictions_in_session(play_root=play_root, session_id=child.name, result=result)


def _purge_all_play_predictions(*, play_root: Path, result: AdminPredictionHistoryPurgeResult) -> None:
    if not play_root.is_dir():
        return
    for child in sorted(play_root.iterdir()):
        if not child.is_dir():
            continue
        if not _legacy_play_session_state_path(play_root, child.name).is_file():
            continue
        _purge_play_predictions_in_session(play_root=play_root, session_id=child.name, result=result)


def _purge_pro_user_tree(
    *,
    user_id: str,
    predictions_root: Path,
    result: AdminPredictionHistoryPurgeResult,
) -> None:
    user_dir = predictions_root / user_id
    if not user_dir.is_dir():
        return
    race_dirs, snapshots = _count_pro_snapshots_in_tree(user_dir)
    if not _remove_tree(user_dir, result=result):
        return
    result.pro_race_dirs_removed += race_dirs
    result.pro_snapshots_removed += snapshots
    logger.info(
        "PRO 予測履歴を削除",
        user_id=user_id,
        race_dirs=race_dirs,
        snapshots=snapshots,
    )


def _purge_legacy_pro_predictions(
    *,
    predictions_root: Path,
    result: AdminPredictionHistoryPurgeResult,
) -> None:
    if not predictions_root.is_dir():
        return
    for child in sorted(predictions_root.iterdir()):
        if not child.is_dir() or is_user_scoped_prediction_dirname(child.name):
            continue
        race_dirs, snapshots = _count_pro_snapshots_in_tree(child)
        if not _remove_tree(child, result=result):
            continue
        result.legacy_pro_race_dirs_removed += race_dirs
        result.legacy_pro_snapshots_removed += snapshots
        logger.info(
            "legacy PRO 予測履歴を削除",
            path=str(child),
            race_dirs=race_dirs,
            snapshots=snapshots,
        )


def purge_prediction_history_for_user(
    *,
    user_id: str,
    predictions_dir: Path | None = None,
    play_mode_dir: Path | None = None,
) -> AdminPredictionHistoryPurgeResult:
    """指定ユーザーの PRO / PLAY 予測履歴をすべて削除する."""
    validate_user_id(user_id)
    predictions_root = predictions_dir or settings_api.prediction_snapshots_dir
    play_root = play_mode_dir or settings_api.play_mode_dir
    result = AdminPredictionHistoryPurgeResult(user_id=user_id)

    _purge_pro_user_tree(user_id=user_id, predictions_root=predictions_root, result=result)
    _purge_play_predictions_for_owner(
        owner_user_id=user_id,
        play_root=play_root,
        result=result,
    )
    evict_prediction_cache_for_user(user_id)

    logger.info(
        "ユーザー予測履歴の削除を完了",
        user_id=user_id,
        pro_snapshots=result.pro_snapshots_removed,
        play_snapshots=result.play_snapshots_removed,
        failed=len(result.failed_paths),
    )
    return result


def purge_prediction_history_all_users(
    *,
    predictions_dir: Path | None = None,
    play_mode_dir: Path | None = None,
) -> AdminPredictionHistoryPurgeResult:
    """全ユーザーの PRO 予測・legacy PRO・全 PLAY セッションの予測履歴を削除する."""
    predictions_root = predictions_dir or settings_api.prediction_snapshots_dir
    play_root = play_mode_dir or settings_api.play_mode_dir
    result = AdminPredictionHistoryPurgeResult(user_id=None)

    if predictions_root.is_dir():
        for child in sorted(predictions_root.iterdir()):
            if not child.is_dir():
                continue
            if is_user_scoped_prediction_dirname(child.name):
                race_dirs, snapshots = _count_pro_snapshots_in_tree(child)
                if not _remove_tree(child, result=result):
                    continue
                result.pro_race_dirs_removed += race_dirs
                result.pro_snapshots_removed += snapshots
                logger.info(
                    "PRO 予測履歴を削除",
                    user_id=child.name,
                    race_dirs=race_dirs,
                    snapshots=snapshots,
                )

    _purge_legacy_pro_predictions(predictions_root=predictions_root, result=result)
    _purge_all_play_predictions(play_root=play_root, result=result)
    clear_prediction_cache()

    logger.info(
        "全ユーザー予測履歴の削除を完了",
        pro_snapshots=result.pro_snapshots_removed,
        legacy_pro_snapshots=result.legacy_pro_snapshots_removed,
        play_snapshots=result.play_snapshots_removed,
        failed=len(result.failed_paths),
    )
    return result
