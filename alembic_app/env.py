"""Alembic 環境 — vanguard_app DB 専用."""

from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from vanguard.config import settings_app_db

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = None


def _database_url() -> str:
    url = os.environ.get("VANGUARD_APP_DATABASE_URL", "").strip() or settings_app_db.database_url.strip()
    if not url:
        msg = "VANGUARD_APP_DATABASE_URL が未設定"
        raise RuntimeError(msg)
    return url.replace("postgresql://", "postgresql+psycopg2://", 1).replace(
        "postgres://",
        "postgresql+psycopg2://",
        1,
    )


def run_migrations_offline() -> None:
    """オフラインモードでマイグレーションを実行する."""
    url = _database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """オンラインモードでマイグレーションを実行する."""
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = _database_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
