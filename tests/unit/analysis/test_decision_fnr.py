"""decision_fnr の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.decision_fnr import (
    aggregate_race_max_decision_score,
    aggregate_race_profit_from_portfolio_bets,
    compute_false_negative_rate,
    compute_false_negative_rate_sweep,
)


def test_compute_false_negative_rate_basic() -> None:
    profits = pd.DataFrame({"race_id": ["r1", "r2", "r3"], "race_profit": [1000.0, -500.0, 2000.0]})
    scores = pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3"],
            "max_decision_score": [0.02, 0.80, 0.15],
        }
    )
    result = compute_false_negative_rate(race_profits=profits, race_scores=scores, threshold=0.10)
    assert result["portfolio_bet_races"] == 3
    assert result["false_negative_count"] == 1
    assert result["false_negative_rate"] == pytest.approx(1 / 3)


def test_aggregate_helpers() -> None:
    bets = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2"],
            "profit": [100.0, 200.0, -50.0],
        }
    )
    scored = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2"],
            "decision_score": [0.2, 0.5, 0.1],
        }
    )
    profits = aggregate_race_profit_from_portfolio_bets(bets)
    scores = aggregate_race_max_decision_score(scored)
    assert float(profits.loc[profits["race_id"] == "r1", "race_profit"].iloc[0]) == 300.0
    assert float(scores.loc[scores["race_id"] == "r1", "max_decision_score"].iloc[0]) == 0.5


def test_fnr_sweep_all_pass() -> None:
    profits = pd.DataFrame({"race_id": ["r1"], "race_profit": [-100.0]})
    scores = pd.DataFrame({"race_id": ["r1"], "max_decision_score": [0.01]})
    sweep = compute_false_negative_rate_sweep(
        race_profits=profits,
        race_scores=scores,
        thresholds=(0.05, 0.10),
    )
    assert sweep["all_pass_under_5pct"] is True
