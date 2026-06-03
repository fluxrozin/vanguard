"""DB からバックテスト用 DataFrame をロードするモジュール.

JV 成績区分 `data_division='7'` (成績・月曜/確定寄り) を対象に、出走馬・払戻・前走・MV を結合し、
リーク防止フィルタを適用した DataFrame を構築する。

Tier 2 拡張: 複数走トレンド(2-1)、クラス変動(2-2)、コース物理特性(2-4)。
"""

import re
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg2
import structlog
from psycopg2.extensions import connection

from vanguard.db.connection import get_connection
from vanguard.exceptions import DbConnectionError

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# SQL クエリ定義
# ---------------------------------------------------------------------------

_SQL_RACE_ENTRIES = """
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
    re.running_style_type,
    re.odds,
    re.popularity,
    re.post_final_position,
    re.post_time_sec,
    re.post_last_3f_time,
    re.post_speed_figure,
    re.post_speed_figure_nishida,
    re.post_position_3c,
    re.post_position_4c,
    r.starter_count,
    r.grade_cd,
    r.weather_cd,
    r.race_name
FROM race_entries re
JOIN races r ON re.race_id = r.race_id
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.odds > 0
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
ORDER BY re.race_date, re.race_id, re.horse_number
"""

_SQL_PAYOUTS_WIN = """
SELECT
    race_id,
    horse_numbers,
    payout_amount
FROM payouts
WHERE payout_type = 'win'
"""

_SQL_PAYOUTS_PLACE = """
SELECT
    race_id,
    horse_numbers,
    payout_amount
FROM payouts
WHERE payout_type = 'place'
"""

_SQL_PAYOUTS_WIDE = """
SELECT
    race_id,
    horse_numbers,
    payout_amount
FROM payouts
WHERE payout_type = 'wide'
"""

_SQL_QUINELLA_BRACKET_ODDS = """
SELECT
    race_id,
    LEAST(horse_number_1, horse_number_2) AS bracket_low,
    GREATEST(horse_number_1, horse_number_2) AS bracket_high,
    odds_value::float8 AS odds_value
FROM odds
WHERE odds_type = 'quinella_bracket'
  AND horse_number_1 IS NOT NULL
  AND horse_number_2 IS NOT NULL
  AND odds_value IS NOT NULL
  AND odds_value > 0
  AND (%s IS NULL OR race_date >= %s::date)
  AND (%s IS NULL OR race_date <= %s::date)
ORDER BY race_id, bracket_low, bracket_high
"""

_SQL_PAYOUTS_BY_TYPES = """
SELECT
    race_id,
    horse_numbers,
    payout_amount
FROM payouts
WHERE payout_type = ANY(%s)
"""

_SQL_ENTRY_STATS = """
WITH base AS (
    SELECT
        res.race_id,
        res.horse_cd,
        -- JSONB 配列 = [1着,2着,3着,4着,5着,着外] の6要素。出走数 = 全要素合計
        -- 馬の通算成績(出走時点スナップショット = リーク防止済み)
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
        -- 馬の脚質分布
        COALESCE(res.horse_race_count, 0) AS horse_race_count,
        COALESCE(res.horse_running_style_front, 0) AS horse_running_style_front,
        COALESCE(res.horse_running_style_stalker, 0) AS horse_running_style_stalker,
        COALESCE(res.horse_running_style_closer, 0) AS horse_running_style_closer,
        COALESCE(res.horse_running_style_finisher, 0) AS horse_running_style_finisher,
        -- 騎手キャリア通算成績(芝+ダート): 出走数 = 6要素合計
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
            + COALESCE((res.jockey_career_finish_dirt->>5)::int, 0)
            AS jockey_career_starts,
        COALESCE((res.jockey_career_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_career_finish_dirt->>0)::int, 0)
            AS jockey_career_wins,
        -- 騎手本年成績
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
            + COALESCE((res.jockey_year_finish_dirt->>5)::int, 0)
            AS jockey_year_starts,
        COALESCE((res.jockey_year_finish_turf->>0)::int, 0)
            + COALESCE((res.jockey_year_finish_dirt->>0)::int, 0)
            AS jockey_year_wins,
        -- 調教師キャリア通算成績(芝+ダート)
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
            + COALESCE((res.trainer_career_finish_dirt->>5)::int, 0)
            AS trainer_career_starts,
        COALESCE((res.trainer_career_finish_turf->>0)::int, 0)
            + COALESCE((res.trainer_career_finish_dirt->>0)::int, 0)
            AS trainer_career_wins,
        -- コース別成績(レースのコース x 馬場に動的マッピング)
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
        -- 騎手コース別成績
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
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
)
SELECT
    race_id,
    horse_cd,
    horse_total_starts,
    horse_total_wins,
    CASE WHEN horse_total_starts > 0
         THEN horse_total_wins::float / horse_total_starts
         ELSE 0 END AS horse_win_rate,
    CASE WHEN horse_total_starts > 0
         THEN horse_total_show::float / horse_total_starts
         ELSE 0 END AS horse_show_rate,
    horse_race_count,
    horse_running_style_front,
    horse_running_style_stalker,
    horse_running_style_closer,
    horse_running_style_finisher,
    CASE WHEN horse_race_count > 0
         THEN horse_running_style_front::float / horse_race_count
         ELSE 0 END AS horse_front_runner_prob,
    -- 騎手通算
    jockey_career_starts,
    jockey_career_wins,
    CASE WHEN jockey_career_starts > 0
         THEN jockey_career_wins::float / jockey_career_starts
         ELSE 0 END AS jockey_career_win_rate,
    jockey_year_starts,
    jockey_year_wins,
    CASE WHEN jockey_year_starts > 0
         THEN jockey_year_wins::float / jockey_year_starts
         ELSE 0 END AS jockey_year_win_rate,
    -- 調教師通算
    trainer_career_starts,
    trainer_career_wins,
    CASE WHEN trainer_career_starts > 0
         THEN trainer_career_wins::float / trainer_career_starts
         ELSE 0 END AS trainer_career_win_rate,
    -- コース別成績(馬): 出走数 = 6要素合計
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
    -- コース別成績(騎手): 出走数 = 6要素合計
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

# 前走は v_horse_previous_races を参照する。JSONB / 談話列の意味・スキーマは次を正本とする:
# - ビュー列一覧: docs_jvstable/database/views.md (セクション v_horse_previous_races)
# - odds_anomaly JSON 構造: docs_jvstable/operations/realtime.md セクション6
#   (snapshots, snapshot_minutes_before, 8 特徴量キー等)
# - odds_anomaly 列・命名: docs_jvstable/database/tables-races.md, docs_jvstable/database/naming.md
#   (抽出例: _SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE)
# - 談話評価 (文字列): race_entries_extra 由来。上記 tables-races / naming
# - LLM 構造化 JSONB: docs_jvstable/database/tables-auxiliary.md セクション10
#   (analysis_result, target_column 別スキーマ)
# pandas.read_sql 経由では JSONB は object 列 (dict または None)。特徴量化は build_features で段階的に行う。
_SQL_PREVIOUS_RACES = """
SELECT
    vhp.horse_cd,
    target.race_date AS target_race_date,
    vhp.race_id AS prev_race_id,
    vhp.post_final_position AS prev_position,
    vhp.post_time_sec AS prev_time_sec,
    vhp.post_last_3f_time AS prev_last_3f,
    vhp.post_speed_figure AS prev_speed_figure,
    vhp.post_speed_figure_nishida AS prev_speed_nishida,
    vhp.distance AS prev_distance,
    vhp.track_cd AS prev_track_cd,
    vhp.track_condition_cd AS prev_condition,
    vhp.course_cd AS prev_course_cd,
    vhp.odds AS prev_odds,
    vhp.popularity AS prev_popularity,
    vhp.grade_cd AS prev_grade_cd,
    vhp.weather_cd AS prev_weather_cd,
    vhp.jockey_cd AS prev_jockey_cd,
    vhp.trainer_cd AS prev_trainer_cd,
    vhp.blinker AS prev_blinker,
    vhp.impost_weight AS prev_impost_weight,
    vhp.body_weight AS prev_body_weight,
    vhp.weight_diff_signed_kg AS prev_weight_diff_signed_kg,
    vhp.interval_days AS prev_interval_days,
    vhp.running_style_type AS prev_running_style_type,
    vhp.post_margin_length AS prev_margin_length,
    vhp.post_position_3c AS prev_position_3c,
    vhp.post_position_4c AS prev_position_4c,
    vhp.post_time_diff_sec AS prev_post_time_diff_sec,
    vhp.post_time_behind_winner_sec AS prev_time_behind_winner_sec,
    vhp.margin_over_runner_up_sec AS prev_margin_over_runner_up_sec,
    vhp.post_pace_position_4c_ratio AS prev_pace_position_4c_ratio,
    vhp.exception_cd AS prev_exception_cd,
    vhp.odds_anomaly AS prev_odds_anomaly,
    vhp.kb_discourse_evaluation AS prev_kb_discourse_evaluation,
    vhp.nk_stable_evaluation AS prev_nk_stable_evaluation,
    vhp.nk_training_evaluation AS prev_nk_training_evaluation,
    vhp.kb_stable_comment_features AS prev_kb_stable_comment_features,
    vhp.nk_stable_comment_features AS prev_nk_stable_comment_features,
    vhp.kb_training_analysis_features AS prev_kb_training_analysis_features,
    ROW_NUMBER() OVER (
        PARTITION BY vhp.horse_cd, target.race_date
        ORDER BY vhp.race_date DESC, vhp.race_id DESC
    ) AS prev_rank
FROM v_horse_previous_races vhp
JOIN (
    SELECT DISTINCT horse_cd, race_date
    FROM race_entries
    WHERE data_division = '7'
      AND is_cancelled = false
      AND exception_cd = '0'
      AND (%s IS NULL OR race_date >= %s)
      AND (%s IS NULL OR race_date <= %s)
) target
    ON vhp.horse_cd = target.horse_cd
   AND vhp.race_date < target.race_date
"""

# ---------------------------------------------------------------------------
# DM/TM マイニング予測
# ---------------------------------------------------------------------------

_SQL_DM_MINING = """
SELECT
    dm.race_id,
    dm.horse_number,
    dm.dm_time AS dm_time_raw,
    dm.dm_error_plus AS dm_error_plus_raw,
    dm.dm_error_minus AS dm_error_minus_raw
FROM dm_mining_predictions dm
JOIN race_entries re ON dm.race_id = re.race_id AND dm.horse_number = re.horse_number
WHERE dm.prediction_phase = '7'
  AND re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
"""

_SQL_TM_MINING = """
SELECT
    tm.race_id,
    tm.horse_number,
    tm.tm_score AS tm_score_raw
FROM tm_mining_predictions tm
JOIN race_entries re ON tm.race_id = re.race_id AND tm.horse_number = re.horse_number
WHERE tm.prediction_phase = '7'
  AND re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
"""

# ---------------------------------------------------------------------------
# Tier 2-4: コース物理特性
# ---------------------------------------------------------------------------

_SQL_COURSES = """
SELECT
    course_cd,
    track_cd,
    distance,
    straight_distance,
    elevation_diff,
    rotation_direction,
    full_gate
FROM courses
"""

_SQL_DISCOURSE_EVAL = """
SELECT
    rex.race_id,
    rex.horse_number,
    rex.kb_discourse_evaluation AS discourse_evaluation,
    rex.nk_stable_evaluation,
    rex.nk_training_evaluation
FROM race_entries_extra rex
JOIN race_entries re ON rex.race_id = re.race_id AND rex.horse_number = re.horse_number
WHERE (
    rex.kb_discourse_evaluation IS NOT NULL
    OR rex.nk_stable_evaluation IS NOT NULL
    OR rex.nk_training_evaluation IS NOT NULL
)
  AND re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
"""

# ---------------------------------------------------------------------------
# Phase 3: 構造化コメント特徴量(race_comments_features)
# ---------------------------------------------------------------------------

_SQL_STRUCTURED_COMMENT_FEATURES = """
WITH latest AS (
    SELECT
        rcf.race_id,
        rcf.horse_number,
        rcf.target_column,
        rcf.analysis_result,
        ROW_NUMBER() OVER (
            PARTITION BY rcf.race_id, rcf.horse_number, rcf.target_column
            ORDER BY rcf.updated_at DESC, rcf.id DESC
        ) AS rn
    FROM race_comments_features rcf
    JOIN race_entries re ON rcf.race_id = re.race_id AND rcf.horse_number = re.horse_number
    WHERE rcf.target_column IN ('kb_stable_comment', 'nk_stable_comment', 'kb_training_analysis')
      AND re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
),
pivoted AS (
    SELECT
        race_id,
        horse_number,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN (analysis_result->>'confidence')::int END)
            AS kb_sc_confidence,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN ((analysis_result->>'prev_excuse')::boolean)::int END)
            AS kb_sc_prev_excuse,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN analysis_result->>'prev_excuse_type' END)
            AS kb_sc_prev_excuse_type,
        MAX(
            CASE
                WHEN target_column = 'kb_stable_comment'
                    THEN ((analysis_result->>'improvement_expected')::boolean)::int
            END
        )
            AS kb_sc_improvement,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN analysis_result->>'fit_mention' END)
            AS kb_sc_fit_mention,
        MAX(
            CASE
                WHEN target_column = 'kb_stable_comment'
                    THEN ((analysis_result->>'equipment_change')::boolean)::int
            END
        )
            AS kb_sc_equipment_change,
        MAX(
            CASE
                WHEN target_column = 'kb_stable_comment'
                    THEN ((analysis_result->>'temperament_concern')::boolean)::int
            END
        )
            AS kb_sc_temperament_concern,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN analysis_result->>'rest_context' END)
            AS kb_sc_rest_context,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN ((analysis_result->>'gate_concern')::boolean)::int END)
            AS kb_sc_gate_concern,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN ((analysis_result->>'health_concern')::boolean)::int END)
            AS kb_sc_health_concern,
        MAX(CASE WHEN target_column = 'kb_stable_comment' THEN analysis_result->>'body_mention' END)
            AS kb_sc_body_mention,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN (analysis_result->>'confidence')::int END)
            AS nk_sc_confidence,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN ((analysis_result->>'prev_excuse')::boolean)::int END)
            AS nk_sc_prev_excuse,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN analysis_result->>'prev_excuse_type' END)
            AS nk_sc_prev_excuse_type,
        MAX(
            CASE
                WHEN target_column = 'nk_stable_comment'
                    THEN ((analysis_result->>'improvement_expected')::boolean)::int
            END
        )
            AS nk_sc_improvement,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN analysis_result->>'fit_mention' END)
            AS nk_sc_fit_mention,
        MAX(
            CASE
                WHEN target_column = 'nk_stable_comment'
                    THEN ((analysis_result->>'equipment_change')::boolean)::int
            END
        )
            AS nk_sc_equipment_change,
        MAX(
            CASE
                WHEN target_column = 'nk_stable_comment'
                    THEN ((analysis_result->>'temperament_concern')::boolean)::int
            END
        )
            AS nk_sc_temperament_concern,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN analysis_result->>'rest_context' END)
            AS nk_sc_rest_context,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN ((analysis_result->>'gate_concern')::boolean)::int END)
            AS nk_sc_gate_concern,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN ((analysis_result->>'health_concern')::boolean)::int END)
            AS nk_sc_health_concern,
        MAX(CASE WHEN target_column = 'nk_stable_comment' THEN analysis_result->>'body_mention' END)
            AS nk_sc_body_mention,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN (analysis_result->>'overall_score')::int END)
            AS ta_overall_score,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'fitness_trend' END)
            AS ta_fitness_trend,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'intensity' END)
            AS ta_intensity,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN (analysis_result->>'movement_score')::int END)
            AS ta_movement_score,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'workmate_result' END)
            AS ta_workmate_result,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'workmate_level' END)
            AS ta_workmate_level,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'response' END)
            AS ta_response,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'body_condition' END)
            AS ta_body_condition,
        MAX(CASE WHEN target_column = 'kb_training_analysis' THEN analysis_result->>'temperament' END)
            AS ta_temperament
    FROM latest
    WHERE rn = 1
    GROUP BY race_id, horse_number
)
SELECT
    race_id,
    horse_number,
    kb_sc_confidence,
    kb_sc_prev_excuse,
    kb_sc_prev_excuse_type,
    kb_sc_improvement,
    kb_sc_fit_mention,
    kb_sc_equipment_change,
    kb_sc_temperament_concern,
    kb_sc_rest_context,
    kb_sc_gate_concern,
    kb_sc_health_concern,
    kb_sc_body_mention,
    nk_sc_confidence,
    nk_sc_prev_excuse,
    nk_sc_prev_excuse_type,
    nk_sc_improvement,
    nk_sc_fit_mention,
    nk_sc_equipment_change,
    nk_sc_temperament_concern,
    nk_sc_rest_context,
    nk_sc_gate_concern,
    nk_sc_health_concern,
    nk_sc_body_mention,
    COALESCE(kb_sc_confidence, nk_sc_confidence) AS sc_confidence,
    COALESCE(kb_sc_prev_excuse, nk_sc_prev_excuse) AS sc_prev_excuse,
    COALESCE(kb_sc_prev_excuse_type, nk_sc_prev_excuse_type) AS sc_prev_excuse_type,
    COALESCE(kb_sc_improvement, nk_sc_improvement) AS sc_improvement,
    COALESCE(kb_sc_fit_mention, nk_sc_fit_mention) AS sc_fit_mention,
    COALESCE(kb_sc_equipment_change, nk_sc_equipment_change) AS sc_equipment_change,
    COALESCE(kb_sc_temperament_concern, nk_sc_temperament_concern) AS sc_temperament_concern,
    COALESCE(kb_sc_rest_context, nk_sc_rest_context) AS sc_rest_context,
    COALESCE(kb_sc_gate_concern, nk_sc_gate_concern) AS sc_gate_concern,
    COALESCE(kb_sc_health_concern, nk_sc_health_concern) AS sc_health_concern,
    COALESCE(kb_sc_body_mention, nk_sc_body_mention) AS sc_body_mention,
    ta_overall_score,
    ta_fitness_trend,
    ta_intensity,
    ta_movement_score,
    ta_workmate_result,
    ta_workmate_level,
    ta_response,
    ta_body_condition,
    ta_temperament
FROM pivoted
"""

# ---------------------------------------------------------------------------
# Phase 2.9: 条件マッチ特徴量(330 カラム活用)
# ---------------------------------------------------------------------------

_SQL_EXPANDED_STATS = """
WITH helpers AS (
    SELECT
        res.race_id,
        res.horse_cd,
        -- ============================================================
        -- 馬の馬場状態マッチ成績
        -- ============================================================
        CASE
            WHEN re.track_cd::int < 50 AND re.track_condition_cd = '1' THEN res.horse_finish_turf_good
            WHEN re.track_cd::int < 50 AND re.track_condition_cd = '2' THEN res.horse_finish_turf_yielding
            WHEN re.track_cd::int < 50 AND re.track_condition_cd = '3' THEN res.horse_finish_turf_heavy
            WHEN re.track_cd::int < 50 AND re.track_condition_cd = '4' THEN res.horse_finish_turf_soft
            WHEN re.track_cd::int >= 50 AND re.track_condition_cd = '1' THEN res.horse_finish_dirt_good
            WHEN re.track_cd::int >= 50 AND re.track_condition_cd = '2' THEN res.horse_finish_dirt_yielding
            WHEN re.track_cd::int >= 50 AND re.track_condition_cd = '3' THEN res.horse_finish_dirt_heavy
            WHEN re.track_cd::int >= 50 AND re.track_condition_cd = '4' THEN res.horse_finish_dirt_soft
        END AS _h_cond,
        -- ============================================================
        -- 馬の距離マッチ成績
        -- ============================================================
        CASE
            WHEN re.track_cd::int < 50 AND re.distance <= 1200 THEN res.horse_finish_turf_d1200
            WHEN re.track_cd::int < 50 AND re.distance <= 1400 THEN res.horse_finish_turf_d1400
            WHEN re.track_cd::int < 50 AND re.distance <= 1600 THEN res.horse_finish_turf_d1600
            WHEN re.track_cd::int < 50 AND re.distance <= 1800 THEN res.horse_finish_turf_d1800
            WHEN re.track_cd::int < 50 AND re.distance <= 2000 THEN res.horse_finish_turf_d2000
            WHEN re.track_cd::int < 50 AND re.distance <= 2200 THEN res.horse_finish_turf_d2200
            WHEN re.track_cd::int < 50 AND re.distance <= 2400 THEN res.horse_finish_turf_d2400
            WHEN re.track_cd::int < 50 AND re.distance <= 2800 THEN res.horse_finish_turf_d2800
            WHEN re.track_cd::int < 50 THEN res.horse_finish_turf_d2801
            WHEN re.track_cd::int >= 50 AND re.distance <= 1200 THEN res.horse_finish_dirt_d1200
            WHEN re.track_cd::int >= 50 AND re.distance <= 1400 THEN res.horse_finish_dirt_d1400
            WHEN re.track_cd::int >= 50 AND re.distance <= 1600 THEN res.horse_finish_dirt_d1600
            WHEN re.track_cd::int >= 50 AND re.distance <= 1800 THEN res.horse_finish_dirt_d1800
            WHEN re.track_cd::int >= 50 AND re.distance <= 2000 THEN res.horse_finish_dirt_d2000
            WHEN re.track_cd::int >= 50 AND re.distance <= 2200 THEN res.horse_finish_dirt_d2200
            WHEN re.track_cd::int >= 50 AND re.distance <= 2400 THEN res.horse_finish_dirt_d2400
            WHEN re.track_cd::int >= 50 AND re.distance <= 2800 THEN res.horse_finish_dirt_d2800
            WHEN re.track_cd::int >= 50 THEN res.horse_finish_dirt_d2801
        END AS _h_dist,
        -- ============================================================
        -- 馬の回り(右/左)マッチ成績
        -- ============================================================
        CASE
            WHEN re.course_cd IN ('01','02','03','06','07','09','10') AND re.track_cd::int < 50
                THEN res.horse_finish_turf_right
            WHEN re.course_cd IN ('04','05','08') AND re.track_cd::int < 50
                THEN res.horse_finish_turf_left
            WHEN re.course_cd IN ('01','02','03','06','07','09','10') AND re.track_cd::int >= 50
                THEN res.horse_finish_dirt_right
            WHEN re.course_cd IN ('04','05','08') AND re.track_cd::int >= 50
                THEN res.horse_finish_dirt_left
        END AS _h_turn,
        -- ============================================================
        -- 馬の賞金(実力指標)
        -- ============================================================
        COALESCE(res.horse_prize_flat, 0) + COALESCE(res.horse_prize_steeple, 0)
            AS horse_total_prize
    FROM race_entry_stats res
    JOIN race_entries re ON res.race_id = re.race_id AND res.horse_cd = re.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND (%s IS NULL OR re.race_date >= %s)
      AND (%s IS NULL OR re.race_date <= %s)
)
SELECT
    race_id,
    horse_cd,
    horse_total_prize,
    -- 馬場状態マッチ: show_rate
    CASE WHEN (COALESCE((_h_cond->>0)::int,0)+COALESCE((_h_cond->>1)::int,0)
             +COALESCE((_h_cond->>2)::int,0)+COALESCE((_h_cond->>3)::int,0)
             +COALESCE((_h_cond->>4)::int,0)+COALESCE((_h_cond->>5)::int,0)) > 0
         THEN (COALESCE((_h_cond->>0)::float,0)+COALESCE((_h_cond->>1)::float,0)
              +COALESCE((_h_cond->>2)::float,0))
             /(COALESCE((_h_cond->>0)::int,0)+COALESCE((_h_cond->>1)::int,0)
              +COALESCE((_h_cond->>2)::int,0)+COALESCE((_h_cond->>3)::int,0)
              +COALESCE((_h_cond->>4)::int,0)+COALESCE((_h_cond->>5)::int,0))::float
         ELSE 0 END AS horse_condition_show_rate,
    COALESCE((_h_cond->>0)::int,0)+COALESCE((_h_cond->>1)::int,0)
        +COALESCE((_h_cond->>2)::int,0)+COALESCE((_h_cond->>3)::int,0)
        +COALESCE((_h_cond->>4)::int,0)+COALESCE((_h_cond->>5)::int,0) AS horse_condition_starts,
    -- 距離マッチ: show_rate
    CASE WHEN (COALESCE((_h_dist->>0)::int,0)+COALESCE((_h_dist->>1)::int,0)
             +COALESCE((_h_dist->>2)::int,0)+COALESCE((_h_dist->>3)::int,0)
             +COALESCE((_h_dist->>4)::int,0)+COALESCE((_h_dist->>5)::int,0)) > 0
         THEN (COALESCE((_h_dist->>0)::float,0)+COALESCE((_h_dist->>1)::float,0)
              +COALESCE((_h_dist->>2)::float,0))
             /(COALESCE((_h_dist->>0)::int,0)+COALESCE((_h_dist->>1)::int,0)
              +COALESCE((_h_dist->>2)::int,0)+COALESCE((_h_dist->>3)::int,0)
              +COALESCE((_h_dist->>4)::int,0)+COALESCE((_h_dist->>5)::int,0))::float
         ELSE 0 END AS horse_distance_show_rate,
    COALESCE((_h_dist->>0)::int,0)+COALESCE((_h_dist->>1)::int,0)
        +COALESCE((_h_dist->>2)::int,0)+COALESCE((_h_dist->>3)::int,0)
        +COALESCE((_h_dist->>4)::int,0)+COALESCE((_h_dist->>5)::int,0) AS horse_distance_starts,
    -- 回りマッチ: show_rate
    CASE WHEN (COALESCE((_h_turn->>0)::int,0)+COALESCE((_h_turn->>1)::int,0)
             +COALESCE((_h_turn->>2)::int,0)+COALESCE((_h_turn->>3)::int,0)
             +COALESCE((_h_turn->>4)::int,0)+COALESCE((_h_turn->>5)::int,0)) > 0
         THEN (COALESCE((_h_turn->>0)::float,0)+COALESCE((_h_turn->>1)::float,0)
              +COALESCE((_h_turn->>2)::float,0))
             /(COALESCE((_h_turn->>0)::int,0)+COALESCE((_h_turn->>1)::int,0)
              +COALESCE((_h_turn->>2)::int,0)+COALESCE((_h_turn->>3)::int,0)
              +COALESCE((_h_turn->>4)::int,0)+COALESCE((_h_turn->>5)::int,0))::float
         ELSE 0 END AS horse_turn_show_rate,
    COALESCE((_h_turn->>0)::int,0)+COALESCE((_h_turn->>1)::int,0)
        +COALESCE((_h_turn->>2)::int,0)+COALESCE((_h_turn->>3)::int,0)
        +COALESCE((_h_turn->>4)::int,0)+COALESCE((_h_turn->>5)::int,0) AS horse_turn_starts,
    -- 距離マッチ: win_rate
    CASE WHEN (COALESCE((_h_dist->>0)::int,0)+COALESCE((_h_dist->>1)::int,0)
             +COALESCE((_h_dist->>2)::int,0)+COALESCE((_h_dist->>3)::int,0)
             +COALESCE((_h_dist->>4)::int,0)+COALESCE((_h_dist->>5)::int,0)) > 0
         THEN COALESCE((_h_dist->>0)::float,0)
             /(COALESCE((_h_dist->>0)::int,0)+COALESCE((_h_dist->>1)::int,0)
              +COALESCE((_h_dist->>2)::int,0)+COALESCE((_h_dist->>3)::int,0)
              +COALESCE((_h_dist->>4)::int,0)+COALESCE((_h_dist->>5)::int,0))::float
         ELSE 0 END AS horse_distance_win_rate
FROM helpers
"""

# ---------------------------------------------------------------------------
# Phase 2.9: 血統コード取得(Target Encoding 用)
# ---------------------------------------------------------------------------

_SQL_BLOODLINE = """
SELECT
    re.race_id,
    re.horse_cd,
    h.sire_cd,
    h.dam_sire_cd
FROM race_entries re
JOIN horses h ON re.horse_cd = h.horse_cd
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
"""

# ---------------------------------------------------------------------------
# Phase B: 種牡馬 PiT(Point-in-Time)月次累積成績
# ---------------------------------------------------------------------------

_SQL_SIRE_MONTHLY_STATS = """
WITH sire_offspring_results AS (
    SELECT
        h.sire_cd,
        DATE_TRUNC('month', r.race_date)::date AS race_month,
        r.track_cd::int AS track_cd_int,
        r.distance,
        re.post_final_position
    FROM race_entries re
    JOIN races r ON re.race_id = r.race_id
    JOIN horses h ON re.horse_cd = h.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND re.post_final_position IS NOT NULL
      AND re.post_final_position > 0
      AND h.sire_cd IS NOT NULL
      AND h.sire_cd <> ''
      AND (%s IS NULL OR r.race_date <= %s)
),
monthly_agg AS (
    SELECT
        sire_cd,
        race_month,
        COUNT(*) AS m_starts,
        SUM(CASE WHEN post_final_position = 1 THEN 1 ELSE 0 END) AS m_wins,
        SUM(CASE WHEN post_final_position <= 3 THEN 1 ELSE 0 END) AS m_shows,
        SUM(CASE WHEN track_cd_int < 30 THEN 1 ELSE 0 END) AS m_turf_starts,
        SUM(CASE WHEN track_cd_int < 30 AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_turf_wins,
        SUM(CASE WHEN track_cd_int >= 50 THEN 1 ELSE 0 END) AS m_dirt_starts,
        SUM(CASE WHEN track_cd_int >= 50 AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_dirt_wins,
        SUM(CASE WHEN distance < 1400 THEN 1 ELSE 0 END) AS m_sprint_starts,
        SUM(CASE WHEN distance < 1400 AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_sprint_wins,
        SUM(CASE WHEN distance >= 1400 AND distance < 1800 THEN 1 ELSE 0 END) AS m_mile_starts,
        SUM(CASE WHEN distance >= 1400 AND distance < 1800
            AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_mile_wins,
        SUM(CASE WHEN distance >= 1800 AND distance < 2200 THEN 1 ELSE 0 END) AS m_middle_starts,
        SUM(CASE WHEN distance >= 1800 AND distance < 2200
            AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_middle_wins,
        SUM(CASE WHEN distance >= 2200 THEN 1 ELSE 0 END) AS m_long_starts,
        SUM(CASE WHEN distance >= 2200 AND post_final_position = 1 THEN 1 ELSE 0 END) AS m_long_wins
    FROM sire_offspring_results
    GROUP BY sire_cd, race_month
)
SELECT
    sire_cd,
    race_month,
    SUM(m_starts) OVER w AS cum_starts,
    SUM(m_wins) OVER w AS cum_wins,
    SUM(m_shows) OVER w AS cum_shows,
    SUM(m_turf_starts) OVER w AS cum_turf_starts,
    SUM(m_turf_wins) OVER w AS cum_turf_wins,
    SUM(m_dirt_starts) OVER w AS cum_dirt_starts,
    SUM(m_dirt_wins) OVER w AS cum_dirt_wins,
    SUM(m_sprint_starts) OVER w AS cum_sprint_starts,
    SUM(m_sprint_wins) OVER w AS cum_sprint_wins,
    SUM(m_mile_starts) OVER w AS cum_mile_starts,
    SUM(m_mile_wins) OVER w AS cum_mile_wins,
    SUM(m_middle_starts) OVER w AS cum_middle_starts,
    SUM(m_middle_wins) OVER w AS cum_middle_wins,
    SUM(m_long_starts) OVER w AS cum_long_starts,
    SUM(m_long_wins) OVER w AS cum_long_wins
FROM monthly_agg
WINDOW w AS (PARTITION BY sire_cd ORDER BY race_month
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
ORDER BY sire_cd, race_month
"""

_SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE = """
SELECT
    re.race_id,
    re.horse_number,
    (re.odds_anomaly->'snapshots'->>'{snapshot_key}')::float AS odds_snapshot,
    (re.odds_anomaly->'snapshot_minutes_before'->>'{snapshot_key}')::int AS minutes_before_snapshot
FROM race_entries re
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.odds_anomaly IS NOT NULL
  AND re.odds_anomaly::text <> '{{}}'
  AND re.odds_anomaly->'snapshots' ? '{snapshot_key}'
  AND (re.odds_anomaly->'snapshots'->>'{snapshot_key}') IS NOT NULL
  AND (re.odds_anomaly->'snapshots'->>'{snapshot_key}')::float > 0
  AND (%s IS NULL OR re.race_date >= %s)
  AND (%s IS NULL OR re.race_date <= %s)
ORDER BY re.race_id, re.horse_number
"""


def _read_sql(query: str, conn: connection, params: tuple[object, ...] | None = None) -> pd.DataFrame:
    """SQL クエリを実行し DataFrame を返す."""
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description] if cur.description is not None else []
        return pd.DataFrame(rows, columns=columns)
    except psycopg2.Error as e:
        logger.warning("SQL 実行に失敗", error=str(e))
        raise DbConnectionError(f"SQL 実行エラー: {e}") from e


_SQL_BRACKET_NUMBERS_BY_RACE_IDS = """
SELECT
    re.race_id::text AS race_id,
    re.horse_number::int AS horse_number,
    re.bracket_number::int AS bracket_number
FROM race_entries re
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.race_id = ANY(%s::text[])
"""

_SQL_SETTLEMENT_ODDS_BY_RACE_IDS = """
SELECT
    re.race_id::text AS race_id,
    re.horse_number::int AS horse_number,
    re.odds::float AS settlement_odds
FROM race_entries re
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.odds > 0
  AND re.race_id = ANY(%s::text[])
"""

_SQL_RACE_COURSE_META_BY_RACE_IDS = """
SELECT DISTINCT ON (re.race_id)
    re.race_id::text AS race_id,
    re.course_cd::text AS course_cd,
    re.distance::int AS distance
FROM race_entries re
WHERE re.data_division = '7'
  AND re.is_cancelled = false
  AND re.exception_cd = '0'
  AND re.race_id = ANY(%s::text[])
ORDER BY re.race_id, re.horse_number
"""


def load_bracket_numbers_for_race_ids(
    race_ids: Sequence[str],
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """指定 race_id 集合に属する出走馬の枠番を取得する.

    `predictions.csv` に `bracket_number` が無い場合、L1/枠連候補用に DB から付帯する用途を想定する。

    Args:
        race_ids: レース ID の列 (重複可。空なら空 DataFrame を返す)

    Returns:
        `race_id`, `horse_number`, `bracket_number` 列を持つ DataFrame.
    """
    unique: list[str] = []
    seen: set[str] = set()
    for rid in race_ids:
        s = str(rid).strip()
        if not s or s in seen:
            continue
        seen.add(s)
        unique.append(s)
    if not unique:
        return pd.DataFrame(columns=["race_id", "horse_number", "bracket_number"])
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        df = _read_sql(_SQL_BRACKET_NUMBERS_BY_RACE_IDS, conn, (unique,))
    if not df.empty:
        df = df.sort_values(["race_id", "horse_number"], ignore_index=True)
    logger.info("枠番 bracket_number をロード", race_ids=len(unique), rows=len(df))
    return df


def load_settlement_odds_for_race_ids(
    race_ids: Sequence[str],
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """確定寄り ``race_entries.odds`` を決済参照用に取得する.

    G2-full OOF 凍結時、Layer1 入力が t6 化された predictions から
    ``settlement_odds`` 列を付与する用途を想定する。
    """
    unique: list[str] = []
    seen: set[str] = set()
    for rid in race_ids:
        s = str(rid).strip()
        if not s or s in seen:
            continue
        seen.add(s)
        unique.append(s)
    if not unique:
        return pd.DataFrame(columns=["race_id", "horse_number", "settlement_odds"])
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        df = _read_sql(_SQL_SETTLEMENT_ODDS_BY_RACE_IDS, conn, (unique,))
    if not df.empty:
        df = df.sort_values(["race_id", "horse_number"], ignore_index=True)
    logger.info("決済参照 odds をロード", race_ids=len(unique), rows=len(df))
    return df


def load_race_course_meta_for_race_ids(
    race_ids: Sequence[str],
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """指定 race_id 集合の競馬場・距離メタを取得する.

    Returns:
        `race_id`, `course_cd`, `distance` 列を持つ DataFrame.
    """
    unique: list[str] = []
    seen: set[str] = set()
    for rid in race_ids:
        s = str(rid).strip()
        if not s or s in seen:
            continue
        seen.add(s)
        unique.append(s)
    if not unique:
        return pd.DataFrame(columns=["race_id", "course_cd", "distance"])
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        df = _read_sql(_SQL_RACE_COURSE_META_BY_RACE_IDS, conn, (unique,))
    if not df.empty:
        df = df.sort_values("race_id", ignore_index=True)
    logger.info("race course meta をロード", race_ids=len(unique), rows=len(df))
    return df


def merge_bracket_numbers_into_predictions_dataframe(
    df: pd.DataFrame,
    *,
    statement_timeout_ms: int = 300_000,
) -> pd.DataFrame:
    """`predictions` 風の DataFrame に `bracket_number` 列を DB から左結合する.

    必須列: `race_id`, `horse_number`。`load_bracket_numbers_for_race_ids` を用いる。

    既存の `bracket_number` 列は、結合前に**削除**して DB 値で置き替える (L1/P44 入力整合用)。
    """
    if df.empty or "race_id" not in df.columns or "horse_number" not in df.columns:
        return df
    work = df.copy()
    work["race_id"] = work["race_id"].astype(str)
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce")
    rids = work["race_id"].dropna().unique().tolist()
    bdf = load_bracket_numbers_for_race_ids(rids, statement_timeout_ms=statement_timeout_ms)
    if bdf.empty:
        return work
    bdf = bdf.copy()
    bdf["race_id"] = bdf["race_id"].astype(str)
    bdf["horse_number"] = pd.to_numeric(bdf["horse_number"], errors="coerce")
    return work.drop(columns=["bracket_number"], errors="ignore").merge(
        bdf,
        on=["race_id", "horse_number"],
        how="left",
    )


def load_race_entries(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """JRA 確定レースの出走馬データをロードする.

    Args:
        start_date: 取得開始日(YYYY-MM-DD)。None なら下限なし。
        end_date: 取得終了日(YYYY-MM-DD)。None なら上限なし。

    Returns:
        出走馬の DataFrame.
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_RACE_ENTRIES, conn, params=params)
    logger.info(
        "出走馬データをロード",
        rows=len(df),
        races=df["race_id"].nunique(),
        start_date=start_date,
        end_date=end_date,
    )
    return df


def load_payouts(*, statement_timeout_ms: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """単勝・複勝の払戻データをロードする.

    Returns:
        (単勝払戻 DataFrame, 複勝払戻 DataFrame) のタプル.
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        win_df = _read_sql(_SQL_PAYOUTS_WIN, conn)
        place_df = _read_sql(_SQL_PAYOUTS_PLACE, conn)
    logger.info("払戻データをロード", win=len(win_df), place=len(place_df))
    return win_df, place_df


def load_wide_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """ワイド払戻データをロードする.

    horse_numbers カラムから馬番ペアを展開して返す。

    Returns:
        race_id, horse_number_1, horse_number_2, payout_amount を含む DataFrame.
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        df = _read_sql(_SQL_PAYOUTS_WIDE, conn)
    logger.info("ワイド払戻データをロード", rows=len(df))
    if df.empty:
        return pd.DataFrame(columns=["race_id", "horse_number_1", "horse_number_2", "payout_amount"])

    rows = []
    for _, row in df.iterrows():
        nums = row["horse_numbers"]
        if isinstance(nums, str):
            parts = [int(x.strip()) for x in nums.split("-") if x.strip().isdigit()]
        elif isinstance(nums, (list, np.ndarray)):
            parts = [int(x) for x in nums]
        else:
            continue
        if len(parts) >= 2:
            rows.append(
                {
                    "race_id": row["race_id"],
                    "horse_number_1": min(parts[0], parts[1]),
                    "horse_number_2": max(parts[0], parts[1]),
                    "payout_amount": row["payout_amount"],
                }
            )
    return pd.DataFrame(rows)


def _expand_pair_payout_rows(
    *,
    payouts_df: pd.DataFrame,
    order_sensitive: bool,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in payouts_df.iterrows():
        nums = row["horse_numbers"]
        if isinstance(nums, str):
            parts = [int(x.strip()) for x in nums.split("-") if x.strip().isdigit()]
        elif isinstance(nums, (list, np.ndarray)):
            parts = [int(x) for x in nums]
        else:
            continue
        if len(parts) < 2:
            continue
        first = parts[0]
        second = parts[1]
        if not order_sensitive:
            first, second = min(first, second), max(first, second)
        rows.append(
            {
                "race_id": row["race_id"],
                "horse_number_1": first,
                "horse_number_2": second,
                "payout_amount": row["payout_amount"],
            }
        )
    return pd.DataFrame(rows)


def _load_pair_payouts_by_types(
    *,
    payout_types: tuple[str, ...],
    order_sensitive: bool,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        raw = _read_sql(_SQL_PAYOUTS_BY_TYPES, conn, params=(list(payout_types),))
    if raw.empty:
        return pd.DataFrame(columns=["race_id", "horse_number_1", "horse_number_2", "payout_amount"])
    return _expand_pair_payout_rows(payouts_df=raw, order_sensitive=order_sensitive)


def load_quinella_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """馬連払戻データをロードする.

    payout_type はデータソース差分に備え、複数候補を許容する。
    """
    payout_types = ("quinella", "umaren")
    df = _load_pair_payouts_by_types(
        payout_types=payout_types,
        order_sensitive=False,
        statement_timeout_ms=statement_timeout_ms,
    )
    logger.info("馬連払戻データをロード", rows=len(df), payout_types=list(payout_types))
    return df


def load_quinella_bracket_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """枠連払戻データをロードする.

    ``payout_type = 'quinella_bracket'``。列名は馬連と同形 (``horse_number_1`` / ``horse_number_2``) だが、
    値は**枠番**である。``load_quinella_payouts`` とは別ローダとし、誤結合を避ける。
    """
    payout_types = ("quinella_bracket",)
    df = _load_pair_payouts_by_types(
        payout_types=payout_types,
        order_sensitive=False,
        statement_timeout_ms=statement_timeout_ms,
    )
    logger.info("枠連払戻データをロード", rows=len(df), payout_types=list(payout_types))
    return df


def load_exacta_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """馬単払戻データをロードする.

    payout_type はデータソース差分に備え、複数候補を許容する。
    """
    payout_types = ("exacta", "umatan")
    df = _load_pair_payouts_by_types(
        payout_types=payout_types,
        order_sensitive=True,
        statement_timeout_ms=statement_timeout_ms,
    )
    logger.info("馬単払戻データをロード", rows=len(df), payout_types=list(payout_types))
    return df


def _expand_triple_payout_rows(
    *,
    payouts_df: pd.DataFrame,
    order_sensitive: bool,
) -> pd.DataFrame:
    """3 頭組の払戻行を展開する."""
    rows: list[dict[str, object]] = []
    for _, row in payouts_df.iterrows():
        nums = row["horse_numbers"]
        if isinstance(nums, str):
            parts = [int(x.strip()) for x in nums.split("-") if x.strip().isdigit()]
        elif isinstance(nums, (list, np.ndarray)):
            parts = [int(x) for x in nums]
        else:
            continue
        if len(parts) < 3:
            continue
        first, second, third = parts[0], parts[1], parts[2]
        if not order_sensitive:
            first, second, third = sorted([first, second, third])
        rows.append(
            {
                "race_id": row["race_id"],
                "horse_number_1": first,
                "horse_number_2": second,
                "horse_number_3": third,
                "payout_amount": row["payout_amount"],
            }
        )
    return pd.DataFrame(rows)


def _load_triple_payouts_by_types(
    *,
    payout_types: tuple[str, ...],
    order_sensitive: bool,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        raw = _read_sql(_SQL_PAYOUTS_BY_TYPES, conn, params=(list(payout_types),))
    if raw.empty:
        return pd.DataFrame(columns=["race_id", "horse_number_1", "horse_number_2", "horse_number_3", "payout_amount"])
    return _expand_triple_payout_rows(payouts_df=raw, order_sensitive=order_sensitive)


def load_trio_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """三連複払戻データをロードする."""
    payout_types = ("trio", "sanrenpuku")
    df = _load_triple_payouts_by_types(
        payout_types=payout_types,
        order_sensitive=False,
        statement_timeout_ms=statement_timeout_ms,
    )
    logger.info("三連複払戻データをロード", rows=len(df), payout_types=list(payout_types))
    return df


def load_trifecta_payouts(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """三連単払戻データをロードする."""
    payout_types = ("trifecta", "sanrentan")
    df = _load_triple_payouts_by_types(
        payout_types=payout_types,
        order_sensitive=True,
        statement_timeout_ms=statement_timeout_ms,
    )
    logger.info("三連単払戻データをロード", rows=len(df), payout_types=list(payout_types))
    return df


def load_entry_stats(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """race_entry_stats から出走時点スナップショットをロードする.

    MV と異なりリーク防止済みの時点データである。

    Args:
        start_date: 取得開始日(YYYY-MM-DD)。None なら下限なし。
        end_date: 取得終了日(YYYY-MM-DD)。None なら上限なし。

    Returns:
        出走時点統計の DataFrame.
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_ENTRY_STATS, conn, params=params)
    logger.info("出走時点統計をロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def _load_all_previous_races(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """全前走データをロードする(内部共通関数).

    Returns:
        全前走データの DataFrame(prev_rank 付き)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_PREVIOUS_RACES, conn, params=params)
    return df


def load_previous_race_features(
    all_prev: pd.DataFrame | None = None,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """前走データをロードし、直近 1 走分のみ返す.

    Args:
        all_prev: _load_all_previous_races() の結果。None なら内部でロードする。

    Returns:
        前走データ(prev_rank=1 のみ)の DataFrame.
        結合キーは (horse_cd, target_race_date) である。
    """
    if all_prev is None:
        all_prev = _load_all_previous_races(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
    df = all_prev[all_prev["prev_rank"] == 1].drop(columns=["prev_rank"])
    logger.info("前走データをロード", rows=len(df))
    return df


def load_multi_race_trends(
    all_prev: pd.DataFrame | None = None,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """直近 5 走分のトレンド特徴量を集約して返す(Tier 2-1).

    速度トレンド・着順トレンド・上がりトレンド・平均速度・ベスト速度・安定性を計算する。

    Args:
        all_prev: _load_all_previous_races() の結果。None なら内部でロードする。

    Returns:
        各馬のトレンド特徴量 DataFrame。結合キーは (horse_cd, target_race_date)。
    """
    if all_prev is None:
        all_prev = _load_all_previous_races(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )

    df = all_prev[all_prev["prev_rank"] <= 5].copy()
    result = _aggregate_multi_race(df)
    logger.info("複数走トレンド特徴量を計算", rows=len(result))
    return result


def load_prev_k_position_pilot(
    all_prev: pd.DataFrame,
    *,
    max_k: int = 5,
) -> pd.DataFrame:
    """直近 max_k 走の着順を prev{k}_position として横持ちする (パイロット列、学習ホワイトリスト外).

    Args:
        all_prev: _load_all_previous_races() の結果。
        max_k: 最大何走前まで展開するか (既定 5)。

    Returns:
        (horse_cd, target_race_date) ごとに prev1_position..prev{max_k}_position と
        prev_runs_available_5 を持つ DataFrame。
    """
    if all_prev.empty:
        return pd.DataFrame(columns=["horse_cd", "target_race_date"])
    sub = all_prev[all_prev["prev_rank"] <= max_k].copy()
    if sub.empty:
        return pd.DataFrame(columns=["horse_cd", "target_race_date"])
    key = ["horse_cd", "target_race_date"]
    pivot = sub.pivot_table(
        index=key,
        columns="prev_rank",
        values="prev_position",
        aggfunc="first",
    )
    renames = {c: f"prev{int(float(c))}_position" for c in pivot.columns}
    pivot = pivot.rename(columns=renames)
    for k in range(1, max_k + 1):
        name = f"prev{k}_position"
        if name not in pivot.columns:
            pivot[name] = np.nan
    cnt = sub.groupby(key)["prev_rank"].count().rename("prev_runs_available_5")
    out = pivot.reset_index()
    out = out.merge(cnt.reset_index(), on=key, how="left")
    return out


def _regression_slope(vals: np.ndarray) -> float:
    """時系列回帰の傾き(正 = 改善方向)を返す."""
    values = np.asarray(vals, dtype=float)
    if len(values) < 2:
        return float("nan")
    x = np.arange(len(values), dtype=float)
    std = np.std(values)
    if std == 0:
        return 0.0
    return float(np.polyfit(x, values, 1)[0])


def _aggregate_multi_race(df: pd.DataFrame) -> pd.DataFrame:
    """直近 5 走データからトレンド特徴量を集約する."""
    key = ["horse_cd", "target_race_date"]

    # prev_rank でソート(1=最新、5=最古)
    df = df.sort_values([*key, "prev_rank"])

    r3 = df[df["prev_rank"] <= 3]

    # --- 基本統計量 ---
    agg = r3.groupby(key).agg(
        avg_speed_3r=("prev_speed_nishida", "mean"),
        consistency_3r=("prev_speed_nishida", "std"),
    )

    best = df.groupby(key)["prev_speed_nishida"].max().rename("best_speed_5r")
    agg = agg.join(best, how="outer")

    # --- トレンド(回帰係数) ---
    # prev_rank 順(1=新→3=古)を時系列順(古→新)に反転してから回帰
    for col, feat_name in [
        ("prev_speed_nishida", "speed_trend_3r"),
        ("prev_position", "position_trend_3r"),
        ("prev_last_3f", "last3f_trend_3r"),
    ]:
        trend = r3.groupby(key)[col].apply(lambda s: _regression_slope(s.dropna().values[::-1])).rename(feat_name)
        agg = agg.join(trend, how="outer")

    return agg.reset_index()


def _parse_dm_time_sec(raw: str | None) -> float:
    """DM予測タイム文字列(例: '14606' → 1分46秒06 → 106.06秒)を秒に変換する."""
    if raw is None or not isinstance(raw, str) or len(raw) < 4:
        return float("nan")
    try:
        minutes = int(raw[0])
        secs = int(raw[1:3])
        hundredths = int(raw[3:5]) if len(raw) >= 5 else 0
        return float(minutes * 60 + secs) + hundredths / 100.0
    except (ValueError, IndexError):
        return float("nan")


def load_dm_mining_predictions(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """DM(データマイニング)予測値をロードする.

    prediction_phase='7'(直前予測)のみ取得し、dm_time を秒に変換する。

    Returns:
        dm_time_sec / dm_error_plus_sec / dm_error_minus_sec を含む DataFrame。
        結合キーは (race_id, horse_number)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_DM_MINING, conn, params=params)

    df["dm_time_sec"] = df["dm_time_raw"].apply(_parse_dm_time_sec)
    df["dm_error_plus_sec"] = pd.to_numeric(df["dm_error_plus_raw"], errors="coerce").fillna(0) / 10.0
    df["dm_error_minus_sec"] = pd.to_numeric(df["dm_error_minus_raw"], errors="coerce").fillna(0) / 10.0
    df = df.drop(columns=["dm_time_raw", "dm_error_plus_raw", "dm_error_minus_raw"])
    df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    logger.info("DM予測データをロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def load_tm_mining_predictions(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """TM(タイムマイニング)予測スコアをロードする.

    prediction_phase='7'(直前予測)のみ取得し、tm_score を数値化する。

    Returns:
        tm_score を含む DataFrame。結合キーは (race_id, horse_number)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_TM_MINING, conn, params=params)

    df["tm_score"] = pd.to_numeric(df["tm_score_raw"], errors="coerce") / 10.0
    df = df.drop(columns=["tm_score_raw"])
    df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    logger.info("TM予測データをロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def load_courses(*, statement_timeout_ms: int | None = None) -> pd.DataFrame:
    """コース物理特性をロードする(Tier 2-4)。

    直線距離・高低差に加え、`rotation_direction`・`full_gate` を含む。外部補完列は NULL があり得る。

    Returns:
        courses テーブルの DataFrame。結合キーは (course_cd, track_cd, distance)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        df = _read_sql(_SQL_COURSES, conn)
    logger.info("コース情報をロード", rows=len(df))
    return df


def load_discourse_evaluation(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """race_entries_extra から評価系3項目をロードする.

    Returns:
        discourse_evaluation / nk_stable_evaluation / nk_training_evaluation
        を含む DataFrame。結合キーは (race_id, horse_number)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_DISCOURSE_EVAL, conn, params=params)
    logger.info("談話評価をロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def load_structured_comment_features(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """race_comments_features 由来の構造化コメント特徴量をロードする.

    Returns:
        sc_* / ta_* を含む DataFrame。結合キーは (race_id, horse_number)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_STRUCTURED_COMMENT_FEATURES, conn, params=params)
    logger.info("構造化コメント特徴量をロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def _validate_snapshot_key(snapshot_key: str) -> str:
    """odds_anomaly snapshots のキーを検証する."""
    normalized = snapshot_key.strip().lower()
    if not re.fullmatch(r"t[1-9][0-9]*", normalized):
        msg = f"不正な snapshot_key: {snapshot_key}"
        raise ValueError(msg)
    return normalized


def load_quinella_bracket_odds(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """`odds` テーブルから枠連(quinella_bracket)の確定オッズをロードする.

    行は (race_id, bracket_low, bracket_high, odds_value)。枠番は昇順ペアに正規化する。

    Args:
        start_date: 取得開始日(YYYY-MM-DD)。None なら下限なし。
        end_date: 取得終了日(YYYY-MM-DD)。None なら上限なし。
        statement_timeout_ms: DB 文タイムアウト。

    Returns:
        枠連オッズの DataFrame。0 件のときは空。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_QUINELLA_BRACKET_ODDS, conn, params=params)
    if not df.empty:
        df = df.drop_duplicates(subset=["race_id", "bracket_low", "bracket_high"], keep="last")
        df["race_id"] = df["race_id"].astype(str)
    logger.info(
        "枠連オッズ(odds.quinella_bracket)をロード",
        rows=len(df),
        start_date=start_date,
        end_date=end_date,
    )
    return df


def _race_date_bounds_from_prediction_df(pred_df: pd.DataFrame) -> tuple[date, date] | None:
    """``race_date`` 列から有効な最小日・最大日を得る。得られないときは None。"""
    if "race_date" not in pred_df.columns:
        return None
    parsed = pd.to_datetime(pred_df["race_date"], errors="coerce").dt.date
    parsed = parsed.dropna()
    if parsed.empty:
        return None
    return parsed.min(), parsed.max()


def load_quinella_bracket_odds_for_prediction_dataframe(
    pred_df: pd.DataFrame,
    *,
    statement_timeout_ms: int | None = 120_000,
) -> pd.DataFrame | None:
    """メモリ上の予測DataFrameの ``race_date`` 範囲で枠連オッズをロードする.

    日付範囲が決められないときは None (DB に問い合わせない)。
    """
    bounds = _race_date_bounds_from_prediction_df(pred_df)
    if bounds is None:
        logger.info("予測DataFrameから race_date 範囲を得られないため枠連オッズロードをスキップ")
        return None
    start_d, end_d = bounds
    return load_quinella_bracket_odds(
        start_date=start_d.isoformat(),
        end_date=end_d.isoformat(),
        statement_timeout_ms=statement_timeout_ms,
    )


def load_quinella_bracket_odds_for_prediction_csvs(
    csv_paths: Sequence[Path | str],
    *,
    statement_timeout_ms: int | None = 120_000,
) -> pd.DataFrame | None:
    """複数の予測CSVに含まれる ``race_date`` の最小・最大の範囲で枠連オッズをロードする.

    ``race_date`` 列が無い・パース不能のみ・ファイルが無いパスはスキップする。
    いずれからも有効な日付が得られないときは None を返す (呼び出し側は ``simulate_window`` へ None を渡し近似に任せる)。

    Args:
        csv_paths: 予測CSVのパス列 (通常は複数ウィンドウの OOF など)。
        statement_timeout_ms: DB 文タイムアウト。

    Returns:
        ``load_quinella_bracket_odds`` の戻り値。日付範囲が決められないときは None。
    """
    merged: list[date] = []
    for raw in csv_paths:
        path = Path(raw)
        if not path.is_file():
            continue
        try:
            part = pd.read_csv(path, usecols=["race_date"])
        except (ValueError, OSError, KeyError):
            continue
        bounds = _race_date_bounds_from_prediction_df(part)
        if bounds is None:
            continue
        merged.extend((bounds[0], bounds[1]))
    if not merged:
        logger.info("予測CSVから race_date 範囲を得られないため枠連オッズロードをスキップ", n_paths=len(csv_paths))
        return None
    start_d = min(merged)
    end_d = max(merged)
    return load_quinella_bracket_odds(
        start_date=start_d.isoformat(),
        end_date=end_d.isoformat(),
        statement_timeout_ms=statement_timeout_ms,
    )


def load_odds_snapshot(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    snapshot_key: str = "t6",
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """race_entries.odds_anomaly から指定時点オッズをロードする."""
    normalized_snapshot = _validate_snapshot_key(snapshot_key)
    sql = _SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE.format(snapshot_key=normalized_snapshot)
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(sql, conn, params=params)
    logger.info(
        "オッズスナップショットをロード",
        rows=len(df),
        start_date=start_date,
        end_date=end_date,
        snapshot_key=normalized_snapshot,
    )
    return df


def load_odds_t30_snapshot(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """race_entries.odds_anomaly から t6(発走30分前)オッズをロードする."""
    df = load_odds_snapshot(
        start_date=start_date,
        end_date=end_date,
        snapshot_key="t6",
        statement_timeout_ms=statement_timeout_ms,
    ).rename(
        columns={
            "odds_snapshot": "odds_t30",
            "minutes_before_snapshot": "minutes_before_t6",
        }
    )
    return df


def load_expanded_stats(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """条件マッチ拡張統計(馬場/距離/回り別成績)をロードする.

    race_entry_stats の JSONB データをレース条件に動的マッチさせて
    show_rate / win_rate に変換済みの DataFrame を返す。

    Returns:
        条件マッチ成績の DataFrame。結合キーは (race_id, horse_cd)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_EXPANDED_STATS, conn, params=params)
    logger.info("条件マッチ拡張統計をロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def load_bloodline(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """血統コード(種牡馬・母父)をロードする.

    Returns:
        sire_cd, dam_sire_cd を含む DataFrame。結合キーは (race_id, horse_cd)。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn:
        params: tuple[object, ...] = (start_date, start_date, end_date, end_date)
        df = _read_sql(_SQL_BLOODLINE, conn, params=params)
    logger.info("血統コードをロード", rows=len(df), start_date=start_date, end_date=end_date)
    return df


def load_sire_pit_stats(
    end_date: str | None = None,
    *,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """種牡馬の PiT 月次累積成績をロードする.

    全歴史的レース結果から種牡馬ごと・月ごとの累積成績を計算し、
    月次スナップショットとして返す。日付フィルタは end_date のみ。

    Returns:
        (sire_cd, race_month) をキーとする月次累積成績 DataFrame。
    """
    with get_connection(statement_timeout_ms=statement_timeout_ms or 120_000) as conn:
        params: tuple[object, ...] = (end_date, end_date)
        df = _read_sql(_SQL_SIRE_MONTHLY_STATS, conn, params=params)
    if "race_month" in df.columns:
        df["race_month"] = pd.to_datetime(df["race_month"])
    n_sires = df["sire_cd"].nunique() if len(df) > 0 else 0
    logger.info("種牡馬 PiT 月次累積成績をロード", rows=len(df), unique_sires=n_sires)
    return df


def merge_sire_features(df: pd.DataFrame, sire_stats: pd.DataFrame) -> pd.DataFrame:
    """種牡馬 PiT 成績を出走データに結合し、特徴量を生成する.

    各出走エントリの race_date の前月以前の最新スナップショットを
    merge_asof で PiT-correct に結合する。

    Args:
        df: sire_cd, race_date カラムを含む出走データ。
        sire_stats: load_sire_pit_stats() の戻り値。

    Returns:
        種牡馬特徴量が追加された DataFrame。
    """
    if sire_stats.empty or "sire_cd" not in df.columns:
        logger.warning("種牡馬 PiT 結合スキップ: データ不足")
        return df

    df = df.copy()
    df["_race_month"] = pd.to_datetime(df["race_date"]).dt.to_period("M").dt.to_timestamp()

    sire_stats = sire_stats.copy()
    sire_stats["race_month"] = pd.to_datetime(sire_stats["race_month"])

    unit = "us"
    df["_race_month"] = df["_race_month"].astype(f"datetime64[{unit}]")
    sire_stats["race_month"] = sire_stats["race_month"].astype(f"datetime64[{unit}]")

    sire_stats = sire_stats.sort_values("race_month")
    df_sorted = df.sort_values("_race_month")

    merged = pd.merge_asof(
        df_sorted[["race_id", "horse_cd", "sire_cd", "_race_month"]].rename(columns={"_race_month": "race_month"}),
        sire_stats,
        on="race_month",
        by="sire_cd",
        direction="backward",
        allow_exact_matches=False,
    )

    stat_cols = [c for c in merged.columns if c.startswith("cum_")]
    df = df.merge(
        merged[["race_id", "horse_cd", *stat_cols]],
        on=["race_id", "horse_cd"],
        how="left",
    )
    df = df.drop(columns=["_race_month"], errors="ignore")

    n_matched = df["cum_starts"].notna().sum()
    logger.info("種牡馬 PiT 特徴量を結合", matched=n_matched, total=len(df), coverage=f"{n_matched / len(df):.4f}")
    return df


def build_backtest_dataframe(
    start_date: str | None = None,
    end_date: str | None = None,
    *,
    include_previous_features: bool = True,
    include_prev_loss_features: bool = False,
    include_body_weight_z_3runs: bool = False,
    include_jockey_change_direction: bool = False,
    include_distance_change_signed: bool = False,
    include_style_consistency: bool = False,
    include_rest_pattern: bool = False,
    include_prev_time_delta: bool = False,
    include_form_peak_index: bool = False,
    include_optional_joins: bool = True,
    include_discourse_features: bool = True,
    include_structured_comment_features: bool = False,
    include_expanded_stats: bool = True,
    include_bloodline_features: bool = True,
    include_course_features: bool = True,
    include_mining_predictions: bool = True,
    include_sire_stats: bool = False,
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """バックテスト用の統合 DataFrame を構築する.

    出走馬データに払戻・前走・MV 統計を結合し、
    リーク防止済みの分析用 DataFrame を返す。

    ``include_optional_joins`` は **談話評価・構造化コメント**の結合のみを制御する。
    条件マッチ拡張統計・血統・コース物理・マイニング予測は、それぞれの
    ``include_expanded_stats`` / ``include_bloodline_features`` / ``include_course_features`` /
    ``include_mining_predictions`` に従い、``include_optional_joins`` とは独立に結合する。

    Returns:
        バックテスト用の統合 DataFrame.
    """
    logger.info("バックテスト用 DataFrame の構築を開始")

    # 1. 出走馬データ
    df = load_race_entries(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )

    # 2. 単勝払戻の結合
    win_payouts, place_payouts = load_payouts(statement_timeout_ms=statement_timeout_ms)
    df = _merge_win_payouts(df, win_payouts)
    df = _merge_place_payouts(df, place_payouts)

    # 3. race_entry_stats(出走時点スナップショット)の結合
    entry_stats = load_entry_stats(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )
    df = df.merge(entry_stats, on=["race_id", "horse_cd"], how="left")

    # 4. weight_diff の符号修正(DB は符号なし整数 + 符号カラム)
    df["signed_weight_diff"] = df["weight_diff"].fillna(0).astype(float)
    df.loc[df["weight_diff_sign"] == "-", "signed_weight_diff"] *= -1

    all_prev: pd.DataFrame | None = None
    if include_previous_features:
        # 5. 前走データの結合(prev の target_race_date = df の race_date)
        all_prev = _load_all_previous_races(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        prev = load_previous_race_features(all_prev)
        df = df.merge(
            prev,
            left_on=["horse_cd", "race_date"],
            right_on=["horse_cd", "target_race_date"],
            how="left",
        )
        df = df.drop(columns=["target_race_date"], errors="ignore")

        if include_prev_loss_features and all_prev is not None:
            from vanguard.analysis.prev_loss_features import (
                build_prev_loss_feature_frame,
                merge_prev_loss_features,
            )

            prev_loss = build_prev_loss_feature_frame(all_prev)
            df = merge_prev_loss_features(df, prev_loss)

        if include_body_weight_z_3runs and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_body_weight_z_3runs_stats,
                merge_body_weight_z_3runs,
            )

            bw_stats = build_body_weight_z_3runs_stats(all_prev)
            df = merge_body_weight_z_3runs(df, bw_stats)

        if include_jockey_change_direction and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_jockey_win_rate_lookup,
                build_prev_jockey_frame,
                merge_jockey_change_direction,
            )

            prev_jockey = build_prev_jockey_frame(all_prev)
            jockey_lookup = build_jockey_win_rate_lookup(df)
            df = merge_jockey_change_direction(df, jockey_lookup, prev_jockey=prev_jockey)

        if include_distance_change_signed and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_prev_distance_frame,
                merge_distance_change_signed,
            )

            prev_dist = build_prev_distance_frame(all_prev)
            df = merge_distance_change_signed(df, prev_dist)

        if include_style_consistency and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_style_consistency_stats,
                merge_style_consistency,
            )

            style_stats = build_style_consistency_stats(all_prev)
            df = merge_style_consistency(df, style_stats)

        if include_rest_pattern:
            from vanguard.analysis.implicit_knowledge_features import merge_rest_pattern

            df = merge_rest_pattern(df)

        if include_prev_time_delta and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_prev_time_delta_frame,
                merge_prev_time_delta,
            )

            prev_time = build_prev_time_delta_frame(all_prev)
            df = merge_prev_time_delta(df, prev_time)

        if include_form_peak_index and all_prev is not None:
            from vanguard.analysis.implicit_knowledge_features import (
                build_form_peak_index_stats,
                merge_form_peak_index,
            )

            peak_stats = build_form_peak_index_stats(all_prev)
            df = merge_form_peak_index(df, peak_stats)

    if include_optional_joins:
        # 6. 談話評価(race_entries_extra)の結合
        if include_discourse_features:
            discourse = load_discourse_evaluation(
                start_date=start_date,
                end_date=end_date,
                statement_timeout_ms=statement_timeout_ms,
            )
            df = df.merge(discourse, on=["race_id", "horse_number"], how="left")

        # 7. Phase 3: 構造化コメント特徴量の結合
        if include_structured_comment_features:
            comment_features = load_structured_comment_features(
                start_date=start_date,
                end_date=end_date,
                statement_timeout_ms=statement_timeout_ms,
            )
            df = df.merge(comment_features, on=["race_id", "horse_number"], how="left")

    # 8. Phase 2.9: 条件マッチ拡張統計の結合 (`include_optional_joins` とは独立)
    if include_expanded_stats:
        expanded = load_expanded_stats(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        df = df.merge(expanded, on=["race_id", "horse_cd"], how="left")

    # 9. Phase 2.9: 血統コードの結合
    if include_bloodline_features:
        blood = load_bloodline(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        df = df.merge(blood, on=["race_id", "horse_cd"], how="left")

    # 9.1. Phase B: 種牡馬 PiT 月次累積成績の結合
    if include_sire_stats and include_bloodline_features:
        sire_stats = load_sire_pit_stats(
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        df = merge_sire_features(df, sire_stats)

    # 9.5. DM/TM マイニング予測の結合
    if include_mining_predictions:
        dm = load_dm_mining_predictions(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        df = df.merge(dm, on=["race_id", "horse_number"], how="left")

        tm = load_tm_mining_predictions(
            start_date=start_date,
            end_date=end_date,
            statement_timeout_ms=statement_timeout_ms,
        )
        df = df.merge(tm, on=["race_id", "horse_number"], how="left")

    # 10. Tier 2-1: 複数走トレンド特徴量の結合
    if include_previous_features and all_prev is not None:
        multi_trends = load_multi_race_trends(all_prev)
        df = df.merge(
            multi_trends,
            left_on=["horse_cd", "race_date"],
            right_on=["horse_cd", "target_race_date"],
            how="left",
        )
        df = df.drop(columns=["target_race_date"], errors="ignore")

        prev_k = load_prev_k_position_pilot(all_prev)
        df = df.merge(
            prev_k,
            left_on=["horse_cd", "race_date"],
            right_on=["horse_cd", "target_race_date"],
            how="left",
        )
        df = df.drop(columns=["target_race_date"], errors="ignore")

    # 11. Tier 2-4: コース物理特性の結合
    if include_course_features:
        courses = load_courses(statement_timeout_ms=statement_timeout_ms)
        df = df.merge(courses, on=["course_cd", "track_cd", "distance"], how="left")

    # 12. 重複排除(結合で膨張した場合のガード)
    n_before = len(df)
    df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    if len(df) != n_before:
        logger.warning("最終重複排除", before=n_before, after=len(df))

    logger.info(
        "バックテスト用 DataFrame 構築完了",
        rows=len(df),
        columns=len(df.columns),
        races=df["race_id"].nunique(),
    )
    return df


def _merge_win_payouts(df: pd.DataFrame, win_payouts: pd.DataFrame) -> pd.DataFrame:
    """単勝払戻を出走馬データに結合する."""
    win_payouts = win_payouts.copy()
    win_payouts["winner_number"] = win_payouts["horse_numbers"].apply(
        lambda x: x[0] if isinstance(x, list) and len(x) > 0 else None
    )
    win_payouts = win_payouts.rename(columns={"payout_amount": "win_payout"})
    # 同一 race_id + horse_number の重複を排除(同着時は最初の行を採用)
    win_payouts = win_payouts.drop_duplicates(subset=["race_id", "winner_number"], keep="first")
    win_payouts = win_payouts[["race_id", "winner_number", "win_payout"]]

    n_before = len(df)
    df = df.merge(
        win_payouts,
        left_on=["race_id", "horse_number"],
        right_on=["race_id", "winner_number"],
        how="left",
    )
    df["win_payout"] = df["win_payout"].fillna(0).astype(int)
    df = df.drop(columns=["winner_number"], errors="ignore")
    if len(df) != n_before:
        logger.warning("単勝払戻結合で行数が変化", before=n_before, after=len(df))
        df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    return df


def _merge_place_payouts(df: pd.DataFrame, place_payouts: pd.DataFrame) -> pd.DataFrame:
    """複勝払戻を出走馬データに結合する."""
    place_payouts = place_payouts.copy()
    place_payouts["place_number"] = place_payouts["horse_numbers"].apply(
        lambda x: x[0] if isinstance(x, list) and len(x) > 0 else None
    )
    place_payouts = place_payouts.rename(columns={"payout_amount": "place_payout"})
    # 同一 race_id + horse_number の重複を排除(同着時は合算)
    place_payouts = place_payouts.groupby(["race_id", "place_number"], as_index=False)["place_payout"].sum()
    place_payouts = place_payouts[["race_id", "place_number", "place_payout"]]

    n_before = len(df)
    df = df.merge(
        place_payouts,
        left_on=["race_id", "horse_number"],
        right_on=["race_id", "place_number"],
        how="left",
    )
    df["place_payout"] = df["place_payout"].fillna(0).astype(int)
    df = df.drop(columns=["place_number"], errors="ignore")
    if len(df) != n_before:
        logger.warning("複勝払戻結合で行数が変化", before=n_before, after=len(df))
        df = df.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    return df
