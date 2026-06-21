"""promoted L1 OOF (t5 校正源 · t6 materialize 先) のバックアップ."""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.phase_t_t6_q_asset_reconnect import PROMOTED_OOF_ROOT
from vanguard.analysis.phase_t_t6b_limited_backtest import EXT_A_CALIBRATED_OOF_ROOT

logger = structlog.get_logger()

APPROACH = "promoted_l1_oof_backup"
APPROACH_VERSION = "promoted_l1_oof_backup_v1"
DEFAULT_BACKUP_ROOT = Path("artifacts/backups/promoted_l1_oof")
OOF_GLOB = "oof_predictions*.csv"

PROMOTED_L1_SOURCE_ROOTS: dict[str, Path] = {
    "t5_calibrated": EXT_A_CALIBRATED_OOF_ROOT,
    "t6_materialized": PROMOTED_OOF_ROOT,
}


class PromotedL1OofBackupFile(TypedDict):
    source_key: str
    relative_path: str
    backup_path: str
    row_count: int
    sha256: str
    size_bytes: int


class PromotedL1OofBackupArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    backup_id: str
    reason: str
    backup_root: str
    files: list[PromotedL1OofBackupFile]
    missing_roots: list[str]


@dataclass(frozen=True)
class PromotedL1OofBackupConfig:
    backup_root: Path = DEFAULT_BACKUP_ROOT
    reason: str = "pre_regeneration"
    backup_id: str | None = None


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _count_csv_rows(path: Path) -> int:
    with path.open(encoding="utf-8") as handle:
        return max(sum(1 for _ in handle) - 1, 0)


def _collect_oof_files(source_root: Path) -> list[Path]:
    if not source_root.is_dir():
        return []
    return sorted(source_root.glob(OOF_GLOB))


def backup_promoted_l1_oof(
    *,
    cfg: PromotedL1OofBackupConfig | None = None,
) -> PromotedL1OofBackupArtifact:
    """promoted L1 OOF をタイムスタンプ付きディレクトリへコピーし manifest を返す."""
    config = cfg or PromotedL1OofBackupConfig()
    backup_id = config.backup_id or datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    target_root = config.backup_root / backup_id
    target_root.mkdir(parents=True, exist_ok=True)

    files: list[PromotedL1OofBackupFile] = []
    missing_roots: list[str] = []

    for source_key, source_root in PROMOTED_L1_SOURCE_ROOTS.items():
        oof_files = _collect_oof_files(source_root)
        if not oof_files:
            missing_roots.append(f"{source_key}:{source_root}")
            continue
        for source_path in oof_files:
            relative = Path(source_key) / source_path.name
            backup_path = target_root / relative
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, backup_path)
            files.append(
                PromotedL1OofBackupFile(
                    source_key=source_key,
                    relative_path=str(relative),
                    backup_path=str(backup_path),
                    row_count=_count_csv_rows(source_path),
                    sha256=_sha256_file(source_path),
                    size_bytes=source_path.stat().st_size,
                )
            )

    artifact: PromotedL1OofBackupArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "backup_id": backup_id,
        "reason": config.reason,
        "backup_root": str(target_root),
        "files": files,
        "missing_roots": missing_roots,
    }
    manifest_path = target_root / "manifest.json"
    manifest_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "promoted_l1_oof_backup_complete",
        backup_id=backup_id,
        file_count=len(files),
        missing_roots=missing_roots,
    )
    return artifact
