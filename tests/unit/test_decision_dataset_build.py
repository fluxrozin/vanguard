"""Decision データセット組み立て."""

from __future__ import annotations

import math
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LAYER1_PROB_PLACEHOLDER,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    ODDS_LAYER1_BACKTEST_COLUMN,
    PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
    decision_dataset_v0_1_column_order,
    decision_dataset_v0_column_order,
)
from vanguard.analysis.decision_dataset import (
    build_decision_dataset_from_predictions,
    load_pre_race_odds_snapshot_for_predictions,
    merge_db_pre_race_odds_snapshot_into_predictions,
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
    assert list(out.columns) == decision_dataset_v0_column_order()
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


def test_merge_db_pre_race_odds_left_joins_and_fills_key(mocker: MockerFixture) -> None:
    """export 専用 `db_*` 列は左結合し、未一致行は欠損・キー列は定数であること."""
    snap = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "odds_snapshot": [3.5, 4.0],
            "minutes_before_snapshot": [30, 25],
        }
    )
    mocker.patch(
        "vanguard.analysis.decision_dataset.load_pre_race_odds_snapshot_for_predictions",
        return_value=snap,
    )
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "race_date": ["2024-06-01", "2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.5, 0.5],
            "odds": [2.0, 8.0, 3.0],
            "target_win": [0, 0, 0],
            "win_payout": [0, 0, 0],
        }
    )
    out = merge_db_pre_race_odds_snapshot_into_predictions(pred, snapshot_key="T6")
    assert out["db_pre_race_odds"].iloc[0] == pytest.approx(3.5)
    assert out["db_minutes_before_snapshot"].iloc[0] == 30
    assert (out["db_odds_snapshot_key"] == "t6").all()
    assert bool(pd.isna(out["db_pre_race_odds"].iloc[2]))


def test_merge_db_pre_race_drops_stale_bundled_columns_before_remerge(mocker: MockerFixture) -> None:
    """同梱済み CSV を再マージしても列名衝突せず DB 側で上書きされること."""
    mocker.patch(
        "vanguard.analysis.decision_dataset.load_pre_race_odds_snapshot_for_predictions",
        return_value=pd.DataFrame(
            {
                "race_id": ["R1"],
                "horse_number": [1],
                "odds_snapshot": [9.0],
                "minutes_before_snapshot": [40],
            }
        ),
    )
    pred = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "race_date": ["2025-03-10"],
            "pred_proba": [0.5],
            "odds": [2.0],
            "target_win": [0],
            "win_payout": [0],
            "db_pre_race_odds": [1.0],
            "db_odds_snapshot_key": ["t6"],
            "db_minutes_before_snapshot": [1],
        }
    )
    out = merge_db_pre_race_odds_snapshot_into_predictions(pred, snapshot_key="t6")
    assert out["db_pre_race_odds"].iloc[0] == pytest.approx(9.0)
    assert out["db_minutes_before_snapshot"].iloc[0] == 40


def test_build_decision_uses_bundled_db_pre_race_odds_when_no_join_df() -> None:
    """Phase A 同梱列があれば CLI 相当の別 DataFrame なしで odds_pre_race に反映されること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "race_date": ["2024-06-01", "2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.4, 0.3],
            "odds": [2.0, 5.0, 3.0],
            "target_win": [0, 0, 0],
            "win_payout": [0, 0, 0],
            "db_pre_race_odds": [3.0, 4.5, float("nan")],
            "db_odds_snapshot_key": ["t6", "t6", "t6"],
            "db_minutes_before_snapshot": [30, 28, float("nan")],
        }
    )
    out = build_decision_dataset_from_predictions(
        pred,
        snapshot_label="t6",
        allow_predictions_odds_fallback=True,
    )
    assert out[PRE_RACE_ODDS_VALUE_COLUMN].iloc[0] == pytest.approx(3.0)
    assert out[PRE_RACE_ODDS_VALUE_COLUMN].iloc[1] == pytest.approx(4.5)
    assert out[PRE_RACE_ODDS_VALUE_COLUMN].iloc[2] == pytest.approx(3.0)
    assert out[PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN].iloc[0] == "predictions_bundled_t6"
    assert out[PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN].iloc[2] == "predictions_odds_fallback"
    assert out[MINUTES_BEFORE_SNAPSHOT_COLUMN].iloc[0] == pytest.approx(30.0)
    assert bool(pd.isna(out[MINUTES_BEFORE_SNAPSHOT_COLUMN].iloc[2]))


def test_build_decision_explicit_snapshot_overrides_bundled_db_columns() -> None:
    """--join-odds-snapshot 相当の DataFrame があるときは同梱 db_* よりそちらを採用すること."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "race_date": ["2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.5],
            "odds": [2.0, 2.0],
            "target_win": [0, 0],
            "win_payout": [0, 0],
            "db_pre_race_odds": [99.0, 99.0],
        }
    )
    snap = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "odds_snapshot": [3.0, 4.0],
            "minutes_before_snapshot": [10, 11],
        }
    )
    out = build_decision_dataset_from_predictions(
        pred,
        pre_race_odds_snapshot=snap,
        snapshot_label="t6",
        allow_predictions_odds_fallback=True,
    )
    assert out[PRE_RACE_ODDS_VALUE_COLUMN].iloc[0] == pytest.approx(3.0)
    assert out[PRE_RACE_ODDS_VALUE_COLUMN].iloc[1] == pytest.approx(4.0)
    assert str(out[PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN].iloc[0]).startswith("snapshot_")


def test_build_decision_bundled_db_strict_raises_on_missing() -> None:
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "race_date": ["2024-06-01", "2024-06-01"],
            "pred_proba": [0.5, 0.5],
            "odds": [2.0, 3.0],
            "target_win": [0, 0],
            "win_payout": [0, 0],
            "db_pre_race_odds": [3.0, float("nan")],
        }
    )
    with pytest.raises(ValueError, match="db_pre_race_odds"):
        build_decision_dataset_from_predictions(pred, allow_predictions_odds_fallback=False)


def test_build_decision_v0_1_includes_log_ratio_columns() -> None:
    """include_v0_1_extras で Layer1 行オッズと pre_race 対数差が出る."""
    pred = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "horse_number": [1, 2, 1, 2],
            "pred_proba": [0.5, 0.4, 0.3, 0.2],
            "odds": [2.0, 5.0, 3.0, 6.0],
            "target_win": [0, 0, 0, 0],
            "win_payout": [0, 0, 0, 0],
            "db_pre_race_odds": [3.0, 4.5, float("nan"), float("nan")],
        }
    )
    out = build_decision_dataset_from_predictions(
        pred, snapshot_label="t6", allow_predictions_odds_fallback=True, include_v0_1_extras=True
    )
    assert list(out.columns) == decision_dataset_v0_1_column_order()
    assert out[ODDS_LAYER1_BACKTEST_COLUMN].iloc[0] == pytest.approx(2.0)
    # log(2) - log(3)
    assert out[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[0] == pytest.approx(math.log(2.0) - math.log(3.0))
    assert out[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[1] == pytest.approx(math.log(5.0) - math.log(4.5))
    # 欠損 db → predictions.odds と同一 → 0
    assert out[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[2] == pytest.approx(0.0)
    assert out[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN].iloc[3] == pytest.approx(0.0)


def test_merge_db_pre_race_rejects_invalid_snapshot_key() -> None:
    pred = pd.DataFrame(
        {
            "race_id": ["R1"],
            "horse_number": [1],
            "race_date": ["2024-06-01"],
            "pred_proba": [0.5],
            "odds": [2.0],
            "target_win": [0],
            "win_payout": [0],
        }
    )
    with pytest.raises(ValueError, match="不正な snapshot_key"):
        merge_db_pre_race_odds_snapshot_into_predictions(pred, snapshot_key="nope")
