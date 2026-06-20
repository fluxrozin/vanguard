"""特徴量エンジニアリングモジュール.

バックテスト用 DataFrame からモデル学習に使用する特徴量を生成する。

リーク境界・前走の定義・列の三区分は `docs/spec/feature-selection-protocol.md` §11 を参照すること。

Phase 2.6: オッズ関連特徴量(市場情報 → 残差モデル)
Phase 2.7: 交互作用特徴量(騎手xコース、脚質xコース形態)
Phase 2.8: Target Encoding(騎手/調教師)
Phase 2.9: 条件マッチ拡張特徴量(馬場/距離/回り) + 血統 TE
Tier 2: 1-3 脚質分類 / 2-1 複数走トレンド / 2-2 クラス変動 /
        2-3 フィールド強度 / 2-4 コース物理特性
"""

from decimal import Decimal
from typing import cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.horse_course_nmf import HORSE_NMF_FEATURE_COLUMNS
from vanguard.analysis.horse_pagerank import HORSE_PAGERANK_FEATURE_COLUMNS
from vanguard.analysis.implicit_knowledge_features import (
    BODY_WEIGHT_Z_3RUNS_COLUMN,
    DISTANCE_CHANGE_SIGNED_COLUMN,
    FORM_PEAK_INDEX_COLUMN,
    JOCKEY_CHANGE_DIRECTION_COLUMN,
    PREV_TIME_DELTA_COLUMN,
    REST_PATTERN_COLUMN,
    STYLE_CONSISTENCY_COLUMN,
)
from vanguard.analysis.layer1_t6_market_features import Layer1T6MarketStage
from vanguard.analysis.loader_merged_column_sets import PREV_K_POSITION_PILOT_COLUMNS
from vanguard.analysis.prev_loss_features import PREV_LOSS_COUNT_COLUMNS, PREV_LOSS_ONE_HOT_COLUMNS
from vanguard.analysis.zone import append_rank_ratio_zone_columns

logger = structlog.get_logger()

# ---------------------------------------------------------------------------
# 特徴量カラム定義
# ---------------------------------------------------------------------------

# race_entry_stats 由来(リーク防止済み)
_HORSE_STATS_COLS = [
    "horse_win_rate",
    "horse_show_rate",
    "horse_total_starts",
    "horse_front_runner_prob",
    "horse_course_show_rate",
    "horse_course_starts",
    "horse_race_count",
]

_JOCKEY_COLS = [
    "jockey_career_win_rate",
    "jockey_career_starts",
    "jockey_year_win_rate",
    "jockey_year_starts",
    "jockey_course_win_rate",
    "jockey_course_starts",
]

_TRAINER_COLS = [
    "trainer_career_win_rate",
    "trainer_career_starts",
]

# 前走スカラー (prev_rank=1 マージ) + 当該レースの間隔
# - prev_* は v_horse_previous_races 由来
# - interval_days は対象行の race_entries.interval_days (ETL / derived: 前走確定日→当該レース日)。
#   prev_interval_days (前走側の間隔) は別列で、学習ホワイトリストには含めない。
_PREV_AND_INTERVAL_COLS = [
    "prev_position",
    "prev_last_3f",
    "prev_speed_nishida",
    "interval_days",
]

# P10 敗因タクソノミー (Plan §5.10) — ``include_prev_loss_block`` 時のみホワイトリストに追加
_PREV_LOSS_ONE_HOT_COLS = list(PREV_LOSS_ONE_HOT_COLUMNS)
_PREV_LOSS_COUNT_COLS = list(PREV_LOSS_COUNT_COLUMNS)

# P8 暗黙知 (Plan §5.8) — 列名は implicit_knowledge_features を正本とする

# データ観測可否 (未結合・全欠損と値 0 を区別するための弱い主効果)
_DATA_AVAILABILITY_FLAG_COLS = [
    "has_prev_scalar_features",
    "has_expanded_condition_stats",
]

# 前走 odds_anomaly JSON の数値パイロット (get_feature_columns には含めない。ablation 用)
_PREV_ODDS_ANOMALY_PILOT_COLS = [
    "prev_oa_overall_trend",
    "prev_oa_day_change",
    "prev_oa_popularity_shift",
    "prev_oa_snapshots_t6",
]

# レース条件
_RACE_CONDITION_COLS = [
    "distance",
    "starter_count",
    "bracket_number",
    "horse_number",
    "impost_weight",
]

# 馬の物理的特徴
_PHYSICAL_COLS = [
    "body_weight",
    "signed_weight_diff",
    "horse_age",
]

# 談話評価(競馬ブック スクレイピング由来、事前情報)
_DISCOURSE_COLS = [
    "extra_eval_vs_market",
    "extra_eval_x_odds_rank",
]

# Phase 3: race_comments_features 由来の構造化コメント特徴量
_STRUCTURED_COMMENT_COLS = [
    "sc_confidence",
    "sc_prev_excuse",
    "sc_prev_excuse_type_ord",
    "sc_improvement",
    "sc_fit_mention_ord",
    "sc_equipment_change",
    "sc_temperament_concern",
    "sc_rest_context_ord",
    "sc_gate_concern",
    "sc_health_concern",
    "sc_body_mention_ord",
    "ta_overall_score",
    "ta_fitness_trend_ord",
    "ta_intensity_ord",
    "ta_movement_score",
    "ta_workmate_result_ord",
    "ta_workmate_level_ord",
    "ta_response_ord",
    "ta_body_condition_ord",
    "ta_temperament_ord",
    "gap_confidence_vs_training",
]

# Phase 3: stable_comment 分離評価用(kb / nk 別)
_KB_STRUCTURED_COMMENT_COLS = [
    "kb_sc_confidence",
    "kb_sc_prev_excuse",
    "kb_sc_prev_excuse_type_ord",
    "kb_sc_improvement",
    "kb_sc_fit_mention_ord",
    "kb_sc_equipment_change",
    "kb_sc_temperament_concern",
    "kb_sc_rest_context_ord",
    "kb_sc_gate_concern",
    "kb_sc_health_concern",
    "kb_sc_body_mention_ord",
]

_NK_STRUCTURED_COMMENT_COLS = [
    "nk_sc_confidence",
    "nk_sc_prev_excuse",
    "nk_sc_prev_excuse_type_ord",
    "nk_sc_improvement",
    "nk_sc_fit_mention_ord",
    "nk_sc_equipment_change",
    "nk_sc_temperament_concern",
    "nk_sc_rest_context_ord",
    "nk_sc_gate_concern",
    "nk_sc_health_concern",
    "nk_sc_body_mention_ord",
]

# Phase 2.6: オッズ関連特徴量(市場情報を直接投入 → 残差学習)
_ODDS_COLS = [
    "log_odds",
    "popularity",
    "implied_prob",
    "odds_rank_ratio",
]

# Phase 2.7: 交互作用特徴量
_INTERACTION_COLS = [
    "jockey_course_edge",
    "front_runner_short_straight",
    "ability_vs_market",
]

# Phase 2.9: 条件マッチ拡張特徴量(race_entry_stats 330 カラムからの採掘)
# `load_expanded_stats` 結合で初めて現れる列 (これらが無いときは expanded=False とみなす)
_EXPANDED_STATS_MERGE_SOURCE_COLS: frozenset[str] = frozenset(
    {
        "horse_condition_show_rate",
        "horse_condition_starts",
        "horse_distance_show_rate",
        "horse_distance_starts",
        "horse_distance_win_rate",
        "horse_turn_show_rate",
        "horse_turn_starts",
    }
)

_EXPANDED_STATS_COLS = [
    *sorted(_EXPANDED_STATS_MERGE_SOURCE_COLS),
    "horse_total_prize_log",
    "condition_vs_overall",
    "distance_vs_overall",
    "turn_vs_overall",
]

# ---------------------------------------------------------------------------
# Tier 2: 追加特徴量(1-3 / 2-1 / 2-2 / 2-3 / 2-4)
# ---------------------------------------------------------------------------

# 1-3: 脚質分類(race_entry_stats の既存カラムから計算)
_RUNNING_STYLE_COLS = [
    "horse_stalker_prob",
    "horse_closer_prob",
]

# 2-1: 複数走トレンド特徴量
_MULTI_RACE_COLS = [
    "speed_trend_3r",
    "position_trend_3r",
    "last3f_trend_3r",
    "avg_speed_3r",
    "best_speed_5r",
    "consistency_3r",
]

# 2-2: クラス変動
_CLASS_COLS = [
    "class_change",
]

# 2-3: レース内展開予測 + フィールド強度
_FIELD_COLS = [
    "field_strength",
    "relative_ability",
    "pace_pressure",
    # 仮説 3: 浅い木でも拾いやすい明示相互作用 (市場列は使わない)
    "relative_ability_norm_field",
    "interval_x_relative_ability",
]

# 2-4: コース物理特性
_COURSE_PHYSICS_COLS = [
    "straight_distance_norm",
    "elevation_diff_norm",
    "rotation_direction_ord",
    "full_gate_norm",
]

# ---------------------------------------------------------------------------
# DM/TM マイニング予測 + 物理負荷比率
# ---------------------------------------------------------------------------

_MINING_COLS = [
    "dm_time_sec",
    "dm_time_zscore",
    "tm_score",
    "tm_score_zscore",
    "dm_time_error_range",
]

_BURDEN_COLS = [
    "burden_ratio",
    "weight_change_rate",
]

# Phase A: 条件適性 x サンプル信頼性 + 枠順展開クロス特徴量
_CROSS_COLS = [
    "condition_reliability",
    "distance_reliability",
    "front_inner_advantage",
    "pace_front_runner",
    "condition_x_confidence",
    "bracket_position_ratio",
]

# Phase B: 種牡馬 PiT(Point-in-Time)産駒成績特徴量
_SIRE_STATS_COLS = [
    "sire_win_rate",
    "sire_show_rate",
    "sire_starts_log",
    "sire_surface_win_rate",
    "sire_distance_cat_win_rate",
    "sire_surface_aptitude",
    "sire_distance_aptitude",
]

# Phase C: 合成特徴量(既存カラムの組み合わせから生成)
_SYNTHETIC_COLS = [
    "weather_ord",
    "running_style_ord",
    "market_consensus",
    "weight_per_distance",
    "odds_deviation",
]

# 全 Tier 2 カラムの統合
_TIER2_COLS = _RUNNING_STYLE_COLS + _MULTI_RACE_COLS + _CLASS_COLS + _FIELD_COLS + _COURSE_PHYSICS_COLS

# ---------------------------------------------------------------------------
# エンコーディングマップ
# ---------------------------------------------------------------------------

# 談話評価エンコードマップ(◉=3, ◎=2, ○=1, △=0)
_DISCOURSE_MAP: dict[str, int] = {
    "◉": 3,
    "◎": 2,
    "○": 1,
    "△": 0,
}

# netkeiba 厩舎評価(◎/○/△)の序数化
_NK_STABLE_EVAL_MAP: dict[str, int] = {
    "◎": 2,
    "○": 1,
    "△": 0,
}

# netkeiba 調教評価(A/B/C/D)の序数化
_NK_TRAINING_EVAL_MAP: dict[str, int] = {
    "A": 3,
    "B": 2,
    "C": 1,
    "D": 0,
}

# courses.rotation_direction: JV 外部補完。未設定は 0
_ROTATION_DIRECTION_ORD: dict[str, int] = {
    "Right": 1,
    "Left": 2,
    "Straight": 3,
}

_SC_PREV_EXCUSE_TYPE_ORD: dict[str, int] = {
    "pace": 1,
    "position": 2,
    "interference": 3,
    "surface": 4,
    "distance": 5,
    "start": 6,
    "condition": 7,
    "other": 8,
}

_SC_FIT_MENTION_ORD: dict[str, int] = {
    "none": 0,
    "negative": -1,
    "positive": 1,
}

_SC_REST_CONTEXT_ORD: dict[str, int] = {
    "none": 0,
    "fresh": 1,
    "second_start": 2,
    "short_interval": 3,
}

_SC_BODY_MENTION_ORD: dict[str, int] = {
    "none": 0,
    "negative": -1,
    "positive": 1,
}

_TA_FITNESS_TREND_ORD: dict[str, int] = {
    "declining": -1,
    "stable": 0,
    "improving": 1,
}

_TA_INTENSITY_ORD: dict[str, int] = {
    "light": 1,
    "moderate": 2,
    "heavy": 3,
}

_TA_WORKMATE_RESULT_ORD: dict[str, int] = {
    "behind": -1,
    "even": 0,
    "ahead": 1,
}

_TA_WORKMATE_LEVEL_ORD: dict[str, int] = {
    "inferior": -1,
    "equal": 0,
    "superior": 1,
}

_TA_RESPONSE_ORD: dict[str, int] = {
    "hard": -1,
    "moderate": 0,
    "light": 1,
}

_TA_BODY_CONDITION_ORD: dict[str, int] = {
    "heavy": -1,
    "normal": 0,
    "tightened": 1,
}

_TA_TEMPERAMENT_ORD: dict[str, int] = {
    "calm": 1,
    "normal": 0,
    "high": -1,
}

# グレードコード → 序数(昇順: L=新馬/未勝利 → A=G1)
_GRADE_ORD: dict[str | None, int] = {
    "L": 1,  # 新馬/未勝利
    "H": 2,  # 1勝クラス
    "G": 3,  # 2勝クラス
    "F": 4,  # 3勝クラス
    "E": 5,  # オープン
    "D": 6,  # リステッド / OP特別
    "C": 7,  # G3
    "B": 8,  # G2
    "A": 9,  # G1
}

# 天候コード → 序数
_WEATHER_ORD_MAP: dict[str, int] = {"1": 0, "2": 1, "3": 2, "4": 1}  # 晴=0, 曇/小雨=1, 雨=2

# 脚質タイプ → 序数(1=逃げ, 2=先行, 3=差し, 4=追込)
_RUNNING_STYLE_ORD_MAP: dict[str, int] = {"1": 0, "2": 1, "3": 2, "4": 3}

# 直線が短い競馬場(course_cd)
_SHORT_STRAIGHT_COURSES = {"02", "03", "07", "10"}  # 函館, 福島, 中京, 小倉

# Phase 2.8: Target Encoding 用カテゴリ ID(デフォルト: jockey/trainer のみ)
_TE_KEYS_BASE = ["jockey_cd", "trainer_cd"]
# Phase 2.9: 血統追加版
_TE_KEYS_EXPANDED = ["jockey_cd", "trainer_cd", "sire_cd", "dam_sire_cd"]

TARGET_ENCODING_KEYS = _TE_KEYS_BASE
"""Walk-Forward 内で Target Encoding する対象カラム."""

# Layer1 純粋レーン: 学習ホワイトリストから必ず外す市場・オッズ由来列
# (`include_odds=false` でも DataFrame 上は生成され得るが、Layer1 には載せない)。
# 本定数はコード側のフィルタ用の最小集合である。
# `configs/layer1_pure/banned_feature_columns.json` は Portfolio/Decision 層向けに
# より広い集合 (rank_ratio, signed_kl 等) を含む。意図的な差分であり tests が JSON 整合を検証する。
LAYER1_PURE_CODE_EXCLUDED_FEATURES: frozenset[str] = frozenset(
    {
        "log_odds",
        "popularity",
        "implied_prob",
        "odds_rank_ratio",
        "ability_vs_market",
        "extra_eval_vs_market",
        "extra_eval_x_odds_rank",
        "market_consensus",
        "odds_deviation",
    }
)


def get_feature_columns(
    *,
    include_odds: bool = False,
    expanded: bool = False,
    tier2: bool = False,
    include_structured_comment: bool = False,
    include_structured_comment_split: bool = False,
    include_mining: bool = False,
    include_burden: bool = True,
    include_cross: bool = False,
    include_sire_stats: bool = False,
    include_synthetic: bool = False,
    include_prev_k_pilot: bool = False,
    include_prev_scalar_block: bool = True,
    include_interval_days: bool = True,
    include_prev_position: bool = True,
    include_prev_last_3f: bool = True,
    include_prev_speed_nishida: bool = True,
    include_prev_loss_block: bool = False,
    include_prev_loss_pace: bool = False,
    include_prev_loss_normal: bool = False,
    include_prev_loss_position: bool = False,
    include_prev_loss_trouble: bool = False,
    include_prev_loss_track_bias: bool = False,
    include_prev_loss_condition: bool = False,
    include_prev_loss_counts: bool = False,
    include_body_weight_z_3runs: bool = False,
    include_jockey_change_direction: bool = False,
    include_distance_change_signed: bool = False,
    include_style_consistency: bool = False,
    include_rest_pattern: bool = False,
    include_prev_time_delta: bool = False,
    include_form_peak_index: bool = False,
    include_horse_pagerank: bool = False,
    include_horse_nmf: bool = False,
    layer1_pure: bool = False,
    layer1_t6_market_stage: Layer1T6MarketStage = "i2_0",
    include_odds_trajectory_t2_to_t6: bool = False,
) -> list[str]:
    """モデルに使用する特徴量カラム名を返す.

    Args:
        include_odds: True の場合、オッズ関連特徴量を含む。
        expanded: True の場合、条件マッチ拡張特徴量を含む
            (Phase 2.9 で逆効果と判明、デフォルト False)。
        tier2: True の場合、Tier 2 特徴量を含む
            (1-3 脚質 / 2-1 トレンド / 2-2 クラス / 2-3 フィールド / 2-4 コース)。
        include_structured_comment: True の場合、構造化コメント特徴量
            (race_comments_features 由来)を含む。
        include_structured_comment_split: True の場合、`kb_sc_*` / `nk_sc_*`
            分離特徴量を含む。
        include_mining: True の場合、DM/TM マイニング予測特徴量を含む。
        include_burden: True の場合、物理負荷比率特徴量を含む(3-seed 検証済み)。
        include_cross: True の場合、条件適性信頼性+枠順展開クロス特徴量を含む。
        include_sire_stats: True の場合、種牡馬 PiT 産駒成績特徴量を含む。
        include_synthetic: True の場合、合成特徴量(天候/脚質/市場コンセンサス等)を含む。
        include_prev_k_pilot: True の場合、`load_prev_k_position_pilot` 由来の
            `prev1_position`〜`prev5_position` と `prev_runs_available_5` を含む
            (本番既定は False。P4-5 ablation 用)。
        include_prev_scalar_block: False の場合、`_PREV_AND_INTERVAL_COLS` のうち
            **`interval_days` のみ**をホワイトリストに含め、`prev_position` /
            `prev_last_3f` / `prev_speed_nishida` を除外する (単列系 ablation 用。
            `include_previous_features=true` で DataFrame に列が載る前提)。
            このとき **`include_interval_days` は無視**され、常に `interval_days` のみが
            前走ブロック相当として残る。
        include_interval_days: `include_prev_scalar_block=True` のときのみ有効。
            False のとき **`interval_days` を除外**し、`prev_position` /
            `prev_last_3f` / `prev_speed_nishida` のみを含める (§8.1 系の逆方向 ablation)。
        include_prev_position / include_prev_last_3f / include_prev_speed_nishida:
            `include_prev_scalar_block=True` のときのみ有効。いずれかを False にすると
            当該列をホワイトリストから除外する (§8.1 の **1 列 ablation** 用。既定はすべて True)。
            `include_prev_scalar_block=False` のときは無視される。
        include_prev_loss_block: True のとき P10 敗因列をホワイトリストに追加する
            (下位フラグで 1 列ずつ ablation 可能。DataFrame 列は
            ``include_prev_loss_features=true`` で付与される前提)。
        include_prev_loss_pace / include_prev_loss_normal / include_prev_loss_position /
            include_prev_loss_trouble / include_prev_loss_track_bias /
            include_prev_loss_condition: ``include_prev_loss_block=True`` のときのみ有効。
        include_prev_loss_counts: True のとき ``loss_*_count_3runs`` 3 列を追加する。
        layer1_pure: True の場合、オッズ・インプライド・市場代理列を
            ホワイトリストから除外する (`layer1-decision-layer-spec.md` §4)。
        include_odds_trajectory_t2_to_t6: True の場合、T-30 契約の
            t2〜t6 オッズ軌道特徴をホワイトリストに追加する (Phase T T6 ablation)。
        include_horse_pagerank: True の場合、対戦ネットワーク PageRank 特徴
            (``horse_pagerank_raw`` / ``horse_pagerank_log1p``) を含む (EXP-AI-PR-01)。
        include_horse_nmf: True の場合、NMF コース適性特徴
            (``horse_nmf_course_aptitude``) を含む (EXP-AI-NMF-01)。

    Returns:
        特徴量カラム名のリスト。Target Encoding カラムは含まない
        (model.py で動的に追加される)。
    """
    if include_prev_scalar_block:
        prev_interval_cols = list(_PREV_AND_INTERVAL_COLS)
        if not include_interval_days:
            prev_interval_cols = [c for c in prev_interval_cols if c != "interval_days"]
        if not include_prev_position:
            prev_interval_cols = [c for c in prev_interval_cols if c != "prev_position"]
        if not include_prev_last_3f:
            prev_interval_cols = [c for c in prev_interval_cols if c != "prev_last_3f"]
        if not include_prev_speed_nishida:
            prev_interval_cols = [c for c in prev_interval_cols if c != "prev_speed_nishida"]
    else:
        prev_interval_cols = ["interval_days"]
    cols = (
        _HORSE_STATS_COLS
        + _JOCKEY_COLS
        + _TRAINER_COLS
        + prev_interval_cols
        + _DATA_AVAILABILITY_FLAG_COLS
        + _RACE_CONDITION_COLS
        + _PHYSICAL_COLS
        + _DISCOURSE_COLS
        + _INTERACTION_COLS
        + ["track_type", "track_condition_ord", "sex_encoded"]
    )
    if expanded:
        cols = cols + _EXPANDED_STATS_COLS
    if include_odds:
        cols = cols + _ODDS_COLS
    if tier2:
        cols = cols + _TIER2_COLS
    if include_structured_comment:
        cols = cols + _STRUCTURED_COMMENT_COLS
    if include_structured_comment_split:
        cols = cols + _KB_STRUCTURED_COMMENT_COLS + _NK_STRUCTURED_COMMENT_COLS
    if include_mining:
        cols = cols + _MINING_COLS
    if include_burden:
        cols = cols + _BURDEN_COLS
    if include_cross:
        cols = cols + _CROSS_COLS
    if include_sire_stats:
        cols = cols + _SIRE_STATS_COLS
    if include_synthetic:
        cols = cols + _SYNTHETIC_COLS
    if include_prev_k_pilot:
        cols = cols + list(PREV_K_POSITION_PILOT_COLUMNS)
    if include_prev_loss_block:
        flag_by_col = {
            "prev_loss_normal": include_prev_loss_normal,
            "prev_loss_pace": include_prev_loss_pace,
            "prev_loss_position": include_prev_loss_position,
            "prev_loss_trouble": include_prev_loss_trouble,
            "prev_loss_track_bias": include_prev_loss_track_bias,
            "prev_loss_condition": include_prev_loss_condition,
        }
        cols = cols + [c for c in _PREV_LOSS_ONE_HOT_COLS if flag_by_col.get(c, False)]
        if include_prev_loss_counts:
            cols = cols + _PREV_LOSS_COUNT_COLS
    if include_body_weight_z_3runs:
        cols = [*cols, BODY_WEIGHT_Z_3RUNS_COLUMN]
    if include_jockey_change_direction:
        cols = [*cols, JOCKEY_CHANGE_DIRECTION_COLUMN]
    if include_distance_change_signed:
        cols = [*cols, DISTANCE_CHANGE_SIGNED_COLUMN]
    if include_style_consistency:
        cols = [*cols, STYLE_CONSISTENCY_COLUMN]
    if include_rest_pattern:
        cols = [*cols, REST_PATTERN_COLUMN]
    if include_prev_time_delta:
        cols = [*cols, PREV_TIME_DELTA_COLUMN]
    if include_form_peak_index:
        cols = [*cols, FORM_PEAK_INDEX_COLUMN]
    if include_horse_pagerank:
        cols = cols + list(HORSE_PAGERANK_FEATURE_COLUMNS)
    if include_horse_nmf:
        cols = cols + list(HORSE_NMF_FEATURE_COLUMNS)
    if layer1_t6_market_stage != "i2_0":
        from vanguard.analysis.layer1_t6_market_features import extra_columns_for_stage

        cols = cols + list(extra_columns_for_stage(layer1_t6_market_stage))
    if include_odds_trajectory_t2_to_t6:
        from vanguard.analysis.odds_trajectory_features import ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS

        cols = cols + list(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS)
    if layer1_pure:
        cols = [c for c in cols if c not in LAYER1_PURE_CODE_EXCLUDED_FEATURES]
    return cols


def get_target_encoding_columns(*, expanded: bool = False) -> list[str]:
    """Target Encoding で生成されるカラム名を返す."""
    keys = _TE_KEYS_EXPANDED if expanded else _TE_KEYS_BASE
    return [f"te_{key}" for key in keys]


def get_target_encoding_keys(*, expanded: bool = False) -> list[str]:
    """Target Encoding する対象カラム名を返す."""
    return _TE_KEYS_EXPANDED if expanded else _TE_KEYS_BASE


def _extract_prev_odds_anomaly_row(raw: object) -> dict[str, float]:
    """prev_odds_anomaly 1 行分を数値パイロット列に変換する."""
    empty = {k: np.nan for k in _PREV_ODDS_ANOMALY_PILOT_COLS}
    if not isinstance(raw, dict):
        return empty
    d = cast(dict[str, object], raw)
    snaps = d.get("snapshots")
    t6 = np.nan
    if isinstance(snaps, dict):
        t6 = float(pd.to_numeric(cast(dict[str, object], snaps).get("t6"), errors="coerce"))
    return {
        "prev_oa_overall_trend": float(pd.to_numeric(d.get("overall_trend"), errors="coerce")),
        "prev_oa_day_change": float(pd.to_numeric(d.get("day_change"), errors="coerce")),
        "prev_oa_popularity_shift": float(pd.to_numeric(d.get("popularity_shift"), errors="coerce")),
        "prev_oa_snapshots_t6": t6,
    }


def _append_prev_odds_anomaly_pilot_features(out: pd.DataFrame) -> pd.DataFrame:
    """前走 odds_anomaly JSON の ablation 用数値列を付与する (get_feature_columns 対象外)."""
    if "prev_odds_anomaly" not in out.columns:
        return out
    extracted = [_extract_prev_odds_anomaly_row(v) for v in out["prev_odds_anomaly"].tolist()]
    pilot_df = pd.DataFrame(extracted, index=out.index, columns=_PREV_ODDS_ANOMALY_PILOT_COLS)
    return pd.concat([out, pilot_df], axis=1)


def _numeric_series_or_nan(df: pd.DataFrame, col: str) -> pd.Series:
    """列が無いときは NaN とし、完全結合の left-only 欠損と軽量 DataFrame 経路を揃える."""
    if col not in df.columns:
        return pd.Series(np.nan, index=df.index, dtype=float)
    return pd.to_numeric(df[col], errors="coerce")


def _bf_stage_normalize_through_structured(out: pd.DataFrame) -> pd.DataFrame:
    """Decimal 正規化・基本エンコード・評価序数・構造化コメント序数化."""
    # DB ドライバ由来で object 列に Decimal が混在することがあるため先に正規化する
    object_cols = out.select_dtypes(include=["object", "string"]).columns
    for col in object_cols:
        non_null = out[col].dropna()
        if non_null.empty:
            continue
        if non_null.head(32).map(lambda v: isinstance(v, Decimal)).any():
            out[col] = pd.to_numeric(out[col], errors="coerce")

    # --- 基本エンコード ---
    out["track_type"] = out["track_cd"].apply(_encode_track_type)
    out["track_condition_ord"] = out["track_condition_cd"].map({"1": 0, "2": 1, "3": 2, "4": 3}).fillna(0).astype(int)
    out["sex_encoded"] = out["horse_sex_cd"].map({"1": 0, "2": 1, "3": 2}).fillna(0).astype(int)

    # 評価系3項目(競馬ブック談話 / netkeiba厩舎評価 / netkeiba調教評価)
    if "discourse_evaluation" in out.columns:
        out["discourse_eval_ord"] = out["discourse_evaluation"].map(_DISCOURSE_MAP).fillna(1).astype(int)
    else:
        out["discourse_eval_ord"] = 1

    if "nk_stable_evaluation" in out.columns:
        out["nk_stable_eval_ord"] = out["nk_stable_evaluation"].map(_NK_STABLE_EVAL_MAP).fillna(1).astype(int)
    else:
        out["nk_stable_eval_ord"] = 1

    if "nk_training_evaluation" in out.columns:
        out["nk_training_eval_ord"] = out["nk_training_evaluation"].map(_NK_TRAINING_EVAL_MAP).fillna(1).astype(int)
    else:
        out["nk_training_eval_ord"] = 1

    # race_entries_extra 評価の合成指標(交互作用は odds/ability 作成後に計算)
    out["extra_eval_composite"] = (
        out["discourse_eval_ord"] * 0.4 + out["nk_stable_eval_ord"] * 0.3 + out["nk_training_eval_ord"] * 0.3
    )

    # --- Phase 3: 構造化コメント特徴量の序数化 ---
    if "sc_prev_excuse_type" in out.columns:
        out["sc_prev_excuse_type_ord"] = out["sc_prev_excuse_type"].map(_SC_PREV_EXCUSE_TYPE_ORD)
    if "sc_fit_mention" in out.columns:
        out["sc_fit_mention_ord"] = out["sc_fit_mention"].map(_SC_FIT_MENTION_ORD)
    if "sc_rest_context" in out.columns:
        out["sc_rest_context_ord"] = out["sc_rest_context"].map(_SC_REST_CONTEXT_ORD)
    if "sc_body_mention" in out.columns:
        out["sc_body_mention_ord"] = out["sc_body_mention"].map(_SC_BODY_MENTION_ORD)

    if "ta_fitness_trend" in out.columns:
        out["ta_fitness_trend_ord"] = out["ta_fitness_trend"].map(_TA_FITNESS_TREND_ORD)
    if "ta_intensity" in out.columns:
        out["ta_intensity_ord"] = out["ta_intensity"].map(_TA_INTENSITY_ORD)
    if "ta_workmate_result" in out.columns:
        out["ta_workmate_result_ord"] = out["ta_workmate_result"].map(_TA_WORKMATE_RESULT_ORD)
    if "ta_workmate_level" in out.columns:
        out["ta_workmate_level_ord"] = out["ta_workmate_level"].map(_TA_WORKMATE_LEVEL_ORD)
    if "ta_response" in out.columns:
        out["ta_response_ord"] = out["ta_response"].map(_TA_RESPONSE_ORD)
    if "ta_body_condition" in out.columns:
        out["ta_body_condition_ord"] = out["ta_body_condition"].map(_TA_BODY_CONDITION_ORD)
    if "ta_temperament" in out.columns:
        out["ta_temperament_ord"] = out["ta_temperament"].map(_TA_TEMPERAMENT_ORD)

    if "sc_confidence" in out.columns and "ta_overall_score" in out.columns:
        out["gap_confidence_vs_training"] = pd.to_numeric(out["sc_confidence"], errors="coerce") - pd.to_numeric(
            out["ta_overall_score"], errors="coerce"
        )

    for prefix in ("kb_sc", "nk_sc"):
        if f"{prefix}_prev_excuse_type" in out.columns:
            out[f"{prefix}_prev_excuse_type_ord"] = out[f"{prefix}_prev_excuse_type"].map(_SC_PREV_EXCUSE_TYPE_ORD)
        if f"{prefix}_fit_mention" in out.columns:
            out[f"{prefix}_fit_mention_ord"] = out[f"{prefix}_fit_mention"].map(_SC_FIT_MENTION_ORD)
        if f"{prefix}_rest_context" in out.columns:
            out[f"{prefix}_rest_context_ord"] = out[f"{prefix}_rest_context"].map(_SC_REST_CONTEXT_ORD)
        if f"{prefix}_body_mention" in out.columns:
            out[f"{prefix}_body_mention_ord"] = out[f"{prefix}_body_mention"].map(_SC_BODY_MENTION_ORD)

    return out


def _bf_stage_odds_through_tm_zscore(out: pd.DataFrame) -> pd.DataFrame:
    """オッズ系・Tier2・コース物理・DM/TM Z-score まで."""
    # --- Phase 2.6: オッズ関連特徴量 ---
    # DB 由来の Decimal 混在に備えて明示的に数値化する
    out["odds"] = pd.to_numeric(out["odds"], errors="coerce")
    odds_clipped = out["odds"].fillna(1.0).clip(lower=1.0)
    out["log_odds"] = np.log1p(odds_clipped)
    out["implied_prob"] = 1.0 / odds_clipped
    out["odds_rank_ratio"] = out.groupby("race_id")["odds"].rank(pct=True)
    if "popularity" in out.columns:
        out = append_rank_ratio_zone_columns(out)

    # --- Phase 2.7: 交互作用特徴量 ---
    out["jockey_course_edge"] = out["jockey_course_win_rate"] - out["jockey_career_win_rate"]
    is_short = out["course_cd"].isin(_SHORT_STRAIGHT_COURSES).astype(float)
    out["front_runner_short_straight"] = out["horse_front_runner_prob"] * is_short
    out["ability_vs_market"] = out["horse_show_rate"] - out["implied_prob"]
    out["extra_eval_vs_market"] = out["extra_eval_composite"] * out["ability_vs_market"]
    out["extra_eval_x_odds_rank"] = out["extra_eval_composite"] * out["odds_rank_ratio"]

    # --- Phase 2.9: 条件マッチ拡張特徴量 ---
    # 賞金の対数変換(分布のスケール調整)
    if "horse_total_prize" in out.columns:
        out["horse_total_prize_log"] = np.log1p(out["horse_total_prize"].fillna(0).clip(lower=0))
    else:
        out["horse_total_prize_log"] = 0.0

    # 条件別成績 vs 通算成績の差分(条件適性シグナル)
    hsr = pd.to_numeric(out["horse_show_rate"], errors="coerce")
    out["condition_vs_overall"] = _numeric_series_or_nan(out, "horse_condition_show_rate") - hsr
    out["distance_vs_overall"] = _numeric_series_or_nan(out, "horse_distance_show_rate") - hsr
    out["turn_vs_overall"] = _numeric_series_or_nan(out, "horse_turn_show_rate") - hsr

    # --- Tier 2: 1-3 脚質分類 ---
    race_count = pd.to_numeric(out["horse_race_count"], errors="coerce").clip(lower=1)
    stalk = _numeric_series_or_nan(out, "horse_running_style_stalker")
    closer = _numeric_series_or_nan(out, "horse_running_style_closer")
    out["horse_stalker_prob"] = stalk / race_count
    out["horse_closer_prob"] = closer / race_count

    # --- Tier 2: 2-1 複数走トレンド特徴量 ---
    # data_loader で結合済み。NaN はそのまま(LightGBM が処理)
    for col in _MULTI_RACE_COLS:
        if col not in out.columns:
            out[col] = np.nan

    # --- Tier 2: 2-2 クラス変動 ---
    out["grade_ord"] = out["grade_cd"].map(_GRADE_ORD).fillna(0).astype(int)
    out["prev_grade_ord"] = out.get("prev_grade_cd", pd.Series(dtype=object)).map(_GRADE_ORD).fillna(0).astype(int)
    out["class_change"] = out["grade_ord"] - out["prev_grade_ord"]

    # --- Tier 2: 2-3 フィールド強度 + 展開予測 ---
    race_agg = out.groupby("race_id").agg(
        _field_strength=("horse_win_rate", "mean"),
        _n_front_runners=("horse_front_runner_prob", "sum"),
    )
    out = out.merge(race_agg, on="race_id", how="left")
    out["field_strength"] = out["_field_strength"]
    out["relative_ability"] = out["horse_win_rate"] - out["field_strength"]
    out["pace_pressure"] = out["_n_front_runners"] / out["starter_count"].clip(lower=1)
    out = out.drop(columns=["_field_strength", "_n_front_runners"])

    fs = pd.to_numeric(out["field_strength"], errors="coerce")
    ra = pd.to_numeric(out["relative_ability"], errors="coerce")
    denom = 1.0 + fs.clip(lower=0)
    out["relative_ability_norm_field"] = ra / denom
    interval = _numeric_series_or_nan(out, "interval_days")
    out["interval_x_relative_ability"] = np.log1p(interval.clip(lower=0)) * ra

    # --- Tier 2: 2-4 コース物理特性 ---
    # data_loader で courses テーブルから結合済み。正規化する。
    if "straight_distance" in out.columns:
        out["straight_distance_norm"] = out["straight_distance"].fillna(0) / 400.0
    else:
        out["straight_distance_norm"] = 0.0
    if "elevation_diff" in out.columns:
        out["elevation_diff_norm"] = out["elevation_diff"].fillna(0) / 3.0
    else:
        out["elevation_diff_norm"] = 0.0
    if "rotation_direction" in out.columns:
        out["rotation_direction_ord"] = out["rotation_direction"].map(_ROTATION_DIRECTION_ORD).fillna(0).astype(float)
    else:
        out["rotation_direction_ord"] = 0.0
    if "full_gate" in out.columns:
        fg = pd.to_numeric(out["full_gate"], errors="coerce").clip(lower=0, upper=18)
        out["full_gate_norm"] = fg.fillna(0) / 18.0
    else:
        out["full_gate_norm"] = 0.0

    # --- DM/TM マイニング予測のレース内 Z-score ---
    if "dm_time_sec" in out.columns:
        dm_stats = out.groupby("race_id")["dm_time_sec"].agg(["mean", "std"])
        dm_stats.columns = ["_dm_mean", "_dm_std"]
        out = out.merge(dm_stats, on="race_id", how="left")
        dm_std_safe = out["_dm_std"].replace(0, np.nan)
        out["dm_time_zscore"] = (out["dm_time_sec"] - out["_dm_mean"]) / dm_std_safe
        out["dm_time_error_range"] = _numeric_series_or_nan(out, "dm_error_plus_sec") + _numeric_series_or_nan(
            out, "dm_error_minus_sec"
        )
        out = out.drop(columns=["_dm_mean", "_dm_std", "dm_error_plus_sec", "dm_error_minus_sec"], errors="ignore")
    else:
        out["dm_time_zscore"] = np.nan
        out["dm_time_error_range"] = np.nan

    if "tm_score" in out.columns:
        tm_stats = out.groupby("race_id")["tm_score"].agg(["mean", "std"])
        tm_stats.columns = ["_tm_mean", "_tm_std"]
        out = out.merge(tm_stats, on="race_id", how="left")
        tm_std_safe = out["_tm_std"].replace(0, np.nan)
        out["tm_score_zscore"] = (out["tm_score"] - out["_tm_mean"]) / tm_std_safe
        out = out.drop(columns=["_tm_mean", "_tm_std"])
    else:
        out["tm_score_zscore"] = np.nan

    return out


def _bf_stage_burden_cross_synthetic_sire(out: pd.DataFrame) -> pd.DataFrame:
    """物理負荷・Phase A/C クロス・種牡馬 PiT 特徴量."""
    # --- 物理負荷比率 ---
    bw = pd.to_numeric(out.get("body_weight", pd.Series(dtype=float)), errors="coerce")
    bw_valid = bw.where((bw > 0) & (bw < 999))
    iw = pd.to_numeric(out.get("impost_weight", pd.Series(dtype=float)), errors="coerce")
    out["burden_ratio"] = iw / bw_valid

    bw_prev = bw_valid - pd.to_numeric(out.get("signed_weight_diff", 0), errors="coerce")
    bw_prev_safe = bw_prev.where(bw_prev > 0)
    out["weight_change_rate"] = pd.to_numeric(out.get("signed_weight_diff", 0), errors="coerce") / bw_prev_safe

    # --- Phase A: 条件適性信頼性 + 枠順展開クロス特徴量 ---
    _nan_series = pd.Series(np.nan, index=out.index, dtype=float)
    cond_rate = out["horse_condition_show_rate"] if "horse_condition_show_rate" in out.columns else _nan_series
    cond_rate = pd.to_numeric(cond_rate, errors="coerce")
    cond_starts = out["horse_condition_starts"] if "horse_condition_starts" in out.columns else _nan_series
    cond_starts = pd.to_numeric(cond_starts, errors="coerce")
    out["condition_reliability"] = cond_rate * cond_starts.clip(upper=10) / 10.0

    dist_rate = out["horse_distance_show_rate"] if "horse_distance_show_rate" in out.columns else _nan_series
    dist_rate = pd.to_numeric(dist_rate, errors="coerce")
    dist_starts = out["horse_distance_starts"] if "horse_distance_starts" in out.columns else _nan_series
    dist_starts = pd.to_numeric(dist_starts, errors="coerce")
    out["distance_reliability"] = dist_rate * dist_starts.clip(upper=10) / 10.0

    starters_safe = out["starter_count"].clip(lower=1)
    out["front_inner_advantage"] = out["horse_front_runner_prob"] * (1.0 - out["bracket_number"] / starters_safe)
    out["pace_front_runner"] = out["pace_pressure"] * out["horse_front_runner_prob"]

    sc_conf = pd.to_numeric(out.get("sc_confidence", pd.Series(np.nan, index=out.index)), errors="coerce")
    out["condition_x_confidence"] = cond_rate * sc_conf.fillna(0) / 5.0

    out["bracket_position_ratio"] = out["bracket_number"] / starters_safe

    # --- Phase C: 合成特徴量 ---
    if "weather_cd" in out.columns:
        out["weather_ord"] = out["weather_cd"].map(_WEATHER_ORD_MAP).fillna(0).astype(int)
    else:
        out["weather_ord"] = 0

    if "running_style_type" in out.columns:
        out["running_style_ord"] = out["running_style_type"].map(_RUNNING_STYLE_ORD_MAP).fillna(0).astype(int)
    else:
        out["running_style_ord"] = 0

    race_odds_std = out.groupby("race_id")["implied_prob"].std()
    race_odds_std.name = "market_consensus"
    out = out.merge(race_odds_std, on="race_id", how="left")

    race_log_odds_mean = out.groupby("race_id")["log_odds"].mean()
    race_log_odds_mean.name = "_race_log_odds_mean"
    out = out.merge(race_log_odds_mean, on="race_id", how="left")
    out["odds_deviation"] = out["log_odds"] - out["_race_log_odds_mean"]
    out = out.drop(columns=["_race_log_odds_mean"])

    dist_safe = out["distance"].clip(lower=100)
    out["weight_per_distance"] = pd.to_numeric(out["impost_weight"], errors="coerce") / dist_safe * 1000

    # --- Phase B: 種牡馬 PiT 産駒成績特徴量 ---
    if "cum_starts" in out.columns:
        cum_starts = pd.to_numeric(out["cum_starts"], errors="coerce")
        cum_starts_safe = cum_starts.clip(lower=1)

        out["sire_win_rate"] = pd.to_numeric(out["cum_wins"], errors="coerce") / cum_starts_safe
        out["sire_show_rate"] = pd.to_numeric(out["cum_shows"], errors="coerce") / cum_starts_safe
        out["sire_starts_log"] = np.log1p(cum_starts.fillna(0))

        track_cd_int = pd.to_numeric(out.get("track_cd", pd.Series(dtype=str)), errors="coerce").fillna(0)
        is_turf = track_cd_int < 30
        is_dirt = track_cd_int >= 50

        turf_starts = pd.to_numeric(out["cum_turf_starts"], errors="coerce").clip(lower=1)
        turf_wr = pd.to_numeric(out["cum_turf_wins"], errors="coerce") / turf_starts
        dirt_starts = pd.to_numeric(out["cum_dirt_starts"], errors="coerce").clip(lower=1)
        dirt_wr = pd.to_numeric(out["cum_dirt_wins"], errors="coerce") / dirt_starts
        out["sire_surface_win_rate"] = np.where(is_turf, turf_wr, np.where(is_dirt, dirt_wr, out["sire_win_rate"]))

        dist = pd.to_numeric(out.get("distance", pd.Series(dtype=float)), errors="coerce").fillna(0)
        sprint_wr = pd.to_numeric(out["cum_sprint_wins"], errors="coerce") / pd.to_numeric(
            out["cum_sprint_starts"], errors="coerce"
        ).clip(lower=1)
        mile_wr = pd.to_numeric(out["cum_mile_wins"], errors="coerce") / pd.to_numeric(
            out["cum_mile_starts"], errors="coerce"
        ).clip(lower=1)
        middle_wr = pd.to_numeric(out["cum_middle_wins"], errors="coerce") / pd.to_numeric(
            out["cum_middle_starts"], errors="coerce"
        ).clip(lower=1)
        long_wr = pd.to_numeric(out["cum_long_wins"], errors="coerce") / pd.to_numeric(
            out["cum_long_starts"], errors="coerce"
        ).clip(lower=1)
        out["sire_distance_cat_win_rate"] = np.select(
            [dist < 1400, (dist >= 1400) & (dist < 1800), (dist >= 1800) & (dist < 2200), dist >= 2200],
            [sprint_wr, mile_wr, middle_wr, long_wr],
            default=out["sire_win_rate"],
        )

        out["sire_surface_aptitude"] = out["sire_surface_win_rate"] - out["sire_win_rate"]
        out["sire_distance_aptitude"] = out["sire_distance_cat_win_rate"] - out["sire_win_rate"]
    else:
        for col in _SIRE_STATS_COLS:
            out[col] = np.nan

    return out


def _bf_stage_flags_targets_validate(out: pd.DataFrame, *, layer1_pure: bool = False) -> pd.DataFrame:
    """観測フラグ・ターゲット・パイロット特徴・列検証と数値化.

    ``layer1_pure=True`` のときは ``get_feature_columns(layer1_pure=True)`` で検証し、
    中間生成のみの市場代理列 (``market_consensus`` 等) を欠損警告の対象から外す。
    """
    # --- データ観測可否フラグ (仮説 1: 前走スカラー・拡張条件統計の有無を明示) ---
    prev_pos = _numeric_series_or_nan(out, "prev_position")
    out["has_prev_scalar_features"] = prev_pos.notna().astype(np.float64)
    if "horse_condition_show_rate" in out.columns:
        out["has_expanded_condition_stats"] = (
            pd.to_numeric(out["horse_condition_show_rate"], errors="coerce").notna().astype(np.float64)
        )
    else:
        out["has_expanded_condition_stats"] = 0.0

    # --- ターゲット変数 ---
    # 直前まで列代入が多く DataFrame が断片化しているため、concat で一括結合し PerformanceWarning を避ける
    _pos = out["post_final_position"]
    _targets = pd.DataFrame(
        {
            "target_win": (_pos == 1).astype(int),
            "target_show": (_pos <= 3).astype(int),
        },
        index=out.index,
    )
    out = pd.concat([out, _targets], axis=1)

    out = _append_prev_odds_anomaly_pilot_features(out)

    # --- バリデーション ---
    # 実際に列が存在するオプションに合わせて期待集合を絞り、TOML の include_expanded=false 等で
    # 不要な「欠損特徴」警告を出さない。
    has_structured_comment = ("sc_confidence" in out.columns) or ("ta_overall_score" in out.columns)
    has_structured_comment_split = ("kb_sc_confidence" in out.columns) or ("nk_sc_confidence" in out.columns)
    has_mining = "dm_time_sec" in out.columns
    has_burden = "burden_ratio" in out.columns
    has_sire = "cum_starts" in out.columns
    expanded = any(c in out.columns for c in _EXPANDED_STATS_MERGE_SOURCE_COLS)
    tier2 = any(c in out.columns for c in _TIER2_COLS)
    include_cross = any(c in out.columns for c in _CROSS_COLS)
    include_synthetic = "weather_ord" in out.columns
    include_odds = "odds" in out.columns
    include_prev_k_pilot = "prev1_position" in out.columns
    include_horse_pagerank = HORSE_PAGERANK_FEATURE_COLUMNS[0] in out.columns
    include_horse_nmf = HORSE_NMF_FEATURE_COLUMNS[0] in out.columns
    feature_cols = get_feature_columns(
        expanded=expanded,
        include_odds=include_odds,
        tier2=tier2,
        include_structured_comment=has_structured_comment,
        include_structured_comment_split=has_structured_comment_split,
        include_mining=has_mining,
        include_cross=include_cross,
        include_burden=has_burden,
        include_sire_stats=has_sire,
        include_synthetic=include_synthetic,
        include_prev_k_pilot=include_prev_k_pilot,
        include_horse_pagerank=include_horse_pagerank,
        include_horse_nmf=include_horse_nmf,
        layer1_pure=layer1_pure,
    )
    present = [c for c in feature_cols if c in out.columns]
    missing = [c for c in feature_cols if c not in out.columns]

    if missing:
        logger.warning("欠損特徴量", missing=missing)

    for col in present:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    n_rows = len(out)
    n_features = len(present)
    null_rate = out[present].isna().sum().sum() / (n_rows * n_features) if n_features > 0 else 0

    logger.info(
        "特徴量生成完了",
        n_features=n_features,
        n_rows=n_rows,
        null_rate=f"{null_rate:.1%}",
    )

    return out


def build_features(
    df: pd.DataFrame,
    *,
    layer1_t6_market_stage: Layer1T6MarketStage = "i2_0",
    layer1_pure: bool = False,
    include_horse_pagerank: bool = False,
    include_horse_nmf: bool = False,
) -> pd.DataFrame:
    """バックテスト DataFrame からモデル用の特徴量を生成する.

    Args:
        df: build_backtest_dataframe() の出力。
        layer1_t6_market_stage: Phase I2 t6 market 拡張 stage (i2_0〜i2_4)。
        layer1_pure: True のとき列検証を Layer1 純粋レーンのホワイトリストに合わせる。
        include_horse_pagerank: True のとき as-of PageRank 特徴を付与する (EXP-AI-PR-01)。
        include_horse_nmf: True のとき as-of NMF コース適性特徴を付与する (EXP-AI-NMF-01)。

    Returns:
        特徴量が追加された DataFrame(元の df は変更しない)。
    """
    from vanguard.analysis.horse_course_nmf import attach_horse_nmf_features
    from vanguard.analysis.horse_pagerank import attach_horse_pagerank_features
    from vanguard.analysis.layer1_t6_market_features import append_layer1_t6_market_features_by_stage

    out = df.copy()
    out = _bf_stage_normalize_through_structured(out)
    out = _bf_stage_odds_through_tm_zscore(out)
    out = append_layer1_t6_market_features_by_stage(out, stage=layer1_t6_market_stage)
    out = _bf_stage_burden_cross_synthetic_sire(out)
    if include_horse_pagerank:
        out = attach_horse_pagerank_features(out, out)
    if include_horse_nmf:
        out = attach_horse_nmf_features(out, out)
    out = _bf_stage_flags_targets_validate(out, layer1_pure=layer1_pure)
    return out


def compute_target_encoding(
    train_df: pd.DataFrame,
    apply_df: pd.DataFrame,
    target_col: str = "target_win",
    smoothing: float = 20.0,
) -> pd.DataFrame:
    """Target Encoding を学習データから計算し、適用データに付与する.

    リーク防止: train_df の統計のみを使い、apply_df に適用する。
    スムージング: カテゴリの件数が少ない場合は全体平均に近づける。

    te_value = (n * category_mean + smoothing * global_mean) / (n + smoothing)

    Args:
        train_df: 学習用 DataFrame(target_col を含む)。
        apply_df: 適用先 DataFrame(target_col は不要)。
        target_col: ターゲットカラム名。
        smoothing: スムージング係数。大きいほど全体平均に近づく。

    Returns:
        te_ カラムが追加された apply_df のコピー。
    """
    keys = get_target_encoding_keys(expanded=False)
    result = apply_df.copy()
    global_mean = train_df[target_col].mean()

    for key in keys:
        col_name = f"te_{key}"
        if key not in train_df.columns:
            result[col_name] = global_mean
            continue

        stats = train_df.groupby(key)[target_col].agg(["mean", "count"])
        te_map = (stats["count"] * stats["mean"] + smoothing * global_mean) / (stats["count"] + smoothing)
        result[col_name] = result[key].map(te_map).fillna(global_mean)

    return result


def extract_target_encoding_maps(
    train_df: pd.DataFrame,
    target_col: str = "target_win",
    smoothing: float = 20.0,
) -> tuple[dict[str, pd.Series], float]:
    """学習データから Target Encoding マッピングを抽出する (推論時に再利用するため).

    Returns:
        (カテゴリキー → スムージング済みマッピング の辞書, 全体平均) のタプル。
    """
    keys = get_target_encoding_keys(expanded=False)
    global_mean = float(train_df[target_col].mean())
    maps: dict[str, pd.Series] = {}
    for key in keys:
        if key not in train_df.columns:
            continue
        stats = train_df.groupby(key)[target_col].agg(["mean", "count"])
        te_map = (stats["count"] * stats["mean"] + smoothing * global_mean) / (stats["count"] + smoothing)
        maps[key] = te_map
    return maps, global_mean


def _encode_track_type(track_cd: str) -> int:
    """track_cd を数値に変換する."""
    try:
        val = int(track_cd)
    except (ValueError, TypeError):
        return 0
    if val < 30:
        return 0  # 芝
    if val < 50:
        return 2  # 障害
    return 1  # ダート
