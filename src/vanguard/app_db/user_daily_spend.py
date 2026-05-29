"""user_daily_spend テーブル操作."""

from __future__ import annotations

from datetime import date

import structlog

from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()


def get_user_daily_spent_jpy(*, user_id: str, race_date: date) -> int:
    """指定日の消費済み賭け金合計 (円) を返す."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                SELECT spent_jpy
                FROM user_daily_spend
                WHERE user_id = %s::uuid AND race_date = %s
                """,
                (user_id, race_date),
            )
            row = cur.fetchone()
    except DbConnectionError:
        return 0
    if row is None:
        return 0
    return int(row["spent_jpy"])


def record_user_daily_spend(*, user_id: str, race_date: date, amount_jpy: int) -> None:
    """BET 確定時に日次消費を加算する."""
    if amount_jpy <= 0:
        return
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                INSERT INTO user_daily_spend (user_id, race_date, spent_jpy)
                VALUES (%s::uuid, %s, %s)
                ON CONFLICT (user_id, race_date)
                DO UPDATE SET spent_jpy = user_daily_spend.spent_jpy + EXCLUDED.spent_jpy
                """,
                (user_id, race_date, amount_jpy),
            )
            conn.commit()
    except DbConnectionError:
        logger.warning(
            "日次消費の記録に失敗した (app-db 未接続)",
            user_id=user_id,
            race_date=str(race_date),
            amount_jpy=amount_jpy,
        )
        return
    logger.debug(
        "日次消費を記録",
        user_id=user_id,
        race_date=str(race_date),
        amount_jpy=amount_jpy,
    )
