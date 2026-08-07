"""レース・出馬表の DB 取得."""

import datetime
from collections.abc import Sequence
from dataclasses import dataclass
from typing import NotRequired, TypedDict, cast

import psycopg2.extensions
import structlog

from vanguard.db.connection import dict_cursor, get_connection
from vanguard.exceptions import QueryError

logger = structlog.get_logger()

# リアルタイム前走取得のルックバック (複数走トレンドは最大 5 走。3 年で十分)
_PREVIOUS_RACES_SINGLE_LOOKBACK_DAYS = 1095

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
    race_name_bracket: str | None
    course_cd: str
    track_cd: str
    distance: int
    start_time: str
    track_condition_cd: str
    weather_cd: str
    grade_cd: str | None
    starter_count: int
    data_division: str | None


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
    # post_final_position 列が無い環境ではキー自体が付与されない。
    finish_position: NotRequired[int | None]


class RaceMaidenMetaRow(TypedDict):
    """新馬戦判定用の最小メタ."""

    race_id: str
    race_name: str
    eligibility_codes: list[str] | None
    eligibility_name: str | None


class RaceInfoRow(TypedDict):
    race_id: str
    race_name: str
    race_name_short_10: str | None
    race_name_netkeiba: str | None
    race_name_bracket: str | None
    race_date: datetime.date
    start_time: str
    course_cd: str
    track_cd: str
    course_type_cd: str | None
    distance: int
    track_condition_cd: str
    weather_cd: str
    grade_cd: str | None
    race_type_cd: str | None
    qualification_cd: str | None
    weight_class_cd: str | None
    eligibility_codes: list[str] | None
    eligibility_name: str | None
    starter_count: int
    data_division: str | None
    round_number: int | None
    day_number: int | None


class ResultPlaceRow(TypedDict):
    """確定着順 1〜3 位(評価 UI 向け)."""

    finish_position: int
    horse_number: int
    horse_name: str


# ---------------------------------------------------------------------------
# SQL
# ---------------------------------------------------------------------------

# race_entries の代表 data_division 選択 (一覧 API と同一優先順)。
_SQL_PREFERRED_DATA_DIVISION_CASE = """
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '7') THEN '7'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '6') THEN '6'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '5') THEN '5'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '4') THEN '4'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '3') THEN '3'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '2') THEN '2'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '1') THEN '1'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '0') THEN '0'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = '9') THEN '9'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = 'A') THEN 'A'
        WHEN EXISTS (SELECT 1 FROM entry_base x WHERE x.data_division = 'B') THEN 'B'
        ELSE NULL
"""

# races.starter_count が 0 のときのフォールバック。
# 出走馬名表 (data_division='1') は馬番 NULL が多く、本番区分と併存すると COUNT(*) が約 2 倍になる。
# 自動予測の t6 カバレッジ分母が 0.5 に張り付く原因になるため、馬番あり・名表以外だけを数える。
_SQL_STARTER_COUNT_COALESCE = """
    COALESCE(
        NULLIF(r.starter_count, 0),
        (
            SELECT COUNT(DISTINCT re.horse_number)
            FROM race_entries re
            WHERE re.race_id = r.race_id
              AND re.is_cancelled = false
              AND re.exception_cd = '0'
              AND re.horse_number IS NOT NULL
              AND COALESCE(re.data_division, '') <> '1'
        ),
        0
    )
"""

# 出馬表 UI に表示可能な出走馬が存在するか。data_division='1' 出走馬名表のみは除外する。
_SQL_HAS_DISPLAYABLE_RACE_ENTRIES = """
EXISTS (
  SELECT 1
  FROM race_entries re
  WHERE re.race_id = r.race_id
    AND re.is_cancelled = false
    AND re.exception_cd = '0'
    AND (
      re.data_division IN ('4', '5', '7')
      OR COALESCE(re.data_division, '') NOT IN ('0', '1', '9')
    )
)
"""

_SQL_RACE_DATES = f"""
SELECT DISTINCT r.race_date
FROM races r
WHERE r.race_date IS NOT NULL
  AND COALESCE(r.status, '') <> 'CANCELLED'
  AND r.course_cd IN ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10')
  AND {_SQL_HAS_DISPLAYABLE_RACE_ENTRIES.strip()}
ORDER BY r.race_date DESC
"""

_SQL_RACE_DATE_FILTER = f"""
  COALESCE(r.status, '') <> 'CANCELLED'
  AND r.course_cd IN ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10')
  AND {_SQL_HAS_DISPLAYABLE_RACE_ENTRIES.strip()}
"""

_SQL_DEFAULT_RACE_DATE_ON_OR_AFTER = f"""
SELECT MIN(r.race_date) AS race_date
FROM races r
WHERE r.race_date IS NOT NULL
  AND r.race_date >= %s
  AND {_SQL_RACE_DATE_FILTER.strip()}
"""

_SQL_DEFAULT_RACE_DATE_BEFORE = f"""
SELECT MAX(r.race_date) AS race_date
FROM races r
WHERE r.race_date IS NOT NULL
  AND r.race_date < %s
  AND {_SQL_RACE_DATE_FILTER.strip()}
"""

_SQL_RACES_BY_DATE = f"""
SELECT
    r.race_id,
    COALESCE(r.race_name, '') AS race_name,
    r.race_name_short_10,
    r.race_name_netkeiba,
    r.race_name_bracket,
    r.course_cd,
    r.track_cd,
    r.distance,
    COALESCE(to_char(r.start_time_value, 'HH24:MI'), NULLIF(r.start_time, ''), '--:--') AS start_time,
    COALESCE(r.track_condition_cd, '0') AS track_condition_cd,
    r.weather_cd,
    r.grade_cd,
    {_SQL_STARTER_COUNT_COALESCE.strip()} AS starter_count,
    (
        SELECT CASE
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '7'
            ) THEN '7'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '6'
            ) THEN '6'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '5'
            ) THEN '5'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '4'
            ) THEN '4'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '3'
            ) THEN '3'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '2'
            ) THEN '2'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '1'
            ) THEN '1'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '0'
            ) THEN '0'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '9'
            ) THEN '9'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = 'A'
            ) THEN 'A'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = 'B'
            ) THEN 'B'
            ELSE NULL
        END
    ) AS data_division
FROM races r
WHERE r.race_date = %s
  AND COALESCE(r.status, '') <> 'CANCELLED'
  AND r.course_cd IN ('01', '02', '03', '04', '05', '06', '07', '08', '09', '10')
ORDER BY r.race_id
"""

_SQL_RACE_INFO = f"""
SELECT
    r.race_id,
    COALESCE(r.race_name, '') AS race_name,
    r.race_name_short_10,
    r.race_name_netkeiba,
    r.race_name_bracket,
    r.race_date,
    COALESCE(to_char(r.start_time_value, 'HH24:MI'), NULLIF(r.start_time, ''), '--:--') AS start_time,
    r.round_number,
    r.day_number,
    r.course_cd,
    r.track_cd,
    r.course_type_cd,
    r.distance,
    COALESCE(r.track_condition_cd, '0') AS track_condition_cd,
    r.weather_cd,
    r.grade_cd,
    r.race_type_cd,
    r.qualification_cd,
    r.weight_class_cd,
    r.eligibility_codes,
    r.eligibility_name,
    {_SQL_STARTER_COUNT_COALESCE.strip()} AS starter_count,
    (
        SELECT CASE
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '7'
            ) THEN '7'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '6'
            ) THEN '6'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '5'
            ) THEN '5'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '4'
            ) THEN '4'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '3'
            ) THEN '3'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '2'
            ) THEN '2'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '1'
            ) THEN '1'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '0'
            ) THEN '0'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = '9'
            ) THEN '9'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = 'A'
            ) THEN 'A'
            WHEN EXISTS (
                SELECT 1 FROM race_entries x
                WHERE x.race_id = r.race_id AND x.data_division = 'B'
            ) THEN 'B'
            ELSE NULL
        END
    ) AS data_division
FROM races r
WHERE r.race_id = %s
  AND COALESCE(r.status, '') <> 'CANCELLED'
LIMIT 1
"""

_SQL_RACE_MAIDEN_META_BATCH = """
SELECT
    r.race_id,
    COALESCE(r.race_name, '') AS race_name,
    r.eligibility_codes,
    r.eligibility_name
FROM races r
WHERE r.race_id = ANY(%s)
"""

_SQL_RACE_ENTRY_ODDS_ANOMALY = f"""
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
{_SQL_PREFERRED_DATA_DIVISION_CASE}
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


class RacePreRaceWinOddsRow(TypedDict):
    horse_number: int
    odds_value: float
    announcement_timestamp: datetime.datetime
    minutes_before_start: int


class RacePreRaceWinOddsHistoryPointRow(RacePreRaceWinOddsRow):
    """馬 x レース x 告知時点の pre-race 単勝オッズ (時系列)."""

    race_id: str


_SQL_RACE_PRE_RACE_WIN_ODDS_FROM_HISTORY = """
SELECT DISTINCT ON (owh.horse_number)
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    GREATEST(
        0,
        FLOOR(
            EXTRACT(
                EPOCH FROM (
                    ((r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo')
                    - owh.announcement_timestamp
                )
            ) / 60.0
        )::int
    ) AS minutes_before_start
FROM odds_win_history owh
JOIN races r ON r.race_id = owh.race_id
WHERE owh.race_id = %s
  AND r.start_time_value IS NOT NULL
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= LEAST(
      (r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo',
      NOW()
  )
ORDER BY owh.horse_number, owh.announcement_timestamp DESC
"""


_SQL_RACE_PRE_RACE_WIN_ODDS_FROM_HISTORY_NO_START = """
SELECT DISTINCT ON (owh.horse_number)
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    0 AS minutes_before_start
FROM odds_win_history owh
WHERE owh.race_id = %s
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= NOW()
ORDER BY owh.horse_number, owh.announcement_timestamp DESC
"""

_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES = """
SELECT
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    GREATEST(
        0,
        FLOOR(
            EXTRACT(
                EPOCH FROM (
                    ((r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo')
                    - owh.announcement_timestamp
                )
            ) / 60.0
        )::int
    ) AS minutes_before_start
FROM odds_win_history owh
JOIN races r ON r.race_id = owh.race_id
WHERE owh.race_id = %s
  AND r.start_time_value IS NOT NULL
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= LEAST(
      (r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo',
      NOW()
  )
ORDER BY owh.horse_number, minutes_before_start DESC, owh.announcement_timestamp DESC
"""

_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_NO_START = """
SELECT
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    0 AS minutes_before_start
FROM odds_win_history owh
WHERE owh.race_id = %s
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= NOW()
ORDER BY owh.horse_number, owh.announcement_timestamp DESC
"""

_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_BATCH = """
SELECT
    owh.race_id,
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    GREATEST(
        0,
        FLOOR(
            EXTRACT(
                EPOCH FROM (
                    ((r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo')
                    - owh.announcement_timestamp
                )
            ) / 60.0
        )::int
    ) AS minutes_before_start
FROM odds_win_history owh
JOIN races r ON r.race_id = owh.race_id
WHERE owh.race_id = ANY(%s)
  AND r.start_time_value IS NOT NULL
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= LEAST(
      (r.race_date + r.start_time_value) AT TIME ZONE 'Asia/Tokyo',
      NOW()
  )
ORDER BY owh.race_id, owh.horse_number, minutes_before_start DESC, owh.announcement_timestamp DESC
"""

_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_BATCH_NO_START = """
SELECT
    owh.race_id,
    owh.horse_number,
    owh.odds_value::float8 AS odds_value,
    owh.announcement_timestamp,
    0 AS minutes_before_start
FROM odds_win_history owh
WHERE owh.race_id = ANY(%s)
  AND owh.data_kbn IN ('1', '2')
  AND owh.odds_value > 0
  AND owh.announcement_timestamp <= NOW()
ORDER BY owh.race_id, owh.horse_number, owh.announcement_timestamp DESC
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

_SQL_RACE_ENTRIES_LEGACY_FINISH = """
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
    re.popularity,
    re.post_final_position AS finish_position
FROM race_entries re
WHERE re.race_id = %s
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
ORDER BY re.horse_number
"""

_SQL_RACE_ENTRIES_WITH_DIVISION = f"""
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
{_SQL_PREFERRED_DATA_DIVISION_CASE}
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

_SQL_RACE_ENTRIES_WITH_DIVISION_FINISH = f"""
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
        re.post_final_position,
        re.data_division
    FROM race_entries re
    WHERE re.race_id = %s
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
),
preferred_division AS (
    SELECT CASE
{_SQL_PREFERRED_DATA_DIVISION_CASE}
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
    re.popularity,
    re.post_final_position AS finish_position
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

_SQL_RACE_RESULT_TOP_PLACES = f"""
WITH entry_base AS (
    SELECT
        re.horse_number,
        COALESCE(re.horse_name, '') AS horse_name,
        re.post_final_position,
        re.data_division
    FROM race_entries re
    WHERE re.race_id = %s
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
),
preferred_division AS (
    SELECT CASE
{_SQL_PREFERRED_DATA_DIVISION_CASE}
    END AS data_division
)
SELECT
    re.post_final_position AS finish_position,
    re.horse_number,
    re.horse_name
FROM entry_base re
CROSS JOIN preferred_division pd
WHERE re.post_final_position IS NOT NULL
  AND re.post_final_position BETWEEN 1 AND 3
  AND (
    (pd.data_division IS NOT NULL AND re.data_division = pd.data_division)
    OR (pd.data_division IS NULL AND COALESCE(re.data_division, '') <> '1')
  )
ORDER BY re.post_final_position
"""

_SQL_RACE_RESULT_TOP_PLACES_LEGACY = """
SELECT
    re.post_final_position AS finish_position,
    re.horse_number,
    COALESCE(re.horse_name, '') AS horse_name
FROM race_entries re
WHERE re.race_id = %s
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.post_final_position IS NOT NULL
  AND re.post_final_position BETWEEN 1 AND 3
ORDER BY re.post_final_position
"""

_SQL_RACE_IDS_WITH_FINISH_POSITIONS = """
SELECT DISTINCT race_id
FROM race_entries
WHERE race_id = ANY(%s)
  AND is_cancelled = false
  AND exception_cd = '0'
  AND post_final_position IS NOT NULL
  AND post_final_position > 0
"""


def fetch_race_ids_with_finish_positions(race_ids: Sequence[str]) -> frozenset[str]:
    """着順が 1 件以上存在する race_id の集合を返す."""
    if not race_ids:
        return frozenset()
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_column(conn, table_name="race_entries", column_name="post_final_position"):
                return frozenset()
            cur.execute(_SQL_RACE_IDS_WITH_FINISH_POSITIONS, (list(race_ids),))
            return frozenset(str(row["race_id"]) for row in cur.fetchall())
    except Exception as e:
        logger.error("着順有無の一括取得に失敗", error=str(e), race_count=len(race_ids))
        raise QueryError(f"着順有無の一括取得に失敗: {e}") from e


_dict_cursor = dict_cursor


def fetch_race_dates() -> list[RaceDateRow]:
    """開催日一覧を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_DATES)
            return [cast(RaceDateRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("開催日一覧の取得に失敗", error=str(e))
        raise QueryError(f"開催日一覧の取得に失敗: {e}") from e


def fetch_default_race_date(reference_date: datetime.date) -> datetime.date:
    """基準日以降で最も近い開催日を返す。なければ基準日より前で最も近い日、それもなければ基準日."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_DEFAULT_RACE_DATE_ON_OR_AFTER, (reference_date,))
            row = cur.fetchone()
            if row is not None and row.get("race_date") is not None:
                return cast(datetime.date, row["race_date"])
            cur.execute(_SQL_DEFAULT_RACE_DATE_BEFORE, (reference_date,))
            row = cur.fetchone()
            if row is not None and row.get("race_date") is not None:
                return cast(datetime.date, row["race_date"])
            return reference_date
    except Exception as e:
        logger.error(
            "既定開催日の取得に失敗",
            error=str(e),
            reference_date=str(reference_date),
        )
        raise QueryError(f"既定開催日の取得に失敗: {e}") from e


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


def fetch_race_maiden_meta_batch(race_ids: Sequence[str]) -> list[RaceMaidenMetaRow]:
    """新馬戦判定用メタを race_id 一覧で一括取得する."""
    if not race_ids:
        return []
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_MAIDEN_META_BATCH, (list(race_ids),))
            return [cast(RaceMaidenMetaRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("新馬判定メタの一括取得に失敗", error=str(e), n_race_ids=len(race_ids))
        raise QueryError(f"新馬判定メタの一括取得に失敗: {e}") from e


def fetch_race_entries(race_id: str) -> list[RaceEntryRow]:
    """指定レースの出馬表を取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            has_division = _has_column(conn, table_name="race_entries", column_name="data_division")
            has_finish = _has_column(conn, table_name="race_entries", column_name="post_final_position")
            if has_division:
                sql = _SQL_RACE_ENTRIES_WITH_DIVISION_FINISH if has_finish else _SQL_RACE_ENTRIES_WITH_DIVISION
            else:
                sql = _SQL_RACE_ENTRIES_LEGACY_FINISH if has_finish else _SQL_RACE_ENTRIES_LEGACY
            cur.execute(sql, (race_id,))
            return [cast(RaceEntryRow, dict(row)) for row in cur.fetchall()]
    except Exception as e:
        logger.error("出馬表の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"出馬表の取得に失敗: {e}") from e


def fetch_race_result_top_places(race_id: str) -> list[ResultPlaceRow]:
    """確定着順 1〜3 位を返す(post_final_position 未取得時は空リスト)."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_column(conn, table_name="race_entries", column_name="post_final_position"):
                return []
            if _has_column(conn, table_name="race_entries", column_name="data_division"):
                cur.execute(_SQL_RACE_RESULT_TOP_PLACES, (race_id,))
            else:
                cur.execute(_SQL_RACE_RESULT_TOP_PLACES_LEGACY, (race_id,))
            out: list[ResultPlaceRow] = []
            for row in cur.fetchall():
                d = dict(row)
                out.append(
                    cast(
                        ResultPlaceRow,
                        {
                            "finish_position": int(d["finish_position"]),
                            "horse_number": int(d["horse_number"]),
                            "horse_name": str(d.get("horse_name") or "").strip(),
                        },
                    )
                )
            return out
    except Exception as e:
        logger.error("確定着順の取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"確定着順の取得に失敗: {e}") from e


def fetch_race_pre_race_win_odds_from_history(race_id: str) -> list[RacePreRaceWinOddsRow]:
    """odds_win_history から data_kbn 1/2 の最新 pre-race 単勝オッズを馬番別に取得する."""
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_table(conn, table_name="odds_win_history"):
                return []
            if not _has_column(conn, table_name="races", column_name="start_time_value"):
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_FROM_HISTORY_NO_START, (race_id,))
            else:
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_FROM_HISTORY, (race_id,))
            rows = cur.fetchall()
            return [cast(RacePreRaceWinOddsRow, dict(row)) for row in rows]
    except Exception as e:
        logger.warning(
            "odds_win_history の pre-race 単勝オッズ取得に失敗 (無視して継続)",
            error=str(e),
            race_id=race_id,
        )
        return []


def fetch_race_pre_race_win_odds_history_series(race_id: str) -> list[RacePreRaceWinOddsRow]:
    """odds_win_history から pre-race 単勝オッズの時系列 (馬 x 複数告知) を取得する.

    OTP 段階 4 (軌道特徴) のオフライン研究用。``data_kbn IN ('1','2')`` のみ。
    """
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_table(conn, table_name="odds_win_history"):
                return []
            if not _has_column(conn, table_name="races", column_name="start_time_value"):
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_NO_START, (race_id,))
            else:
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES, (race_id,))
            rows = cur.fetchall()
            return [cast(RacePreRaceWinOddsRow, dict(row)) for row in rows]
    except Exception as e:
        logger.warning(
            "odds_win_history 時系列取得に失敗 (無視して継続)",
            error=str(e),
            race_id=race_id,
        )
        return []


def fetch_race_pre_race_win_odds_history_series_batch(
    race_ids: Sequence[str],
) -> list[RacePreRaceWinOddsHistoryPointRow]:
    """複数レースの pre-race 単勝オッズ時系列を一括取得する (OTP-E バッチ研究用)."""
    ids = [str(r).strip() for r in race_ids if str(r).strip()]
    if not ids:
        return []
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            if not _has_table(conn, table_name="odds_win_history"):
                return []
            if not _has_column(conn, table_name="races", column_name="start_time_value"):
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_BATCH_NO_START, (ids,))
            else:
                cur.execute(_SQL_RACE_PRE_RACE_WIN_ODDS_HISTORY_SERIES_BATCH, (ids,))
            rows = cur.fetchall()
            return [cast(RacePreRaceWinOddsHistoryPointRow, dict(row)) for row in rows]
    except Exception as e:
        logger.warning(
            "odds_win_history 時系列一括取得に失敗 (無視して継続)",
            error=str(e),
            n_race_ids=len(ids),
        )
        return []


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
    r.starter_count,
    r.grade_cd,
    r.weather_cd,
    c.straight_distance,
    c.elevation_diff,
    c.rotation_direction,
    c.full_gate
FROM race_entries re
JOIN races r ON re.race_id = r.race_id
LEFT JOIN courses c
    ON c.course_cd = re.course_cd
    AND c.track_cd = re.track_cd
    AND c.distance = re.distance
WHERE re.race_id = %s
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.data_division = (
      SELECT CASE
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '7') THEN '7'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '4') THEN '4'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '5') THEN '5'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '3') THEN '3'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '2') THEN '2'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '0') THEN '0'
          WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '6') THEN '6'
          ELSE '7'
      END
  )
ORDER BY re.horse_number
"""

_SQL_RACE_FEATURE_GAP_DIAGNOSIS = """
WITH div_pick AS (
    SELECT CASE
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '7') THEN '7'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '4') THEN '4'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '5') THEN '5'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '3') THEN '3'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '2') THEN '2'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '0') THEN '0'
        WHEN EXISTS (SELECT 1 FROM race_entries x WHERE x.race_id = %s AND x.data_division = '6') THEN '6'
        ELSE '7'
    END AS div
)
SELECT
    (SELECT COUNT(*)::int FROM races r WHERE r.race_id = %s) AS n_races,
    COUNT(*)::int AS n_entries,
    COUNT(*) FILTER (
        WHERE re.is_cancelled = false
          AND re.exception_cd = '0'
          AND re.data_division = (SELECT div FROM div_pick)
    )::int AS n_eligible,
    COUNT(*) FILTER (
        WHERE re.is_cancelled = false AND re.exception_cd = '0'
    )::int AS n_active_any_div,
    COUNT(*) FILTER (WHERE re.is_cancelled = true)::int AS n_cancelled,
    COUNT(*) FILTER (WHERE re.exception_cd <> '0')::int AS n_exception_nonzero,
    (SELECT div FROM div_pick) AS picked_division,
    string_agg(DISTINCT re.data_division::text, ', ' ORDER BY re.data_division::text) AS divisions_present
FROM race_entries re
WHERE re.race_id = %s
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
WITH ranked AS (
    SELECT
        vhp.horse_cd,
        vhp.post_final_position AS prev_position,
        vhp.post_last_3f_time AS prev_last_3f,
        vhp.post_speed_figure_nishida AS prev_speed_nishida,
        vhp.grade_cd AS prev_grade_cd,
        ROW_NUMBER() OVER (
            PARTITION BY vhp.horse_cd
            ORDER BY vhp.race_date DESC, vhp.race_id DESC
        ) AS prev_rank
    FROM v_horse_previous_races vhp
    WHERE vhp.horse_cd = ANY(%s)
      AND vhp.race_date < %s::date
      AND vhp.race_date >= %s::date
)
SELECT
    horse_cd,
    %s::date AS target_race_date,
    prev_position,
    prev_last_3f,
    prev_speed_nishida,
    prev_grade_cd,
    prev_rank
FROM ranked
WHERE prev_rank <= 5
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
    """リアルタイム推論用に 1 レース分の出馬データを取得する.

    data_division は当該レースに存在する区分のうち、7→4→5→3→2→0→6 の先勝ちで 1 つに決める。
    JV 区分の意味は docs/spec/api-and-data-contract.md §7.2.1 および jv_data_division_label を参照。
    いずれの WHEN も該当しない場合は従来どおり 7 を参照し、行が無ければ空リストとなる。
    """
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(
                _SQL_RACE_FEATURE_DATA,
                (race_id, race_id, race_id, race_id, race_id, race_id, race_id, race_id),
            )
            return [dict(row) for row in cur.fetchall()]
    except Exception as e:
        logger.error("推論用出馬データ取得に失敗", error=str(e), race_id=race_id)
        raise QueryError(f"推論用出馬データ取得に失敗: {e}") from e


@dataclass(frozen=True, slots=True)
class RaceFeatureQueryGapDiagnosis:
    """fetch_race_feature_data が空だったときの DB 状況説明."""

    detail_code: str
    detail_message: str


def race_feature_gap_diagnosis_from_aggregate(
    *,
    n_races: int,
    n_entries: int,
    n_eligible: int,
    n_active_any_div: int,
    n_cancelled: int,
    picked_division: str,
    divisions_present: str | None,
) -> RaceFeatureQueryGapDiagnosis:
    """集計 1 行から、推論用出馬クエリが 0 件になる理由を分類する."""
    if n_eligible > 0:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="diagnosis_internal_inconsistent",
            detail_message="診断集計では対象出走があるが推論クエリが空である。実装または一時的な不整合を疑うこと。",
        )
    if n_races <= 0:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="races_row_missing",
            detail_message=(
                "races テーブルに当該 race_id が無い。"
                "データ取り込み漏れか、API が参照している race_id と DB の主キーが一致していない可能性がある。"
            ),
        )
    if n_entries <= 0:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="race_entries_empty",
            detail_message=(
                "race_entries に当該レースの行が無い。JV 取り込み前・別環境の DB・race_id の誤りを確認すること。"
            ),
        )
    present = (divisions_present or "").strip()
    divs = present if present else "(区分の列挙なし)"
    if n_active_any_div > 0:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="data_division_mismatch",
            detail_message=(
                f"推論は data_division='{picked_division}' かつ取消・例外コードを満たす出走のみを参照する。"
                f"取消・例外を除いた出走は存在するが、この区分に該当する行が無い。"
                f" DB 上に存在する data_division 一覧: {divs}。"
                f" 確定前後で区分が変わるデータでは、意図した区分が揃っているか確認すること。"
            ),
        )
    if n_cancelled >= n_entries:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="all_entries_cancelled",
            detail_message="当該レースの race_entries はすべて取消扱い (is_cancelled=true) のため推論対象外である。",
        )
    return RaceFeatureQueryGapDiagnosis(
        detail_code="entries_excluded_by_exception_or_filter",
        detail_message=(
            "取消以外の理由で推論条件 (is_cancelled=false かつ exception_cd='0') を満たす出走が 1 頭も無い。"
            " exception_cd の値や JV データの例外フラグを確認すること。"
        ),
    )


def diagnose_race_feature_query_gap(race_id: str) -> RaceFeatureQueryGapDiagnosis:
    """推論用出馬 SQL が 0 件だったとき、DB 上の理由を短時間の集計で特定する."""
    params = (race_id, race_id, race_id, race_id, race_id, race_id, race_id, race_id, race_id)
    try:
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(_SQL_RACE_FEATURE_GAP_DIAGNOSIS, params)
            row = cur.fetchone()
    except Exception as e:
        logger.warning("推論用空振り診断に失敗", race_id=race_id, error=str(e))
        return RaceFeatureQueryGapDiagnosis(
            detail_code="diagnosis_query_failed",
            detail_message=f"空振り理由の DB 診断に失敗した: {e}",
        )
    if row is None:
        return RaceFeatureQueryGapDiagnosis(
            detail_code="diagnosis_no_row",
            detail_message="診断クエリが行を返さなかった。",
        )
    raw = dict(row)
    n_races = int(raw.get("n_races") or 0)
    n_entries = int(raw.get("n_entries") or 0)
    n_eligible = int(raw.get("n_eligible") or 0)
    n_active_any_div = int(raw.get("n_active_any_div") or 0)
    n_cancelled = int(raw.get("n_cancelled") or 0)
    picked = str(raw.get("picked_division") or "7")
    present = raw.get("divisions_present")
    divisions_present = str(present) if present is not None else None
    return race_feature_gap_diagnosis_from_aggregate(
        n_races=n_races,
        n_entries=n_entries,
        n_eligible=n_eligible,
        n_active_any_div=n_active_any_div,
        n_cancelled=n_cancelled,
        picked_division=picked,
        divisions_present=divisions_present,
    )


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
    """リアルタイム推論用に対象馬の前走データを取得する.

    ``build_backtest_dataframe`` と同様、対象 ``race_date`` **より前** の走りを
    ``prev_rank`` 1=直近 で最大 5 走分返す。``target_race_date`` は結合キー用に
    引数 ``race_date`` を全行に付与する。
    """
    try:
        lookback_start = race_date - datetime.timedelta(days=_PREVIOUS_RACES_SINGLE_LOOKBACK_DAYS)
        with get_connection() as conn, _dict_cursor(conn) as cur:
            cur.execute(
                _SQL_PREVIOUS_RACES_SINGLE,
                (horse_cds, race_date, lookback_start, race_date),
            )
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


def _has_table(conn: psycopg2.extensions.connection, *, table_name: str) -> bool:
    sql = """
    SELECT 1
    FROM information_schema.tables
    WHERE table_schema = 'public'
      AND table_name = %s
    LIMIT 1
    """
    with _dict_cursor(conn) as cur:
        cur.execute(sql, (table_name,))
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
