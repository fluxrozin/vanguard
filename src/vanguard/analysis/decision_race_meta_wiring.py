"""Decision 層への race-meta 配線 (Plan §5.9 Phase 2 / P5 本番配線前).

per-horse Layer1 入力には race-meta 出力を混入しない。本モジュールは Decision 行への
JOIN と DECISION READ 01/02 の delta 計算を担う。
"""

from __future__ import annotations

from pathlib import Path
from typing import TypedDict

from vanguard.analysis.decision_contract import (
    PACE_CONTROLLER_STRENGTH_COLUMN,
    pace_scenario_prob_column,
)
from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS, RaceMetaPrediction, predict_race_meta

# DECISION READ 01: 差し x ハイペース — Plan §5.9.3
DECISION_READ_01_PACE_LABEL = "HIGH"
DECISION_READ_01_PACE_THRESHOLD = 0.50
DECISION_READ_01_SCORE_BOOST = 0.04

# DECISION READ 02: 逃げ独走 x 超スロー — Plan §5.9.3
DECISION_READ_02_CONTROLLER_THRESHOLD = 0.80
DECISION_READ_02_PACE_LABEL = "SUPER_SLOW"
DECISION_READ_02_PACE_THRESHOLD = 0.30
DECISION_READ_02_SCORE_PENALTY = -0.05


class DecisionRaceMetaColumns(TypedDict):
    """Decision v0.2 行に付与する race-meta 列 (per-horse 行へ race 単位値を broadcast)."""

    pace_scenario_prob_SUPER_HIGH: float
    pace_scenario_prob_HIGH: float
    pace_scenario_prob_MIDDLE: float
    pace_scenario_prob_SLOW: float
    pace_scenario_prob_SUPER_SLOW: float
    pace_controller_strength: float


def race_meta_prediction_to_decision_columns(prediction: RaceMetaPrediction) -> DecisionRaceMetaColumns:
    """``predict_race_meta`` 出力を Decision CSV 列 dict に変換する."""
    probs = prediction["pace_scenario_prob"]
    return DecisionRaceMetaColumns(
        pace_scenario_prob_SUPER_HIGH=probs["SUPER_HIGH"],
        pace_scenario_prob_HIGH=probs["HIGH"],
        pace_scenario_prob_MIDDLE=probs["MIDDLE"],
        pace_scenario_prob_SLOW=probs["SLOW"],
        pace_scenario_prob_SUPER_SLOW=probs["SUPER_SLOW"],
        pace_controller_strength=prediction["pace_controller_strength"],
    )


def flatten_race_meta_for_decision_row(
    race_features: dict[str, object],
    *,
    model_dir: Path | None = None,
) -> DecisionRaceMetaColumns:
    """レース特徴量から race-meta 予測を取得し Decision 列 dict を返す.

    Phase 2 では ``predict_race_meta`` → 行 broadcast。P5 本番では学習済みモデル接続後に
    ``decision_dataset`` ビルダから呼び出す。
    """
    prediction = predict_race_meta(race_features, model_dir=model_dir)
    return race_meta_prediction_to_decision_columns(prediction)


def compute_decision_read_01_delta(
    *,
    style_pred: str,
    pace_scenario_prob_high: float,
) -> float:
    """DECISION READ 01 のスコア加算 (差し x ハイペース)."""
    if style_pred == "差し" and pace_scenario_prob_high > DECISION_READ_01_PACE_THRESHOLD:
        return DECISION_READ_01_SCORE_BOOST
    return 0.0


def compute_decision_read_02_delta(
    *,
    pace_controller_strength: float,
    pace_scenario_prob_super_slow: float,
) -> float:
    """DECISION READ 02 のスコア減算 (逃げ独走リスク)."""
    if (
        pace_controller_strength > DECISION_READ_02_CONTROLLER_THRESHOLD
        and pace_scenario_prob_super_slow > DECISION_READ_02_PACE_THRESHOLD
    ):
        return DECISION_READ_02_SCORE_PENALTY
    return 0.0


def decision_race_meta_column_names() -> list[str]:
    """Decision v0.2 に追加する race-meta 列名 (順序固定)."""
    prob_cols = [pace_scenario_prob_column(label) for label in PACE_SCENARIO_LABELS]
    return [*prob_cols, PACE_CONTROLLER_STRENGTH_COLUMN]
