"""user_race_manual_lock テーブル操作 — 手動予測優先."""

from __future__ import annotations

from datetime import date

import structlog

from vanguard.app_db.connection import dict_cursor, get_app_connection
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()


def has_manual_prediction_lock(*, user_id: str, race_id: str, race_date: date) -> bool:
    """手動予測 lock が存在するか."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                SELECT 1
                FROM user_race_manual_lock
                WHERE user_id = %s::uuid AND race_id = %s AND race_date = %s
                """,
                (user_id, race_id, race_date),
            )
            row = cur.fetchone()
    except DbConnectionError:
        return False
    return row is not None


def upsert_manual_prediction_lock(*, user_id: str, race_id: str, race_date: date) -> None:
    """手動 PRO 予測成功時に lock を upsert する."""
    try:
        with get_app_connection() as conn, dict_cursor(conn) as cur:
            cur.execute(
                """
                INSERT INTO user_race_manual_lock (user_id, race_id, race_date, locked_at)
                VALUES (%s::uuid, %s, %s, now())
                ON CONFLICT (user_id, race_id, race_date)
                DO UPDATE SET locked_at = now()
                """,
                (user_id, race_id, race_date),
            )
            conn.commit()
    except DbConnectionError:
        logger.warning(
            "手動予測 lock の保存に失敗した (app-db 未接続)",
            user_id=user_id,
            race_id=race_id,
            race_date=str(race_date),
        )
        return
    logger.info(
        "手動予測 lock を記録",
        user_id=user_id,
        race_id=race_id,
        race_date=str(race_date),
    )
