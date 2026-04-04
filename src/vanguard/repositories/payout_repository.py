"""レース単位の払戻取得."""

from typing import TypedDict, cast

import psycopg2
import psycopg2.extensions
import structlog

from vanguard.db.connection import get_connection
from vanguard.exceptions import QueryError

logger = structlog.get_logger()

_SQL_PAYOUTS_FOR_RACE = """
SELECT
    race_id,
    payout_type,
    horse_numbers,
    payout_amount
FROM payouts
WHERE race_id = %s
"""


class PayoutRow(TypedDict):
    """payouts 1 行."""

    race_id: str
    payout_type: str
    horse_numbers: object
    payout_amount: int


def _dict_cursor(conn: psycopg2.extensions.connection) -> psycopg2.extensions.cursor:
    import psycopg2.extras

    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def fetch_payouts_for_race(race_id: str) -> list[PayoutRow]:
    """指定レースの払戻行をすべて返す."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_PAYOUTS_FOR_RACE, (race_id,))
            rows = cur.fetchall()
    except psycopg2.Error as e:
        logger.error("払戻の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"払戻の取得に失敗: {e}") from e
    out: list[PayoutRow] = []
    for r in rows:
        row = dict(r)
        out.append(
            cast(
                PayoutRow,
                {
                    "race_id": str(row["race_id"]),
                    "payout_type": str(row["payout_type"]),
                    "horse_numbers": row["horse_numbers"],
                    "payout_amount": int(row["payout_amount"]),
                },
            )
        )
    return out
