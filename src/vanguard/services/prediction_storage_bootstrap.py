"""予測スナップショット保存先の起動時確認."""

from __future__ import annotations

from pathlib import Path

import structlog

from vanguard.config import settings_api

logger = structlog.get_logger()


def _probe_writable_dir(path: Path) -> None:
    """ディレクトリを作成し、一時ファイルで書き込み可否を確認する."""
    path.mkdir(parents=True, exist_ok=True)
    probe = path / ".write_probe"
    probe.write_text("ok\n", encoding="utf-8")
    probe.unlink()


def ensure_prediction_storage_ready() -> None:
    """予測 JSON の保存先が書き込み可能であることを起動時に確認する."""
    targets = (
        ("prediction_snapshots", settings_api.prediction_snapshots_dir),
        ("play_mode", settings_api.play_mode_dir),
    )
    for label, path in targets:
        try:
            _probe_writable_dir(path)
        except OSError as exc:
            logger.error(
                "予測ストレージが書き込み不可である",
                storage=label,
                path=str(path),
                error=str(exc),
            )
