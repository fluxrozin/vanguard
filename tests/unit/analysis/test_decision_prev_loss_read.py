"""P10 DECISION READ 01-04 単体テスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    pace_scenario_prob_column,
)
from vanguard.analysis.decision_prev_loss_read import (
    P10_DECISION_READ_01_BOOST,
    P10_DECISION_READ_02_BOOST,
    P10_DECISION_READ_03_PENALTY,
    P10_DECISION_READ_04_BOOST,
    apply_prev_loss_read_score_adjustment,
    compute_p10_decision_read_01_delta,
    compute_p10_decision_read_02_delta,
    compute_p10_decision_read_03_delta,
    compute_p10_decision_read_04_delta,
    compute_p10_decision_read_deltas_for_row,
)


def test_p10_read_01_pace_reversal_fires() -> None:
    """展開負け + 今回ハイペース期待低で加点."""
    assert (
        compute_p10_decision_read_01_delta(
            prev_loss_pace=1.0,
            pace_prob_high=0.10,
            pace_prob_super_high=0.05,
        )
        == P10_DECISION_READ_01_BOOST
    )
    assert (
        compute_p10_decision_read_01_delta(
            prev_loss_pace=1.0,
            pace_prob_high=0.40,
            pace_prob_super_high=0.20,
        )
        == 0.0
    )


def test_p10_read_02_trouble_trust_fires() -> None:
    """不利 + 5 着以下で信頼加点."""
    assert (
        compute_p10_decision_read_02_delta(prev_loss_trouble=1.0, prev_finish_position=6) == P10_DECISION_READ_02_BOOST
    )
    assert compute_p10_decision_read_02_delta(prev_loss_trouble=1.0, prev_finish_position=3) == 0.0


def test_p10_read_03_condition_alert_fires() -> None:
    """気配負け + 馬体重 z 悪化で減点."""
    assert (
        compute_p10_decision_read_03_delta(
            prev_loss_condition=1.0,
            body_weight_today_z=-1.5,
        )
        == P10_DECISION_READ_03_PENALTY
    )
    assert compute_p10_decision_read_03_delta(prev_loss_condition=0.0, body_weight_today_z=-2.0) == 0.0


def test_p10_read_04_track_bias_reversal_fires() -> None:
    """馬場負け + 今回良馬場で加点."""
    assert (
        compute_p10_decision_read_04_delta(
            prev_loss_track_bias=1.0,
            track_bias_inner_outer=0.0,
            prev_track_condition="重",
            current_track_condition="良",
        )
        == P10_DECISION_READ_04_BOOST
    )
    assert (
        compute_p10_decision_read_04_delta(
            prev_loss_track_bias=1.0,
            track_bias_inner_outer=0.20,
            prev_track_condition="1",
            current_track_condition="1",
        )
        == P10_DECISION_READ_04_BOOST
    )


def test_p10_read_row_integration() -> None:
    """行 dict から 4 READ が合成されること."""
    row = pd.Series(
        {
            "prev_loss_pace": 1.0,
            "prev_loss_trouble": 0.0,
            "prev_loss_condition": 0.0,
            "prev_loss_track_bias": 0.0,
            pace_scenario_prob_column("HIGH"): 0.10,
            pace_scenario_prob_column("SUPER_HIGH"): 0.05,
            "prev_position": 8,
            BODY_WEIGHT_TODAY_Z_COLUMN: np.nan,
        }
    )
    deltas = compute_p10_decision_read_deltas_for_row(row)
    assert deltas["p10_read_01_pace_reversal"] == P10_DECISION_READ_01_BOOST
    assert deltas["p10_read_02_trouble_trust"] == 0.0


def test_apply_prev_loss_read_score_adjustment() -> None:
    """スコア配列へ delta が反映されること."""
    frame = pd.DataFrame(
        {
            "prev_loss_pace": [1.0, 0.0],
            "prev_loss_trouble": [0.0, 0.0],
            "prev_loss_condition": [0.0, 0.0],
            "prev_loss_track_bias": [0.0, 0.0],
            pace_scenario_prob_column("HIGH"): [0.10, 0.10],
            pace_scenario_prob_column("SUPER_HIGH"): [0.05, 0.05],
            "prev_position": [8, 8],
            BODY_WEIGHT_TODAY_Z_COLUMN: [np.nan, np.nan],
        }
    )
    base = np.array([0.50, 0.50])
    adjusted, contribs = apply_prev_loss_read_score_adjustment(base, frame)
    assert adjusted[0] == 0.50 + P10_DECISION_READ_01_BOOST
    assert adjusted[1] == 0.50
    assert contribs.iloc[0]["p10_read_delta"] == P10_DECISION_READ_01_BOOST
