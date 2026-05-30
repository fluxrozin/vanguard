"""レース単位の払戻取得."""

from collections.abc import Sequence
from typing import Any, TypedDict, cast

import psycopg2.extensions
import structlog

from vanguard.db.connection import dict_cursor, get_connection
from vanguard.exceptions import QueryError

logger = structlog.get_logger()

_RACE_ID_CHUNK = 2000

_SQL_PAYOUTS_FOR_RACE = """
SELECT
    race_id,
    payout_type,
    horse_numbers,
    payout_amount
FROM payouts
WHERE race_id = %s
"""

_SQL_PAYOUTS_FOR_RACES = """
SELECT
    race_id,
    payout_type,
    horse_numbers,
    payout_amount
FROM payouts
WHERE race_id = ANY(%s)
ORDER BY race_id, payout_type, horse_numbers
"""


class PayoutRow(TypedDict):
    """payouts 1 行."""

    race_id: str
    payout_type: str
    horse_numbers: object
    payout_amount: int


def _coerce_payout_amount(raw: object) -> int:
    """NULL や欠損を 0 として整数化する."""
    if raw is None:
        return 0
    return int(cast(Any, raw))


_dict_cursor = dict_cursor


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
                    "payout_type": str(row["payout_type"] or ""),
                    "horse_numbers": row["horse_numbers"],
                    "payout_amount": _coerce_payout_amount(row["payout_amount"]),
                },
            )
        )
    return out


_SQL_RACE_IDS_WITH_PAYOUTS = """
SELECT DISTINCT race_id
FROM payouts
WHERE race_id = ANY(%s)
  AND payout_amount > 0
"""


def fetch_race_ids_with_payouts(race_ids: Sequence[str]) -> frozenset[str]:
    """払戻が 1 件以上存在する race_id の集合を返す."""
    if not race_ids:
        return frozenset()
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_IDS_WITH_PAYOUTS, (list(race_ids),))
            return frozenset(str(row["race_id"]) for row in cur.fetchall())
    except psycopg2.Error as e:
        logger.error("払戻有無の一括取得に失敗", error=str(e), race_count=len(race_ids))
        raise QueryError(f"払戻有無の一括取得に失敗: {e}") from e


def _fetch_payouts_for_races_chunk(race_ids: list[str]) -> list[PayoutRow]:
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_PAYOUTS_FOR_RACES, (race_ids,))
            rows = cur.fetchall()
    except psycopg2.Error as e:
        logger.error("払戻の一括取得に失敗", error=str(e), n_race_ids=len(race_ids))
        raise QueryError(f"払戻の一括取得に失敗: {e}") from e
    out: list[PayoutRow] = []
    for r in rows:
        row = dict(r)
        out.append(
            cast(
                PayoutRow,
                {
                    "race_id": str(row["race_id"]),
                    "payout_type": str(row["payout_type"] or ""),
                    "horse_numbers": row["horse_numbers"],
                    "payout_amount": _coerce_payout_amount(row["payout_amount"]),
                },
            )
        )
    return out


def fetch_payouts_for_races(race_ids: Sequence[str]) -> list[PayoutRow]:
    """複数レースの払戻行をまとめて返す (race_id 順)."""
    ids = sorted({str(rid).strip() for rid in race_ids if str(rid).strip()})
    if not ids:
        return []
    merged: list[PayoutRow] = []
    for i in range(0, len(ids), _RACE_ID_CHUNK):
        merged.extend(_fetch_payouts_for_races_chunk(ids[i : i + _RACE_ID_CHUNK]))
    return merged
