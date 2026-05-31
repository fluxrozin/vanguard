"""OTP-E: ``popularity_shift`` 用のデータ到達調査."""

from __future__ import annotations

from typing import Any

import structlog

from vanguard.db.connection import get_connection

logger = structlog.get_logger()

_OAKS_SAMPLE_RACE_ID = "202605240511"


def probe_odds_win_history_columns() -> list[str]:
    """``odds_win_history`` の列一覧 (public スキーマ)."""
    sql = """
    SELECT column_name
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = 'odds_win_history'
    ORDER BY ordinal_position
    """
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
        return [str(row[0]) for row in rows]
    except Exception as e:
        logger.warning("information_schema 参照失敗", error=str(e))
        return []


def probe_popularity_shift_data(race_id: str = _OAKS_SAMPLE_RACE_ID) -> dict[str, Any]:
    """人気系列が履歴から取れるか、オークス 1 レースで要約する."""
    columns = probe_odds_win_history_columns()
    has_popularity_col = "popularity" in columns

    history_pop_rows = 0
    entries_pop_distinct = 0
    try:
        with get_connection() as conn, conn.cursor() as cur:
            if has_popularity_col:
                cur.execute(
                    """
                        SELECT COUNT(*) FROM odds_win_history
                        WHERE race_id = %s AND popularity IS NOT NULL
                        """,
                    (race_id,),
                )
                row = cur.fetchone()
                history_pop_rows = int(row[0]) if row else 0
            else:
                history_pop_rows = 0

            cur.execute(
                """
                    SELECT COUNT(DISTINCT popularity) FROM race_entries
                    WHERE race_id = %s AND popularity IS NOT NULL AND popularity > 0
                    """,
                (race_id,),
            )
            row2 = cur.fetchone()
            entries_pop_distinct = int(row2[0]) if row2 else 0
    except Exception as e:
        logger.warning("人気プローブ SQL 失敗", error=str(e), race_id=race_id)
        return {
            "race_id": race_id,
            "odds_win_history_columns": columns,
            "has_popularity_column": has_popularity_col,
            "error": str(e),
        }

    return {
        "race_id": race_id,
        "odds_win_history_columns": columns,
        "has_popularity_column": has_popularity_col,
        "history_rows_with_popularity": history_pop_rows,
        "race_entries_distinct_popularity": entries_pop_distinct,
        "popularity_shift_feasible": bool(has_popularity_col and history_pop_rows > 0),
        "note": (
            "race_entries.popularity は確定後スナップショットのみのため、"
            "時系列 popularity_shift には odds_win_history 等の列が必要"
        ),
    }
