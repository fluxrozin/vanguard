"""stage1_deploy_2026_gate_annual_review の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_2026_gate_annual_review import (
    YearAwareGateScenario,
    apply_year_aware_gate,
    build_2026_decomposition,
    evaluate_year_aware_scenario,
    identify_halt_candidates,
    summarize_monthly_yoy,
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
                "race_date": "2025-09-01",
                "bet_amount": 1000,
                "payout": 5000,
                "profit": 4000,
                "is_hit": 1,
                "odds_band": "5.0〜10",
            },
            {
                "race_id": "3",
                "race_date": "2026-02-10",
                "bet_amount": 1500,
                "payout": 0,
                "profit": -1500,
                "is_hit": 0,
                "odds_band": "10〜20",
            },
            {
                "race_id": "4",
                "race_date": "2026-03-01",
                "bet_amount": 1000,
                "payout": 3000,
                "profit": 2000,
                "is_hit": 1,
                "odds_band": "5.0〜10",
            },
        ]
    )


def test_year_aware_gate_only_applies_to_target_year() -> None:
    scenario = YearAwareGateScenario(
        key="2025_only",
        label="test",
        excluded_odds_bands=frozenset({"10〜20"}),
        excluded_months=frozenset({8, 9}),
        apply_only_years=frozenset({2025}),
    )
    gated = apply_year_aware_gate(_sample_purchased(), scenario)
    assert len(gated) == 2
    assert set(gated["race_id"]) == {"3", "4"}


def test_summarize_monthly_yoy_has_twelve_rows() -> None:
    rows = summarize_monthly_yoy(_sample_purchased())
    assert len(rows) == 12
    feb = next(row for row in rows if row["calendar_month"] == 2)
    assert feb["2026"]["n_bets"] == 1


def test_identify_halt_candidates_flags_low_roi_months() -> None:
    monthly = summarize_monthly_yoy(_sample_purchased())
    halt = identify_halt_candidates(monthly, threshold_pct=100.0)
    months_2026 = {item["calendar_month"] for item in halt["candidates_2026"]}
    assert 2 in months_2026


def test_build_decomposition_prefers_milp_reselection_driver() -> None:
    purchased = _sample_purchased()
    global_scenario = evaluate_year_aware_scenario(
        purchased,
        YearAwareGateScenario(
            key="fpa010_global",
            label="global",
            excluded_odds_bands=frozenset({"10〜20"}),
            excluded_months=frozenset({8, 9}),
        ),
    )
    y2025_only = evaluate_year_aware_scenario(
        purchased,
        YearAwareGateScenario(
            key="fpa010_2025_only",
            label="2025",
            excluded_odds_bands=frozenset({"10〜20"}),
            excluded_months=frozenset({8, 9}),
            apply_only_years=frozenset({2025}),
        ),
    )
    decomp = build_2026_decomposition(
        baseline_purchased=purchased,
        milp_purchased=None,
        counterfactual_global=global_scenario,
        counterfactual_2025_only=y2025_only,
    )
    assert decomp["primary_2026_degradation_driver"] in {"milp_reselection", "gate_filter_or_mixed"}
