"""Phase T U4 ステーク会計統一のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_u4_stake_accounting_unification import (
    apply_stake_accounting_mode,
    summarize_accounting_metrics,
)


def test_apply_stake_accounting_flat100_rescales_payout() -> None:
    """flat100 会計では1点100円に正規化される."""
    purchased = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2025-01-01",
                "bet_amount": 500,
                "payout": 1000,
                "profit": 500,
                "is_hit": 1,
                "bet_type": "win",
                "horse_number": 1,
                "horse_number_2": 0,
                "horse_number_3": 0,
            }
        ]
    )
    restated = apply_stake_accounting_mode(purchased, mode="fpa001_flat100")
    assert int(restated.iloc[0]["bet_amount"]) == 100
    assert int(restated.iloc[0]["payout"]) == 200
    assert int(restated.iloc[0]["profit"]) == 100


def test_apply_stake_accounting_portfolio_equal_splits_race_budget() -> None:
    """portfolio 会計では1レース予算を等分する."""
    purchased = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2025-01-01",
                "bet_amount": 100,
                "payout": 0,
                "profit": -100,
                "is_hit": 0,
                "bet_type": "win",
                "horse_number": 1,
                "horse_number_2": 0,
                "horse_number_3": 0,
            },
            {
                "race_id": "r1",
                "race_date": "2025-01-01",
                "bet_amount": 100,
                "payout": 0,
                "profit": -100,
                "is_hit": 0,
                "bet_type": "exacta",
                "horse_number": 1,
                "horse_number_2": 2,
                "horse_number_3": 0,
            },
        ]
    )
    restated = apply_stake_accounting_mode(purchased, mode="focus_v31_portfolio_equal_3000")
    assert int(restated["bet_amount"].sum()) <= 3000
    assert int(restated.iloc[0]["bet_amount"]) == int(restated.iloc[1]["bet_amount"])


def test_summarize_accounting_metrics_includes_delta_vs_fpa001() -> None:
    """監査参照 ROI との差分が算出される."""
    tickets = pd.DataFrame(
        [
            {
                "race_id": "r1",
                "race_date": "2025-01-01",
                "bet_amount": 100,
                "payout": 150,
                "profit": 50,
                "is_hit": 1,
            }
        ]
    )
    metrics = summarize_accounting_metrics(
        tickets,
        preset_key="standard",
        preset_label="標準",
        mode="fpa001_flat100",
        oof_race_count=10,
    )
    assert metrics["roi_pct"] == 150.0
    assert metrics["delta_roi_pct_vs_fpa001"] == 22.3
