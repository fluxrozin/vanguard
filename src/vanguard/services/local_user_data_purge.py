"""ローカルユーザーデータ (PRO 予測・PLAY セッション) の一括削除."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Literal

import structlog

from vanguard.config import settings_api
from vanguard.services.prediction_snapshot_store import is_user_scoped_prediction_dirname

logger = structlog.get_logger(__name__)

PurgeScope = Literal["legacy", "all"]


def _legacy_play_session_state_path(play_root: Path, session_id: str) -> Path:
    return play_root / session_id / "session.json"


def _play_session_has_owner(play_root: Path, session_id: str) -> bool:
    path = _legacy_play_session_state_path(play_root, session_id)
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    owner = data.get("owner_user_id")
    return isinstance(owner, str) and owner != ""


class LocalUserDataPurgeScope(StrEnum):
    """削除対象のスコープ."""

    LEGACY = "legacy"
    ALL = "all"


@dataclass(slots=True)
class LocalUserDataPurgePlan:
    """削除対象パスの計画."""

    pro_prediction_dirs: list[Path] = field(default_factory=list)
    play_session_dirs: list[Path] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        return len(self.pro_prediction_dirs) + len(self.play_session_dirs)


@dataclass(slots=True)
class LocalUserDataPurgeResult:
    """削除実行結果."""

    deleted_pro_prediction_dirs: list[str] = field(default_factory=list)
    deleted_play_session_dirs: list[str] = field(default_factory=list)
    failed_paths: list[str] = field(default_factory=list)
    dry_run: bool = False

    @property
    def total_deleted(self) -> int:
        return len(self.deleted_pro_prediction_dirs) + len(self.deleted_play_session_dirs)


def plan_local_user_data_purge(
    *,
    scope: PurgeScope = "legacy",
    predictions_dir: Path | None = None,
    play_mode_dir: Path | None = None,
) -> LocalUserDataPurgePlan:
    """削除対象ディレクトリを列挙する (削除は行わない)."""
    predictions_root = predictions_dir or settings_api.prediction_snapshots_dir
    play_root = play_mode_dir or settings_api.play_mode_dir
    plan = LocalUserDataPurgePlan()

    if predictions_root.is_dir():
        for child in sorted(predictions_root.iterdir()):
            if not child.is_dir():
                continue
            if scope == "all" or not is_user_scoped_prediction_dirname(child.name):
                plan.pro_prediction_dirs.append(child)

    if play_root.is_dir():
        for child in sorted(play_root.iterdir()):
            if not child.is_dir():
                continue
            if not _legacy_play_session_state_path(play_root, child.name).is_file():
                continue
            if scope == "all" or not _play_session_has_owner(play_root, child.name):
                plan.play_session_dirs.append(child)

    return plan


def execute_local_user_data_purge(
    *,
    scope: PurgeScope = "legacy",
    dry_run: bool = False,
    predictions_dir: Path | None = None,
    play_mode_dir: Path | None = None,
) -> LocalUserDataPurgeResult:
    """ローカルユーザーデータを削除する."""
    plan = plan_local_user_data_purge(
        scope=scope,
        predictions_dir=predictions_dir,
        play_mode_dir=play_mode_dir,
    )
    result = LocalUserDataPurgeResult(dry_run=dry_run)

    for path in plan.pro_prediction_dirs:
        rel = str(path)
        if dry_run:
            result.deleted_pro_prediction_dirs.append(rel)
            continue
        try:
            shutil.rmtree(path)
        except OSError as exc:
            result.failed_paths.append(rel)
            logger.error("PRO 予測ディレクトリの削除に失敗", path=rel, error=str(exc))
            continue
        result.deleted_pro_prediction_dirs.append(rel)
        logger.info("PRO 予測ディレクトリを削除", path=rel, scope=scope)

    for path in plan.play_session_dirs:
        rel = str(path)
        if dry_run:
            result.deleted_play_session_dirs.append(rel)
            continue
        try:
            shutil.rmtree(path)
        except OSError as exc:
            result.failed_paths.append(rel)
            logger.error("PLAY セッションディレクトリの削除に失敗", path=rel, error=str(exc))
            continue
        result.deleted_play_session_dirs.append(rel)
        logger.info("PLAY セッションディレクトリを削除", path=rel, scope=scope)

    logger.info(
        "ローカルユーザーデータ削除を完了",
        scope=scope,
        dry_run=dry_run,
        pro_count=len(result.deleted_pro_prediction_dirs),
        play_count=len(result.deleted_play_session_dirs),
        failed_count=len(result.failed_paths),
    )
    return result
