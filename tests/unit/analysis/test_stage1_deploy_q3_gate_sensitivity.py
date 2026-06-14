"""stage1_deploy_q3_gate_sensitivity の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_q3_gate_sensitivity import (
    GateScenario,
    apply_gate_scenario,
    evaluate_gate_scenario,
)


def _sample_purchased() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "race_id": "1",
                "race_date": "2025-08-15",
                "bet_amount": 2000,
                "payout": 0,
                "profit": -2000,
                "is_hit": 0,
                "odds_band": "10〜20",
            },
            {
                "race_id": "2",
                "race_date": "2025-08-20",
                "bet_amount": 1000,
                "payout": 5000,
                "profit": 4000,
                "is_hit": 1,
                "odds_band": "5.0〜10",
            },
            {
                "race_id": "3",
                "race_date": "2025-10-01",
                "bet_amount": 1500,
                "payout": 0,
                "profit": -1500,
                "is_hit": 0,
                "odds_band": "10〜20",
            },
        ]
    )


def test_apply_gate_excludes_odds_band() -> None:
    scenario = GateScenario(
        key="exclude_odds_10_20",
        label="test",
        excluded_odds_bands=frozenset({"10〜20"}),
    )
    gated = apply_gate_scenario(_sample_purchased(), scenario)
    assert len(gated) == 1
    assert gated.iloc[0]["race_id"] == "2"


def test_apply_gate_shrinks_august_stake() -> None:
    scenario = GateScenario(
        key="shrink_08",
        label="test",
        stake_scale_by_month=frozenset({(8, 0.5)}),
    )
    gated = apply_gate_scenario(_sample_purchased(), scenario)
    aug = gated.loc[gated["race_date"] == "2025-08-15"].iloc[0]
    assert int(aug["bet_amount"]) == 1000
    assert int(aug["profit"]) == -1000


def test_evaluate_gate_scenario_returns_slices() -> None:
    result = evaluate_gate_scenario(_sample_purchased(), GateScenario(key="baseline", label="base"))
    assert result["overall_recovery_rate_pct"] is not None
    assert len(result["slices"]) == 4
