"""Decision 行スキーマ定数."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    DECISION_ROW_KEYS,
    LABEL_REALIZED_PROFIT_UNITS,
    ODDS_FLOW_SIGNED_COLUMN,
    PACE_CONTROLLER_STRENGTH_COLUMN,
    PACE_SCENARIO_PROB_COLUMN_PREFIX,
    DecisionInputContract,
    decision_dataset_v0_2_column_order,
    decision_dataset_v0_2_race_meta_column_order,
    decision_race_meta_column_order,
    pace_scenario_prob_column,
)
from vanguard.analysis.decision_race_meta_wiring import (
    compute_decision_read_01_delta,
    compute_decision_read_02_delta,
    flatten_race_meta_for_decision_row,
    race_meta_prediction_to_decision_columns,
)
from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS


def test_decision_row_keys() -> None:
    assert "race_id" in DECISION_ROW_KEYS
    assert "horse_number" in DECISION_ROW_KEYS


def test_decision_dataset_v0_column_order_unique() -> None:
    cols = decision_dataset_v0_2_column_order()
    assert len(cols) == len(set(cols))


def test_decision_race_meta_column_order() -> None:
    """race-meta 列が 5 値 prob + controller strength を含むこと."""
    cols = decision_race_meta_column_order()
    assert len(cols) == len(PACE_SCENARIO_LABELS) + 1
    assert PACE_CONTROLLER_STRENGTH_COLUMN in cols
    for label in PACE_SCENARIO_LABELS:
        assert pace_scenario_prob_column(label) in cols


def test_decision_dataset_v0_2_race_meta_extends_v0_2() -> None:
    """v0.2 race-meta 拡張列順が v0.2 を包含し重複しないこと."""
    base = decision_dataset_v0_2_column_order()
    extended = decision_dataset_v0_2_race_meta_column_order()
    assert len(extended) == len(set(extended))
    assert len(extended) > len(base)
    for col in base:
        assert col in extended


def test_race_meta_prediction_to_decision_columns() -> None:
    """predict_race_meta 出力が Decision 列 dict に変換できること."""
    from vanguard.analysis.race_meta import predict_race_meta

    pred = predict_race_meta({"n_horses": 12, "starter_count": 12}, use_cached_models=False)
    cols = race_meta_prediction_to_decision_columns(pred)
    assert cols["pace_scenario_prob_MIDDLE"] == pred["pace_scenario_prob"]["MIDDLE"]
    assert cols[PACE_CONTROLLER_STRENGTH_COLUMN] == pred["pace_controller_strength"]


def test_flatten_race_meta_for_decision_row() -> None:
    """レース特徴量から Decision race-meta 列が取得できること."""
    cols = flatten_race_meta_for_decision_row({"n_horses": 8, "starter_count": 8}, model_dir=Path("/nonexistent"))
    assert all(
        col.startswith(PACE_SCENARIO_PROB_COLUMN_PREFIX) or col == PACE_CONTROLLER_STRENGTH_COLUMN for col in cols
    )


def test_decision_read_01_delta() -> None:
    """DECISION READ 01: 差し x ハイペースで加点."""
    assert compute_decision_read_01_delta(style_pred="差し", pace_scenario_prob_high=0.55) > 0
    assert compute_decision_read_01_delta(style_pred="逃げ", pace_scenario_prob_high=0.55) == 0


def test_decision_read_02_delta() -> None:
    """DECISION READ 02: 逃げ独走リスクで減点."""
    assert (
        compute_decision_read_02_delta(
            pace_controller_strength=0.85,
            pace_scenario_prob_super_slow=0.35,
        )
        < 0
    )
    assert compute_decision_read_02_delta(pace_controller_strength=0.5, pace_scenario_prob_super_slow=0.35) == 0


def test_decision_input_contract_rejects_post_race_features() -> None:
    with pytest.raises(ValueError, match="post-race"):
        DecisionInputContract.assert_legal_input(
            "pre_race",
            {LABEL_REALIZED_PROFIT_UNITS, "pred_proba"},
        )


def test_decision_input_contract_rejects_pre_off_in_pre_race() -> None:
    with pytest.raises(ValueError, match="pre-off"):
        DecisionInputContract.assert_legal_input(
            "pre_race",
            {BODY_WEIGHT_TODAY_Z_COLUMN, "pred_proba"},
        )


def test_decision_input_contract_allows_pre_off_features() -> None:
    DecisionInputContract.assert_legal_input(
        "pre_off",
        {ODDS_FLOW_SIGNED_COLUMN, "pred_proba"},
    )


def test_decision_input_contract_pre_off_contribution_cap() -> None:
    DecisionInputContract.assert_pre_off_contribution_cap({ODDS_FLOW_SIGNED_COLUMN: 0.10})
    with pytest.raises(ValueError, match="pre-off 寄与合計"):
        DecisionInputContract.assert_pre_off_contribution_cap(
            {ODDS_FLOW_SIGNED_COLUMN: 0.15, BODY_WEIGHT_TODAY_Z_COLUMN: 0.10}
        )
