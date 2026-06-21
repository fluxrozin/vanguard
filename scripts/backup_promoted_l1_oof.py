"""promoted L1 OOF バックアップ CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.promoted_l1_oof_backup import (
    DEFAULT_BACKUP_ROOT,
    PromotedL1OofBackupConfig,
    backup_promoted_l1_oof,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="promoted L1 OOF を再生成前にバックアップする")
    parser.add_argument("--backup-root", type=Path, default=DEFAULT_BACKUP_ROOT)
    parser.add_argument("--reason", type=str, default="pre_regeneration")
    parser.add_argument("--backup-id", type=str, default=None, help="省略時は UTC タイムスタンプ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = backup_promoted_l1_oof(
        cfg=PromotedL1OofBackupConfig(
            backup_root=args.backup_root,
            reason=args.reason,
            backup_id=args.backup_id,
        )
    )
    logger.info(
        "backup_promoted_l1_oof_cli_complete",
        backup_root=artifact["backup_root"],
        file_count=len(artifact["files"]),
    )


if __name__ == "__main__":
    main()
