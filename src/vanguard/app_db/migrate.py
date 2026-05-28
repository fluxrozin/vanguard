"""vanguard_app DB マイグレーション実行."""

from __future__ import annotations

from pathlib import Path

import structlog
from alembic import command
from alembic.config import Config

logger = structlog.get_logger()

_ALEMBIC_INI = Path(__file__).resolve().parents[3] / "alembic_app.ini"


def run_app_db_migrations() -> None:
    """Alembic で vanguard_app のマイグレーションを head まで適用する."""
    cfg = Config(str(_ALEMBIC_INI))
    logger.info("app-db マイグレーション開始")
    command.upgrade(cfg, "head")
    logger.info("app-db マイグレーション完了")
