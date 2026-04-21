"""``_build_diverse_leg_roi_at_best_scenario`` の検証."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.profitability_runner import (
    AcceptanceConfig,
    StakingConfig,
    StrategyConfig,
    _build_diverse_leg_roi_at_best_scenario,
    evaluate_scenario,
)


def _minimal_predictions() -> pd.DataFrame:
    base = pd.Timestamp("2024-01-01")
    rows: list[dict[str, object]] = []
    for i in range(30):
        d = base + pd.Timedelta(days=i)
        rows.append(
            {
                "race_date": d,
                "race_id": 1000 + i,
                "horse_number": 1,
                "odds": 3.0,
                "pred_proba": 0.6,
                "pred_leg_a": 0.55,
                "pred_leg_b": 0.65,
                "post_final_position": 1 if i % 4 == 0 else 5,
                "win_payout": 250,
                "place_payout": 100,
            }
        )
    return pd.DataFrame(rows)


def test_build_diverse_leg_roi_matches_direct_evaluate() -> None:
    """``__stacked_final__`` と脚行が ``evaluate_scenario`` と整合すること."""
    predictions = _minimal_predictions()
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(mode="fixed", fixed_bet_amount=100, race_allocation_mode="none")
    acceptance = AcceptanceConfig(
        min_roi=0.5,
        min_roi_under_slippage_3pct=0.3,
        max_drawdown=-0.99,
        min_bets=5,
    )
    best, _, _ = evaluate_scenario(
        predictions,
        bet_type="win",
        ev_threshold=0.0,
        slippage_rate=0.0,
        strategy=strategy,
        staking=staking,
    )

    out = _build_diverse_leg_roi_at_best_scenario(
        predictions,
        best=best,
        strategy=strategy,
        staking=staking,
        acceptance=acceptance,
    )
    assert not out.empty
    row_final = out[out["leg"] == "__stacked_final__"].iloc[0]
    assert row_final["roi"] == pytest.approx(float(best.roi))

    res_a, _, _ = evaluate_scenario(
        predictions.assign(pred_proba=predictions["pred_leg_a"]),
        bet_type="win",
        ev_threshold=0.0,
        slippage_rate=0.0,
        strategy=strategy,
        staking=staking,
    )
    row_a = out[out["leg"] == "a"].iloc[0]
    assert row_a["roi"] == pytest.approx(float(res_a.roi))


def test_build_diverse_leg_roi_empty_without_pred_leg_columns() -> None:
    predictions = _minimal_predictions().drop(columns=["pred_leg_a", "pred_leg_b"])
    strategy = StrategyConfig(
        bet_types=["win"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.0,
        max_odds=100.0,
    )
    staking = StakingConfig(mode="fixed", fixed_bet_amount=100, race_allocation_mode="none")
    acceptance = AcceptanceConfig(min_bets=1)
    best, _, _ = evaluate_scenario(
        predictions,
        bet_type="win",
        ev_threshold=0.0,
        slippage_rate=0.0,
        strategy=strategy,
        staking=staking,
    )
    out = _build_diverse_leg_roi_at_best_scenario(
        predictions,
        best=best,
        strategy=strategy,
        staking=staking,
        acceptance=acceptance,
    )
    assert out.empty
