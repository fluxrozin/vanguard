"""Decision データセット組み立て."""

from __future__ import annotations

import math
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LAYER1_PROB_PLACEHOLDER,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
)
from vanguard.analysis.decision_dataset import (
    build_decision_dataset_from_predictions,
    load_pre_race_odds_snapshot_for_predictions,
)


def test_build_decision_dataset_from_predictions_win_loss() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "pred_proba": [0.7, 0.3],
            "odds": [2.0, 5.0],
            "target_win": [1, 0],
            "win_payout": [190, 0],
        }
    )
    out = build_decision_dataset_from_predictions(df, odds_snapshot_id="test_snap")
    assert len(out) == 2
    assert out.iloc[0][LAYER1_PROB_PLACEHOLDER] == pytest.approx(0.7)
    assert out.iloc[0][PRE_RACE_ODDS_VALUE_COLUMN] == pytest.approx(2.0)
    assert out.iloc[0][LABEL_REALIZED_PROFIT_UNITS] == pytest.approx(90.0)
    assert out.iloc[1][LABEL_REALIZED_PROFIT_UNITS] == pytest.approx(-100.0)
    assert math.isnan(out.iloc[0][MINUTES_BEFORE_SNAPSHOT_COLUMN])
    assert out.iloc[0][IMPLIED_PROB_PRE_RACE_COLUMN] == pytest.approx(0.5)
    assert out.iloc[0][CONFIDENCE_GAP_COLUMN] == pytest.approx(0.7 - 0.5)
    assert out.iloc[0][EXPECTED_VALUE_COLUMN] == pytest.approx(0.7 * 2.0 - 1.0)
    assert out.iloc[1][EXPECTED_VALUE_COLUMN] == pytest.approx(0.3 * 5.0 - 1.0)
    assert out.iloc[0][N_RUNNERS_COLUMN] == 2
    assert out.iloc[1][N_RUNNERS_COLUMN] == 2


def test_build_decision_dataset_requires_columns() -> None:
    df = pd.DataFrame({"race_id": ["R1"], "horse_number": [1]})
    with pytest.raises(ValueError, match="必須列"):
        build_decision_dataset_from_predictions(df)


def test_build_decision_dataset_snapshot_merge_and_fallback() -> None:
    snap = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "odds_snapshot": [3.5, float("nan")],
            "minutes_before_snapshot": [30, 30],
        }
    )
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "race_date": ["2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.5],
            "odds": [2.0, 8.0],
            "target_win": [0, 0],
            "win_payout": [0, 0],
        }
    )
    out = build_decision_dataset_from_predictions(
        pred,
        pre_race_odds_snapshot=snap,
        snapshot_label="t6",
        allow_predictions_odds_fallback=True,
    )
    assert out.iloc[0][PRE_RACE_ODDS_VALUE_COLUMN] == pytest.approx(3.5)
    assert out.iloc[0][PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN] == "snapshot_t6"
    assert out.iloc[1][PRE_RACE_ODDS_VALUE_COLUMN] == pytest.approx(8.0)
    assert out.iloc[1][PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN] == "predictions_odds_fallback"
    assert out.iloc[0][MINUTES_BEFORE_SNAPSHOT_COLUMN] == pytest.approx(30.0)
    assert math.isnan(out.iloc[1][MINUTES_BEFORE_SNAPSHOT_COLUMN])


def test_build_decision_dataset_snapshot_no_fallback_raises() -> None:
    snap = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "odds_snapshot": [2.0],
            "minutes_before_snapshot": [30],
        }
    )
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "race_date": ["2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.5],
            "odds": [2.0, 8.0],
            "target_win": [0, 0],
            "win_payout": [0, 0],
        }
    )
    with pytest.raises(ValueError, match="スナップショット欠損"):
        build_decision_dataset_from_predictions(
            pred,
            pre_race_odds_snapshot=snap,
            snapshot_label="t6",
            allow_predictions_odds_fallback=False,
        )


@patch("vanguard.analysis.decision_dataset.load_odds_snapshot")
def test_load_pre_race_odds_snapshot_for_predictions_calls_db(mock_load: MagicMock) -> None:
    mock_load.return_value = pd.DataFrame(
        {
            "race_id": ["RX"],
            "horse_number": [3],
            "odds_snapshot": [4.2],
            "minutes_before_snapshot": [29],
        }
    )
    pred = pd.DataFrame(
        {
            "race_id": ["RX"],
            "horse_number": [3],
            "race_date": ["2024-06-02"],
            "pred_proba": [0.4],
            "odds": [4.0],
            "target_win": [0],
            "win_payout": [0],
        }
    )
    out = load_pre_race_odds_snapshot_for_predictions(pred, snapshot_key="t6", statement_timeout_ms=120000)
    mock_load.assert_called_once()
    assert len(out) == 1
    assert out.iloc[0]["odds_snapshot"] == pytest.approx(4.2)
    call_kw = mock_load.call_args.kwargs
    assert call_kw["snapshot_key"] == "t6"
    assert call_kw["statement_timeout_ms"] == 120000
    assert call_kw["start_date"] == "2024-06-02"
    assert call_kw["end_date"] == "2024-06-02"
