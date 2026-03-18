"""レース・出馬表の DB 取得."""

import datetime
from typing import TypedDict

import psycopg2.extensions
import structlog

from vanguard.db.connection import get_connection
from vanguard.exceptions import QueryError

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# TypedDict: SQL の戻り値を型付け
# ---------------------------------------------------------------------------


class RaceDateRow(TypedDict):
    race_date: datetime.date


class RaceSummaryRow(TypedDict):
    race_id: str
    race_name: str
    course_cd: str
    track_cd: str
    distance: int
    start_time: str
    track_condition_cd: str
    weather_cd: str
    grade_cd: str | None
    starter_count: int


class RaceEntryRow(TypedDict):
    bracket_number: int
    horse_number: int
    horse_name: str
    horse_sex_cd: str
    horse_age: int
    jockey_name: str
    trainer_name: str
    impost_weight: float
    body_weight: int | None
    weight_diff: int | None
    weight_diff_sign: str | None
    odds: float | None
    popularity: int | None


class RaceInfoRow(TypedDict):
    race_id: str
    race_name: str
    race_date: datetime.date
    course_cd: str
    track_cd: str
    distance: int
    track_condition_cd: str
    weather_cd: str
    grade_cd: str | None
    starter_count: int


# ---------------------------------------------------------------------------
# SQL
# ---------------------------------------------------------------------------

_SQL_RACE_DATES = """
SELECT DISTINCT r.race_date
FROM races r
WHERE r.race_date IS NOT NULL
  AND COALESCE(r.status, '') <> 'CANCELLED'
  AND r.course_cd IN ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10')
ORDER BY r.race_date DESC
"""

_SQL_RACES_BY_DATE = """
SELECT
    r.race_id,
    COALESCE(r.race_name, '') AS race_name,
    r.course_cd,
    r.track_cd,
    r.distance,
    COALESCE(to_char(r.start_time_value, 'HH24:MI'), NULLIF(r.start_time, ''), '--:--') AS start_time,
    COALESCE(r.track_condition_cd, '0') AS track_condition_cd,
    r.weather_cd,
    r.grade_cd,
    COALESCE(
        NULLIF(r.starter_count, 0),
        (
            SELECT COUNT(*)
            FROM race_entries re
            WHERE re.race_id = r.race_id
              AND re.is_cancelled = false
              AND re.exception_cd = '0'
        ),
        0
    ) AS starter_count
FROM races r
WHERE r.race_date = %s
  AND COALESCE(r.status, '') <> 'CANCELLED'
  AND r.course_cd IN ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10')
ORDER BY r.race_id
"""

_SQL_RACE_INFO = """
SELECT
    r.race_id,
    COALESCE(r.race_name, '') AS race_name,
    r.race_date,
    r.course_cd,
    r.track_cd,
    r.distance,
    COALESCE(r.track_condition_cd, '0') AS track_condition_cd,
    r.weather_cd,
    r.grade_cd,
    COALESCE(
        NULLIF(r.starter_count, 0),
        (
            SELECT COUNT(*)
            FROM race_entries re
            WHERE re.race_id = r.race_id
              AND re.is_cancelled = false
              AND re.exception_cd = '0'
        ),
        0
    ) AS starter_count
FROM races r
WHERE r.race_id = %s
  AND COALESCE(r.status, '') <> 'CANCELLED'
LIMIT 1
"""

_SQL_RACE_ENTRIES = """
SELECT
    re.bracket_number,
    re.horse_number,
    re.horse_name,
    re.horse_sex_cd,
    re.horse_age,
    COALESCE(re.jockey_name, re.jockey_cd) AS jockey_name,
    COALESCE(re.trainer_name, re.trainer_cd) AS trainer_name,
    re.impost_weight,
    re.body_weight,
    re.weight_diff,
    re.weight_diff_sign,
    re.odds,
    re.popularity
FROM race_entries re
WHERE re.race_id = %s
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
ORDER BY re.horse_number
"""


def _dict_cursor(conn: psycopg2.extensions.connection) -> psycopg2.extensions.cursor:
    """RealDictCursor を返す."""
    import psycopg2.extras

    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def fetch_race_dates() -> list[RaceDateRow]:
    """開催日一覧を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_DATES)
            return [dict(row) for row in cur.fetchall()]  # type: ignore[misc]
    except Exception as e:
        logger.error("開催日一覧の取得に失敗", error=str(e))
        raise QueryError(f"開催日一覧の取得に失敗: {e}") from e


def fetch_races_by_date(race_date: datetime.date) -> list[RaceSummaryRow]:
    """指定日のレース一覧を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACES_BY_DATE, (race_date,))
            return [dict(row) for row in cur.fetchall()]  # type: ignore[misc]
    except Exception as e:
        logger.error("レース一覧の取得に失敗", error=str(e), race_date=str(race_date))
        raise QueryError(f"レース一覧の取得に失敗: {e}") from e


def fetch_race_info(race_id: str) -> RaceInfoRow | None:
    """レース基本情報を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_INFO, (race_id,))
            row = cur.fetchone()
            return dict(row) if row else None  # type: ignore[arg-type,return-value]
    except Exception as e:
        logger.error("レース情報の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"レース情報の取得に失敗: {e}") from e


def fetch_race_entries(race_id: str) -> list[RaceEntryRow]:
    """指定レースの出馬表を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_ENTRIES, (race_id,))
            return [dict(row) for row in cur.fetchall()]  # type: ignore[misc]
    except Exception as e:
        logger.error("出馬表の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"出馬表の取得に失敗: {e}") from e
