"""vanguard_app DB シード — bootstrap admin 等."""

from __future__ import annotations

import structlog

from vanguard.app_db.connection import get_app_connection
from vanguard.config import settings_app_auth, settings_user_budget_defaults

logger = structlog.get_logger()


def seed_bootstrap_admin() -> bool:
    """admin が 0 名のときのみ bootstrap admin を投入する.

    ``VANGUARD_BOOTSTRAP_ADMIN_EMAIL`` が設定されている場合に限り実行する。
    既に admin が存在する場合、または email が未設定の場合は何もしない。

    Returns:
        新規 admin を INSERT した場合 True。それ以外 False.
    """
    email = settings_app_auth.bootstrap_admin_email.strip().lower()
    if not email:
        logger.debug("bootstrap admin: email 未設定のためスキップ")
        return False

    defaults = settings_user_budget_defaults
    with get_app_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM users WHERE role = %s", ("admin",))
            row = cur.fetchone()
            admin_count = int(row[0]) if row is not None else 0
            if admin_count > 0:
                logger.debug("bootstrap admin: 既存 admin ありのためスキップ", admin_count=admin_count)
                return False

            cur.execute(
                """
                INSERT INTO users (
                  email,
                  display_name,
                  role,
                  status,
                  kelly_bankroll_jpy,
                  max_bet_per_race_jpy,
                  max_bet_per_day_jpy
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (email) DO NOTHING
                """,
                (
                    email,
                    email.split("@", maxsplit=1)[0],
                    "admin",
                    "active",
                    defaults.kelly_bankroll_jpy,
                    defaults.max_bet_per_race_jpy,
                    defaults.max_bet_per_day_jpy,
                ),
            )
            inserted = cur.rowcount > 0
        conn.commit()

    if inserted:
        logger.info("bootstrap admin を投入", email=email)
    else:
        logger.debug("bootstrap admin: email 衝突のため INSERT なし", email=email)
    return inserted
