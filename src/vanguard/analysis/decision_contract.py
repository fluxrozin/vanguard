"""Decision 層の行スキーマ定数 (`layer1-decision-layer-spec.md` §2-§3 向け).

本番の買い判断は未配線。v0 データ結合は ``decision_dataset``、ベースライン学習スタブは
``decision_stub_train`` を参照。CSV ヘッダは本モジュールを正本とする。
"""

from __future__ import annotations

from typing import Literal

DecisionTimeAxis = Literal["pre_race", "pre_off", "post_race"]

# 行の一意性 (馬単位の意思決定を想定)
DECISION_ROW_KEYS: tuple[str, ...] = ("race_id", "horse_number")

# Layer1 から渡る勝率スコア (実 CSV は pred_proba / キャリブ列などと突合せて確定)
LAYER1_PROB_COLUMN_CANDIDATES: tuple[str, ...] = ("pred_proba", "pred_proba_calibrated")
LAYER1_PROB_PLACEHOLDER = "layer1_p_win"

# 発走前スナップのオッズ (時刻タグは別メタ列で表す想定。列名は契約確定後に置換)
PRE_RACE_ODDS_VALUE_COLUMN = "odds_pre_race"
PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN = "odds_snapshot_id"
# odds_anomaly.snapshot_minutes_before と同系。DB 未結合時は NaN
MINUTES_BEFORE_SNAPSHOT_COLUMN = "minutes_before_snapshot"

# --- 派生特徴量 (発走前に観測可能な列のみ。タイムトラベル §3 に抵触しない) ---
IMPLIED_PROB_PRE_RACE_COLUMN = "implied_prob_pre_race"
CONFIDENCE_GAP_COLUMN = "confidence_gap"
EXPECTED_VALUE_COLUMN = "expected_value"
N_RUNNERS_COLUMN = "n_runners"

# v0.1: Layer1 行のオッズ (学習特徴) と、発走前 `odds_pre_race` との対数差。Meta/Layer1 学習行列には入れない。
ODDS_LAYER1_BACKTEST_COLUMN = "odds_layer1_backtest"
LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN = "log_odds_layer1_over_pre_race_db"

# 確定後のみ定義される教師 (Decision 専用学習用。Layer1 学習行列には載せない)
LABEL_REALIZED_PROFIT_UNITS = "realized_profit_units"
LABEL_REALIZED_ROI = "realized_roi"


def decision_dataset_v0_column_order() -> list[str]:
    """Decision 学習 CSV の推奨列順 (プレースホルダ含む)."""
    return [
        *DECISION_ROW_KEYS,
        LAYER1_PROB_PLACEHOLDER,
        PRE_RACE_ODDS_VALUE_COLUMN,
        PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN,
        MINUTES_BEFORE_SNAPSHOT_COLUMN,
        IMPLIED_PROB_PRE_RACE_COLUMN,
        CONFIDENCE_GAP_COLUMN,
        EXPECTED_VALUE_COLUMN,
        N_RUNNERS_COLUMN,
        LABEL_REALIZED_PROFIT_UNITS,
        LABEL_REALIZED_ROI,
    ]


def decision_dataset_v0_1_column_order() -> list[str]:
    """v0 列 + Layer1 オッズの監査列 + 発走前オッズとの対数差 (ラベル直前)."""
    base = decision_dataset_v0_column_order()
    return [
        *base[:-2],
        ODDS_LAYER1_BACKTEST_COLUMN,
        LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
        *base[-2:],
    ]


# --- Doctrine P3: v0.2 列 (Portfolio / Zone 観測層。本番 Decision 配線は P5) ---
RANK_RATIO_COLUMN = "rank_ratio"
ZONE_LABEL_COLUMN = "zone_label"
IMPLIED_PROB_NORMALIZED_COLUMN = "implied_prob_normalized"
SIGNED_KL_COLUMN = "signed_kl"
KL_ZONE_MULTIPLIER_COLUMN = "kl_zone_multiplier"

# --- Doctrine P9: race-meta 列 (Decision READ 01/02。Layer1 入力禁止 — Plan §5.9.2) ---
PACE_SCENARIO_PROB_COLUMN_PREFIX = "pace_scenario_prob_"
PACE_CONTROLLER_STRENGTH_COLUMN = "pace_controller_strength"


def pace_scenario_prob_column(label: str) -> str:
    """5 値 pace_scenario 確率列名を返す (例: ``pace_scenario_prob_HIGH``)."""
    return f"{PACE_SCENARIO_PROB_COLUMN_PREFIX}{label}"


def decision_race_meta_column_order() -> list[str]:
    """race-meta 層から Decision 行へ broadcast する列 (Plan §5.9 Phase 2)."""
    from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS

    return [
        *[pace_scenario_prob_column(label) for label in PACE_SCENARIO_LABELS],
        PACE_CONTROLLER_STRENGTH_COLUMN,
    ]


def decision_dataset_v0_2_column_order() -> list[str]:
    """v0.1 列 + Zone Doctrine / signed KL 列 (Plan §5.3 / §5.5.2)."""
    base = decision_dataset_v0_1_column_order()
    insert_at = base.index(LABEL_REALIZED_PROFIT_UNITS)
    doctrine_cols = [
        RANK_RATIO_COLUMN,
        ZONE_LABEL_COLUMN,
        IMPLIED_PROB_NORMALIZED_COLUMN,
        SIGNED_KL_COLUMN,
        KL_ZONE_MULTIPLIER_COLUMN,
    ]
    return [*base[:insert_at], *doctrine_cols, *base[insert_at:]]


def decision_dataset_v0_2_race_meta_column_order() -> list[str]:
    """v0.2 列 + race-meta 列 (Plan §5.9 Phase 2 設計。P5 本番書き出し前)."""
    base = decision_dataset_v0_2_column_order()
    insert_at = base.index(LABEL_REALIZED_PROFIT_UNITS)
    return [*base[:insert_at], *decision_race_meta_column_order(), *base[insert_at:]]


def decision_pre_off_column_names() -> list[str]:
    """Pre-Off チャネル列 (Plan §5.11 / P8 Phase 8.D)."""
    return [BODY_WEIGHT_TODAY_Z_COLUMN, ODDS_FLOW_SIGNED_COLUMN]


def decision_dataset_v0_2_pre_off_column_order() -> list[str]:
    """v0.2 列 + Pre-Off 列 (Plan §5.11 / §5.8 Phase 8.D)."""
    base = decision_dataset_v0_2_column_order()
    insert_at = base.index(LABEL_REALIZED_PROFIT_UNITS)
    return [*base[:insert_at], *decision_pre_off_column_names(), *base[insert_at:]]


def decision_dataset_v0_2_race_meta_pre_off_column_order() -> list[str]:
    """v0.2 + race-meta + Pre-Off 列."""
    base = decision_dataset_v0_2_race_meta_column_order()
    insert_at = base.index(LABEL_REALIZED_PROFIT_UNITS)
    pre_off = decision_pre_off_column_names()
    without_pre_off = [c for c in base if c not in pre_off]
    insert_at = without_pre_off.index(LABEL_REALIZED_PROFIT_UNITS)
    return [*without_pre_off[:insert_at], *pre_off, *without_pre_off[insert_at:]]


# --- Doctrine P11: Pre-Off 入力契約 (Plan §5.11) ---
BODY_WEIGHT_Z_3RUNS_COLUMN = "body_weight_z_3runs"
BODY_WEIGHT_TODAY_Z_COLUMN = "body_weight_today_z"
ODDS_FLOW_SIGNED_COLUMN = "odds_flow_signed"
PADDOCK_NOTE_COLUMN = "paddock_note"

PRE_OFF_FEATURE_CONTRIBUTION_CAP = 0.20


class DecisionInputContract:
    """時間軸別入力の契約 (Vol.IV §06 / Plan §5.11)."""

    PRE_RACE_FEATURES: frozenset[str] = frozenset(
        {
            "calibrated_p",
            "pred_proba",
            "layer1_p_win",
            "shap_top_features",
            BODY_WEIGHT_Z_3RUNS_COLUMN,
            "jockey_change_direction",
            "workout_time_z",
            "workout_consistency_score",
            "distance_change_signed",
            "style_consistency",
            "rest_pattern",
            "prev_time_delta",
            "form_peak_index",
            RANK_RATIO_COLUMN,
            ZONE_LABEL_COLUMN,
            IMPLIED_PROB_NORMALIZED_COLUMN,
            SIGNED_KL_COLUMN,
            KL_ZONE_MULTIPLIER_COLUMN,
        }
    )
    PRE_OFF_FEATURES: frozenset[str] = frozenset(
        {
            BODY_WEIGHT_TODAY_Z_COLUMN,
            ODDS_FLOW_SIGNED_COLUMN,
            PADDOCK_NOTE_COLUMN,
        }
    )
    POST_RACE_FEATURES: frozenset[str] = frozenset(
        {
            "result_position",
            "post_final_position",
            "running_time",
            "passing_orders",
            "loss_reason_code",
            LABEL_REALIZED_PROFIT_UNITS,
            LABEL_REALIZED_ROI,
        }
    )

    @classmethod
    def assert_legal_input(cls, decision_time: DecisionTimeAxis, features: set[str]) -> None:
        """締切前の Decision 計算に post-race 列が混入していれば ``ValueError``."""
        if decision_time == "post_race":
            return
        post_race_hits = features & cls.POST_RACE_FEATURES
        if post_race_hits:
            msg = f"post-race 特徴量は {decision_time} では使用不可: {sorted(post_race_hits)}"
            raise ValueError(msg)
        if decision_time == "pre_race":
            pre_off_hits = features & cls.PRE_OFF_FEATURES
            if pre_off_hits:
                msg = f"pre-off 特徴量は pre_race では使用不可: {sorted(pre_off_hits)}"
                raise ValueError(msg)

    @classmethod
    def assert_pre_off_contribution_cap(cls, contributions: dict[str, float]) -> None:
        """Pre-Off 特徴量の Decision スコア寄与合計が上限を超えれば ``ValueError``."""
        total = sum(abs(contributions.get(name, 0.0)) for name in cls.PRE_OFF_FEATURES)
        if total > PRE_OFF_FEATURE_CONTRIBUTION_CAP + 1.0e-9:
            msg = f"pre-off 寄与合計 {total:.4f} が上限 {PRE_OFF_FEATURE_CONTRIBUTION_CAP} を超過"
            raise ValueError(msg)
