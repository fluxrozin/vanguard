"""oof_odds_contract / oof_baseline_t6 のユニットテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.oof_odds_contract import (
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
    apply_t6_snapshot_to_predictions,
    select_t6_oof_output_columns,
    validate_t6_oof_contract,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions


def _sample_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "race_date": ["2024-01-01", "2024-01-01", "2024-01-02"],
            "pred_proba": [0.4, 0.3, 0.5],
            "target_win": [1, 0, 0],
            "target_show": [1, 1, 0],
            "odds": [2.0, 8.0, 5.0],
            "popularity": [1, 2, 1],
            "post_final_position": [1, 2, 3],
            "win_payout": [200, 0, 0],
            "place_payout": [120, 110, 0],
        }
    )


def test_apply_t6_snapshot_renames_and_splits_odds() -> None:
    predictions = _sample_predictions()
    snapshot = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "odds_snapshot": [2.5, 9.0, 4.8],
        }
    )
    out, summary = apply_t6_snapshot_to_predictions(
        predictions,
        snapshot_df=snapshot,
        strict=False,
    )
    assert summary["t6_joined_rows"] == 3
    assert "odds" not in out.columns
    assert SETTLEMENT_ODDS_COLUMN in out.columns
    assert PRE_RACE_ODDS_T6_COLUMN in out.columns
    assert float(out.loc[out["horse_number"] == 1].iloc[0][PRE_RACE_ODDS_T6_COLUMN]) == 2.5
    assert float(out.loc[out["horse_number"] == 1].iloc[0][SETTLEMENT_ODDS_COLUMN]) == 2.0


def test_validate_t6_rejects_identical_pre_race_and_settlement() -> None:
    remapped, _ = apply_t6_snapshot_to_predictions(
        _sample_predictions(),
        snapshot_df=pd.DataFrame(
            {
                "race_id": ["R1", "R1", "R2"],
                "horse_number": [1, 2, 1],
                "odds_snapshot": [2.0, 8.0, 5.0],
            }
        ),
        strict=False,
    )
    with pytest.raises(ValueError, match="完全一致"):
        validate_t6_oof_contract(remapped)


def test_load_oof_predictions_auto_detects_t6_contract(tmp_path) -> None:
    predictions = _sample_predictions()
    snapshot = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "odds_snapshot": [2.5, 9.0, 4.8],
        }
    )
    t6_df, _ = apply_t6_snapshot_to_predictions(predictions, snapshot_df=snapshot, strict=False)
    frozen = select_t6_oof_output_columns(t6_df)
    path = tmp_path / "oof.csv"
    frozen.to_csv(path, index=False)
    loaded = _load_oof_predictions(path)
    assert "_purchase_odds" in loaded.columns
    assert (loaded["_purchase_odds"] > 0).all()
