"""Layer1 t6 OOF 契約変換のユニットテスト."""

from __future__ import annotations

from unittest.mock import patch

import pandas as pd
import pytest

from vanguard.analysis.oof_odds_contract import (
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
    finalize_layer1_t6_oof_predictions,
    select_t6_oof_output_columns,
)


def _wf_predictions() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "race_date": ["2025-08-01", "2025-08-01", "2025-09-01"],
            "pred_proba": [0.4, 0.3, 0.5],
            "target_win": [1, 0, 0],
            "target_show": [1, 1, 0],
            "odds": [2.5, 9.0, 4.8],
            "popularity": [1, 2, 1],
            "post_final_position": [1, 2, 3],
            "win_payout": [200, 0, 0],
            "place_payout": [120, 110, 0],
        }
    )


def _settlement_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2"],
            "horse_number": [1, 2, 1],
            "settlement_odds": [2.0, 8.5, 5.2],
        }
    )


def test_finalize_layer1_t6_oof_predictions() -> None:
    with patch(
        "vanguard.analysis.data_loader.load_settlement_odds_for_race_ids",
        return_value=_settlement_df(),
    ):
        out, summary = finalize_layer1_t6_oof_predictions(_wf_predictions())
    assert summary["t6_coverage_rate"] == 1.0
    assert "odds" not in out.columns
    assert PRE_RACE_ODDS_T6_COLUMN in out.columns
    assert SETTLEMENT_ODDS_COLUMN in out.columns
    frozen = select_t6_oof_output_columns(out)
    assert len(frozen) == 3


def test_finalize_rejects_low_coverage() -> None:
    df = _wf_predictions()
    df.loc[0, "odds"] = 0.0
    with (
        patch(
            "vanguard.analysis.data_loader.load_settlement_odds_for_race_ids",
            return_value=_settlement_df(),
        ),
        pytest.raises(ValueError, match="t6 pred カバレッジ不足"),
    ):
        finalize_layer1_t6_oof_predictions(df, min_t6_coverage=0.95)


def test_apply_pre_race_odds_t6_to_backtest_dataframe() -> None:
    from vanguard.analysis.oof_odds_contract import apply_pre_race_odds_t6_to_backtest_dataframe

    base = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "race_date": ["2025-08-01", "2025-08-01"],
            "odds": [2.0, 8.0],
            "popularity": [1, 2],
        }
    )
    snap = pd.DataFrame(
        {
            "race_id": ["R1", "R1"],
            "horse_number": [1, 2],
            "odds_snapshot": [2.5, 9.0],
        }
    )
    with patch("vanguard.analysis.data_loader.load_odds_snapshot", return_value=snap):
        out, summary = apply_pre_race_odds_t6_to_backtest_dataframe(base)
    assert summary["t6_coverage_rate"] == 1.0
    assert out["odds"].tolist() == [2.5, 9.0]
    assert out["settlement_odds"].tolist() == [2.0, 8.0]
