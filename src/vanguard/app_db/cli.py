"""app-db CLI — マイグレーション・シード."""

from __future__ import annotations

import argparse
import sys

import structlog

from vanguard.app_db.migrate import run_app_db_migrations
from vanguard.app_db.seed import seed_bootstrap_admin
from vanguard.config import settings_app_db

logger = structlog.get_logger()


def _require_app_db_url() -> None:
    if not settings_app_db.is_configured:
        msg = "VANGUARD_APP_DATABASE_URL が未設定"
        logger.error(msg)
        raise SystemExit(1)


def cmd_migrate() -> None:
    """マイグレーション適用 + bootstrap admin seed."""
    _require_app_db_url()
    run_app_db_migrations()
    seed_bootstrap_admin()


def cmd_seed_bootstrap_admin() -> None:
    """bootstrap admin seed のみ."""
    _require_app_db_url()
    seed_bootstrap_admin()


def main(argv: list[str] | None = None) -> None:
    """エントリーポイント."""
    parser = argparse.ArgumentParser(description="vanguard_app DB 操作")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("migrate", help="Alembic upgrade head + bootstrap seed")
    sub.add_parser("seed-bootstrap-admin", help="bootstrap admin seed のみ")
    args = parser.parse_args(argv)

    if args.command == "migrate":
        cmd_migrate()
    elif args.command == "seed-bootstrap-admin":
        cmd_seed_bootstrap_admin()
    else:
        parser.print_help()
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
