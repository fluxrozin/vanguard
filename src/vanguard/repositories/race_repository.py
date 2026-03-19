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
    race_name_short_10: str | None
    race_name_netkeiba: str | None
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
    race_name_short_10: str | None
    race_name_netkeiba: str | None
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
    r.race_name_short_10,
    r.race_name_netkeiba,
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
    r.race_name_short_10,
    r.race_name_netkeiba,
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

_SQL_RACE_ENTRIES_LEGACY = """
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

_SQL_RACE_ENTRIES_WITH_DIVISION = """
WITH entry_base AS (
    SELECT
        re.bracket_number,
        re.horse_number,
        re.horse_name,
        re.horse_sex_cd,
        re.horse_age,
        re.jockey_name,
        re.jockey_cd,
        re.trainer_name,
        re.trainer_cd,
        re.impost_weight,
        re.body_weight,
        re.weight_diff,
        re.weight_diff_sign,
        re.odds,
        re.popularity,
        re.data_division
    FROM race_entries re
    WHERE re.race_id = %s
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
),
preferred_division AS (
    SELECT CASE
        WHEN EXISTS (SELECT 1 FROM entry_base WHERE data_division = '4') THEN '4'
        WHEN EXISTS (SELECT 1 FROM entry_base WHERE data_division = '5') THEN '5'
        WHEN EXISTS (SELECT 1 FROM entry_base WHERE data_division = '7') THEN '7'
        ELSE NULL
    END AS data_division
)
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
FROM entry_base re
CROSS JOIN preferred_division pd
WHERE (
    pd.data_division IS NOT NULL
    AND re.data_division = pd.data_division
) OR (
    pd.data_division IS NULL
    AND COALESCE(re.data_division, '') <> '1'
)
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
            if _has_column(conn, table_name="race_entries", column_name="data_division"):
                cur.execute(_SQL_RACE_ENTRIES_WITH_DIVISION, (race_id,))
            else:
                cur.execute(_SQL_RACE_ENTRIES_LEGACY, (race_id,))
            return [dict(row) for row in cur.fetchall()]  # type: ignore[misc]
    except Exception as e:
        logger.error("出馬表の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"出馬表の取得に失敗: {e}") from e


def _has_column(
    conn: psycopg2.extensions.connection,
    *,
    table_name: str,
    column_name: str,
) -> bool:
    sql = """
    SELECT 1
    FROM information_schema.columns
    WHERE table_schema = 'public'
      AND table_name = %s
      AND column_name = %s
    LIMIT 1
    """
    with _dict_cursor(conn) as cur:
        cur.execute(sql, (table_name, column_name))
        return cur.fetchone() is not None


def fetch_race_data_timestamp(
    race_id: str,
) -> tuple[datetime.datetime | None, datetime.datetime | None, str | None]:
    """race_id に紐づく DB 最終更新時刻を返す.

    返り値:
        (min_timestamp, max_timestamp, source)
        source は採用した列の識別子(例: race_entries.updated_at)である。
        取得できない場合は (None, None, None) を返す。
    """
    candidate_specs = [
        ("race_entries", "updated_at", True),
        ("races", "updated_at", False),
        ("race_entries", "created_at", True),
        ("races", "created_at", False),
    ]
    try:
        with get_connection() as conn:
            for table_name, column_name, is_entry_table in candidate_specs:
                if not _has_column(conn, table_name=table_name, column_name=column_name):
                    continue
                if is_entry_table:
                    sql = f"""
                    SELECT MIN({column_name}) AS min_ts, MAX({column_name}) AS max_ts
                    FROM race_entries
                    WHERE race_id = %s
                    """
                else:
                    sql = f"""
                    SELECT MIN({column_name}) AS min_ts, MAX({column_name}) AS max_ts
                    FROM races
                    WHERE race_id = %s
                    """
                with _dict_cursor(conn) as cur:
                    cur.execute(sql, (race_id,))
                    row = cur.fetchone()
                min_ts = row.get("min_ts") if row else None
                max_ts = row.get("max_ts") if row else None
                if isinstance(min_ts, datetime.datetime) and isinstance(max_ts, datetime.datetime):
                    # 優先順フォールバックで最初に取得できた列を返す。
                    return min_ts, max_ts, f"{table_name}.{column_name}"
            return None, None, None
    except Exception as e:
        logger.warning("DB最終更新時刻の取得に失敗したため省略", race_id=race_id, error=str(e))
        return None, None, None
