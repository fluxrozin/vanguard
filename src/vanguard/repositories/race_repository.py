"""レース・出馬表の DB 取得."""

import datetime
from typing import TypedDict, cast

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
    start_time: str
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
    COALESCE(to_char(r.start_time_value, 'HH24:MI'), NULLIF(r.start_time, ''), '--:--') AS start_time,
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

_SQL_RACE_ENTRY_ODDS_ANOMALY = """
WITH entry_base AS (
    SELECT
        re.horse_number,
        re.odds_anomaly,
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
    re.horse_number,
    re.odds_anomaly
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


class RaceEntryOddsAnomalyRow(TypedDict):
    horse_number: int
    odds_anomaly: dict[str, object] | None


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
            return [cast(RaceDateRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("開催日一覧の取得に失敗", error=str(e))
        raise QueryError(f"開催日一覧の取得に失敗: {e}") from e


def fetch_races_by_date(race_date: datetime.date) -> list[RaceSummaryRow]:
    """指定日のレース一覧を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACES_BY_DATE, (race_date,))
            return [cast(RaceSummaryRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("レース一覧の取得に失敗", error=str(e), race_date=str(race_date))
        raise QueryError(f"レース一覧の取得に失敗: {e}") from e


def fetch_race_info(race_id: str) -> RaceInfoRow | None:
    """レース基本情報を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_INFO, (race_id,))
            row = cur.fetchone()
            return cast(RaceInfoRow, dict(row)) if row else None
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
            return [cast(RaceEntryRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("出馬表の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"出馬表の取得に失敗: {e}") from e


def fetch_race_entry_odds_anomaly(race_id: str) -> list[RaceEntryOddsAnomalyRow]:
    """指定レースの odds_anomaly を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_column(conn, table_name="race_entries", column_name="odds_anomaly"):
                return []
            if _has_column(conn, table_name="race_entries", column_name="data_division"):
                cur.execute(_SQL_RACE_ENTRY_ODDS_ANOMALY, (race_id,))
            else:
                cur.execute(
                    """
                    SELECT horse_number, odds_anomaly
                    FROM race_entries
                    WHERE race_id = %s
                      AND is_cancelled = false
                      AND exception_cd = '0'
                    ORDER BY horse_number
                    """,
                    (race_id,),
                )
            return [cast(RaceEntryOddsAnomalyRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.warning("odds_anomaly の取得に失敗 (無視して継続)", error=str(e), race_id=race_id)
        return []


_SQL_RACE_FEATURE_DATA = """
SELECT
    re.race_id,
    re.horse_cd,
    re.race_date,
    re.course_cd,
    re.track_cd,
    re.distance,
    re.track_condition_cd,
    re.bracket_number,
    re.horse_number,
    re.horse_name,
    re.horse_sex_cd,
    re.horse_age,
    re.jockey_cd,
    re.trainer_cd,
    re.impost_weight,
    re.body_weight,
    re.weight_diff,
    re.weight_diff_sign,
    re.interval_days,
    re.odds,
    re.popularity,
    re.post_dm_rank,
    r.starter_count,
    r.grade_cd,
    r.weather_cd
FROM race_entries re
JOIN races r ON re.race_id = r.race_id
WHERE re.race_id = %s
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.data_division = (
      SELECT CASE
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '7') THEN '7'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '4') THEN '4'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '5') THEN '5'
          ELSE '7'
      END
  )
ORDER BY re.horse_number
"""

_SQL_ENTRY_STATS_SINGLE = """
WITH base AS (
    SELECT
        res.race_id,
        res.horse_cd,
        COALESCE((res.horse_finish_total->>0)::int, 0)
            + COALESCE((res.horse_finish_total->>1)::int, 0)
            + COALESCE((res.horse_finish_total->>2)::int, 0)
            + COALESCE((res.horse_finish_total->>3)::int, 0)
            + COALESCE((res.horse_finish_total->>4)::int, 0)
            + COALESCE((res.horse_finish_total->>5)::int, 0) AS horse_total_starts,
        COALESCE((res.horse_finish_total->>0)::int, 0) AS horse_total_wins,
        COALESCE((res.horse_finish_total->>0)::int, 0)
            + COALESCE((res.horse_finish_total->>1)::int, 0)
            + COALESCE((res.horse_finish_total->>2)::int, 0) AS horse_total_show,
        COALESCE(res.horse_race_count, 0) AS horse_race_count,
        COALESCE(res.horse_running_style_front, 0) AS horse_running_style_front,
        COALESCE(res.horse_running_style_stalker, 0) AS horse_running_style_stalker,
        COALESCE(res.horse_running_style_closer, 0) AS horse_running_style_closer,
        COALESCE(res.horse_running_style_finisher, 0) AS horse_running_style_finisher,
        COALESCE((res.jockey_career_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_career_finish_turf->>1)::int, 0)
            + COALESCE((res.jockey_career_finish_turf->>2)::int, 0)
            + COALESCE((res.jockey_career_finish_turf->>3)::int, 0)
            + COALESCE((res.jockey_career_finish_turf->>4)::int, 0)
            + COALESCE((res.jockey_career_finish_turf->>5)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>0)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>1)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>2)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>3)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>4)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>5)::int, 0) AS jockey_career_starts,
        COALESCE((res.jockey_career_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>0)::int, 0) AS jockey_career_wins,
        COALESCE((res.jockey_year_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_year_finish_turf->>1)::int, 0)
            + COALESCE((res.jockey_year_finish_turf->>2)::int, 0)
            + COALESCE((res.jockey_year_finish_turf->>3)::int, 0)
            + COALESCE((res.jockey_year_finish_turf->>4)::int, 0)
            + COALESCE((res.jockey_year_finish_turf->>5)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>0)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>1)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>2)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>3)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>4)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>5)::int, 0) AS jockey_year_starts,
        COALESCE((res.jockey_year_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>0)::int, 0) AS jockey_year_wins,
        COALESCE((res.trainer_career_finish_turf->>0)::int, 0)
            + COALESCE((res.trainer_career_finish_turf->>1)::int, 0)
            + COALESCE((res.trainer_career_finish_turf->>2)::int, 0)
            + COALESCE((res.trainer_career_finish_turf->>3)::int, 0)
            + COALESCE((res.trainer_career_finish_turf->>4)::int, 0)
            + COALESCE((res.trainer_career_finish_turf->>5)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>0)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>1)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>2)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>3)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>4)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>5)::int, 0) AS trainer_career_starts,
        COALESCE((res.trainer_career_finish_turf->>0)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>0)::int, 0) AS trainer_career_wins,
        CASE
            WHEN re.course_cd = '01' AND re.track_cd::int < 50 THEN res.horse_finish_sapporo_turf
            WHEN re.course_cd = '01' AND re.track_cd::int >= 50 THEN res.horse_finish_sapporo_dirt
            WHEN re.course_cd = '02' AND re.track_cd::int < 50 THEN res.horse_finish_hakodate_turf
            WHEN re.course_cd = '02' AND re.track_cd::int >= 50 THEN res.horse_finish_hakodate_dirt
            WHEN re.course_cd = '03' AND re.track_cd::int < 50 THEN res.horse_finish_fukushima_turf
            WHEN re.course_cd = '03' AND re.track_cd::int >= 50 THEN res.horse_finish_fukushima_dirt
            WHEN re.course_cd = '04' AND re.track_cd::int < 50 THEN res.horse_finish_niigata_turf
            WHEN re.course_cd = '04' AND re.track_cd::int >= 50 THEN res.horse_finish_niigata_dirt
            WHEN re.course_cd = '05' AND re.track_cd::int < 50 THEN res.horse_finish_tokyo_turf
            WHEN re.course_cd = '05' AND re.track_cd::int >= 50 THEN res.horse_finish_tokyo_dirt
            WHEN re.course_cd = '06' AND re.track_cd::int < 50 THEN res.horse_finish_nakayama_turf
            WHEN re.course_cd = '06' AND re.track_cd::int >= 50 THEN res.horse_finish_nakayama_dirt
            WHEN re.course_cd = '07' AND re.track_cd::int < 50 THEN res.horse_finish_chukyo_turf
            WHEN re.course_cd = '07' AND re.track_cd::int >= 50 THEN res.horse_finish_chukyo_dirt
            WHEN re.course_cd = '08' AND re.track_cd::int < 50 THEN res.horse_finish_kyoto_turf
            WHEN re.course_cd = '08' AND re.track_cd::int >= 50 THEN res.horse_finish_kyoto_dirt
            WHEN re.course_cd = '09' AND re.track_cd::int < 50 THEN res.horse_finish_hanshin_turf
            WHEN re.course_cd = '09' AND re.track_cd::int >= 50 THEN res.horse_finish_hanshin_dirt
            WHEN re.course_cd = '10' AND re.track_cd::int < 50 THEN res.horse_finish_kokura_turf
            WHEN re.course_cd = '10' AND re.track_cd::int >= 50 THEN res.horse_finish_kokura_dirt
        END AS _horse_course_finish,
        CASE
            WHEN re.course_cd = '01' AND re.track_cd::int < 50 THEN res.jockey_career_finish_sapporo_turf
            WHEN re.course_cd = '01' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_sapporo_dirt
            WHEN re.course_cd = '02' AND re.track_cd::int < 50 THEN res.jockey_career_finish_hakodate_turf
            WHEN re.course_cd = '02' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_hakodate_dirt
            WHEN re.course_cd = '03' AND re.track_cd::int < 50 THEN res.jockey_career_finish_fukushima_turf
            WHEN re.course_cd = '03' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_fukushima_dirt
            WHEN re.course_cd = '04' AND re.track_cd::int < 50 THEN res.jockey_career_finish_niigata_turf
            WHEN re.course_cd = '04' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_niigata_dirt
            WHEN re.course_cd = '05' AND re.track_cd::int < 50 THEN res.jockey_career_finish_tokyo_turf
            WHEN re.course_cd = '05' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_tokyo_dirt
            WHEN re.course_cd = '06' AND re.track_cd::int < 50 THEN res.jockey_career_finish_nakayama_turf
            WHEN re.course_cd = '06' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_nakayama_dirt
            WHEN re.course_cd = '07' AND re.track_cd::int < 50 THEN res.jockey_career_finish_chukyo_turf
            WHEN re.course_cd = '07' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_chukyo_dirt
            WHEN re.course_cd = '08' AND re.track_cd::int < 50 THEN res.jockey_career_finish_kyoto_turf
            WHEN re.course_cd = '08' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_kyoto_dirt
            WHEN re.course_cd = '09' AND re.track_cd::int < 50 THEN res.jockey_career_finish_hanshin_turf
            WHEN re.course_cd = '09' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_hanshin_dirt
            WHEN re.course_cd = '10' AND re.track_cd::int < 50 THEN res.jockey_career_finish_kokura_turf
            WHEN re.course_cd = '10' AND re.track_cd::int >= 50 THEN res.jockey_career_finish_kokura_dirt
        END AS _jockey_course_finish
    FROM race_entry_stats res
    JOIN race_entries re ON res.race_id = re.race_id AND res.horse_cd = re.horse_cd
    WHERE res.race_id = %s
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
)
SELECT
    race_id,
    horse_cd,
    horse_total_starts,
    CASE WHEN horse_total_starts > 0 THEN horse_total_wins::float / horse_total_starts ELSE 0 END AS horse_win_rate,
    CASE WHEN horse_total_starts > 0 THEN horse_total_show::float / horse_total_starts ELSE 0 END AS horse_show_rate,
    horse_race_count,
    horse_running_style_front,
    horse_running_style_stalker,
    horse_running_style_closer,
    horse_running_style_finisher,
    CASE WHEN horse_race_count > 0
         THEN horse_running_style_front::float / horse_race_count ELSE 0 END AS horse_front_runner_prob,
    jockey_career_starts,
    jockey_career_wins,
    CASE WHEN jockey_career_starts > 0
         THEN jockey_career_wins::float / jockey_career_starts ELSE 0 END AS jockey_career_win_rate,
    jockey_year_starts,
    jockey_year_wins,
    CASE WHEN jockey_year_starts > 0
         THEN jockey_year_wins::float / jockey_year_starts ELSE 0 END AS jockey_year_win_rate,
    trainer_career_starts,
    trainer_career_wins,
    CASE WHEN trainer_career_starts > 0
         THEN trainer_career_wins::float / trainer_career_starts ELSE 0 END AS trainer_career_win_rate,
    COALESCE((_horse_course_finish->>0)::int, 0) + COALESCE((_horse_course_finish->>1)::int, 0)
        + COALESCE((_horse_course_finish->>2)::int, 0) + COALESCE((_horse_course_finish->>3)::int, 0)
        + COALESCE((_horse_course_finish->>4)::int, 0) + COALESCE((_horse_course_finish->>5)::int, 0)
        AS horse_course_starts,
    CASE WHEN (COALESCE((_horse_course_finish->>0)::int, 0) + COALESCE((_horse_course_finish->>1)::int, 0)
             + COALESCE((_horse_course_finish->>2)::int, 0) + COALESCE((_horse_course_finish->>3)::int, 0)
             + COALESCE((_horse_course_finish->>4)::int, 0) + COALESCE((_horse_course_finish->>5)::int, 0)) > 0
         THEN (COALESCE((_horse_course_finish->>0)::float, 0)
             + COALESCE((_horse_course_finish->>1)::float, 0)
             + COALESCE((_horse_course_finish->>2)::float, 0))
             / (COALESCE((_horse_course_finish->>0)::int, 0) + COALESCE((_horse_course_finish->>1)::int, 0)
                + COALESCE((_horse_course_finish->>2)::int, 0) + COALESCE((_horse_course_finish->>3)::int, 0)
                + COALESCE((_horse_course_finish->>4)::int, 0) + COALESCE((_horse_course_finish->>5)::int, 0))::float
         ELSE 0 END AS horse_course_show_rate,
    COALESCE((_jockey_course_finish->>0)::int, 0) + COALESCE((_jockey_course_finish->>1)::int, 0)
        + COALESCE((_jockey_course_finish->>2)::int, 0) + COALESCE((_jockey_course_finish->>3)::int, 0)
        + COALESCE((_jockey_course_finish->>4)::int, 0) + COALESCE((_jockey_course_finish->>5)::int, 0)
        AS jockey_course_starts,
    CASE WHEN (COALESCE((_jockey_course_finish->>0)::int, 0) + COALESCE((_jockey_course_finish->>1)::int, 0)
             + COALESCE((_jockey_course_finish->>2)::int, 0) + COALESCE((_jockey_course_finish->>3)::int, 0)
             + COALESCE((_jockey_course_finish->>4)::int, 0) + COALESCE((_jockey_course_finish->>5)::int, 0)) > 0
         THEN COALESCE((_jockey_course_finish->>0)::float, 0)
             / (COALESCE((_jockey_course_finish->>0)::int, 0) + COALESCE((_jockey_course_finish->>1)::int, 0)
                + COALESCE((_jockey_course_finish->>2)::int, 0) + COALESCE((_jockey_course_finish->>3)::int, 0)
                + COALESCE((_jockey_course_finish->>4)::int, 0) + COALESCE((_jockey_course_finish->>5)::int, 0))::float
         ELSE 0 END AS jockey_course_win_rate
FROM base
"""

_SQL_PREVIOUS_RACES_SINGLE = """
SELECT
    vhp.horse_cd,
    vhp.race_date AS target_race_date,
    vhp.post_final_position AS prev_position,
    vhp.post_last_3f_time AS prev_last_3f,
    vhp.post_speed_figure_nishida AS prev_speed_nishida,
    vhp.grade_cd AS prev_grade_cd,
    ROW_NUMBER() OVER (
        PARTITION BY vhp.horse_cd
        ORDER BY vhp.race_date DESC
    ) AS prev_rank
FROM v_horse_previous_races vhp
WHERE vhp.horse_cd = ANY(%s)
  AND vhp.race_date = %s
"""

_SQL_DISCOURSE_EVAL_SINGLE = """
SELECT
    ree.race_id,
    ree.horse_number,
    ree.kb_discourse_evaluation AS discourse_evaluation,
    ree.nk_stable_evaluation,
    ree.nk_training_evaluation
FROM race_entries_extra ree
WHERE ree.race_id = %s
"""


def fetch_race_feature_data(race_id: str) -> list[dict[str, object]]:
    """リアルタイム推論用に 1 レース分の出馬データを取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_FEATURE_DATA, (race_id, race_id, race_id, race_id))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error("推論用出馬データ取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"推論用出馬データ取得に失敗: {e}") from e


def fetch_entry_stats_single(race_id: str) -> list[dict[str, object]]:
    """リアルタイム推論用に 1 レース分の出走時点統計を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_ENTRY_STATS_SINGLE, (race_id,))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error("推論用統計取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"推論用統計取得に失敗: {e}") from e


def fetch_previous_races_single(horse_cds: list[str], race_date: datetime.date) -> list[dict[str, object]]:
    """リアルタイム推論用に対象馬の前走データを取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_PREVIOUS_RACES_SINGLE, (horse_cds, race_date))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error("推論用前走データ取得に失敗", error=str(e))
        raise QueryError(f"推論用前走データ取得に失敗: {e}") from e


def fetch_discourse_eval_single(race_id: str) -> list[dict[str, object]]:
    """リアルタイム推論用に 1 レース分の談話評価を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_DISCOURSE_EVAL_SINGLE, (race_id,))
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.warning("推論用談話評価取得に失敗 (無視して継続)", error=str(e), race_id=race_id)
        return []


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
