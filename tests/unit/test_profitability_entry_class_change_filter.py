"""profitability_runner entry_class_change_max フィルタの unit test."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.profitability_runner import (
    StakingConfig,
    StrategyConfig,
    _apply_entry_class_change_filter,
    evaluate_scenario,
)


def test_apply_entry_class_change_filter_keeps_degraded_only() -> None:
    predictions = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2"],
            "horse_number": [1, 2, 1],
            "class_change": [-1, 0, -2],
        }
    )
    strategy = StrategyConfig(entry_class_change_max=0.0)
    filtered = _apply_entry_class_change_filter(predictions, strategy)
    assert len(filtered) == 2
    assert set(filtered["class_change"].tolist()) == {-1, -2}


def test_apply_entry_class_change_filter_none_is_noop() -> None:
    predictions = pd.DataFrame({"class_change": [-1, 1]})
    strategy = StrategyConfig()
    out = _apply_entry_class_change_filter(predictions, strategy)
    assert len(out) == 2


def test_apply_entry_class_change_filter_requires_column() -> None:
    predictions = pd.DataFrame({"race_id": ["r1"]})
    strategy = StrategyConfig(entry_class_change_max=0.0)
    with pytest.raises(ValueError, match="class_change"):
        _apply_entry_class_change_filter(predictions, strategy)


def test_evaluate_scenario_on_degraded_subset() -> None:
    predictions = pd.DataFrame(
        {
            "race_id": ["r1", "r1"],
            "horse_number": [1, 2],
            "race_date": ["2025-01-01", "2025-01-01"],
            "odds": [5.0, 8.0],
            "pred_proba": [0.5, 0.2],
            "post_final_position": [1, 5],
            "win_payout": [500, 0],
            "place_payout": [150, 0],
            "class_change": [-1, 1],
        }
    )
    strategy = StrategyConfig(
        bet_types=["place"],
        ev_thresholds=[0.0],
        odds_slippage_rates=[0.0],
        max_bets_per_race=1,
        min_odds=1.1,
        max_odds=80.0,
        entry_class_change_max=0.0,
    )
    staking = StakingConfig(fixed_bet_amount=100)
    filtered = _apply_entry_class_change_filter(predictions, strategy)
    result, bets, _ = evaluate_scenario(
        filtered,
        bet_type="place",
        ev_threshold=0.0,
        slippage_rate=0.0,
        strategy=strategy,
        staking=staking,
    )
    assert result.n_bets == 1
    assert len(bets) == 1
    assert int(bets.iloc[0]["horse_number"]) == 1
