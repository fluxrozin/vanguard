"""戦術プリセット Optuna チューニングの単体テスト."""

from __future__ import annotations

from dataclasses import replace

import pytest

from vanguard.analysis.experimental_tactic_tuning import (
    TacticTuningParams,
    merge_tactic_delta_with_tuning,
    portfolio_params_for_tactic_tuning,
)
from vanguard.analysis.preset_experiment_pipeline import PresetExperimentMetrics
from vanguard.analysis.tactic_profile_tuning import (
    enrich_metrics_with_purchase_rate,
    score_aggressive_tuning_metrics,
    score_conservative_tuning_metrics,
)
from vanguard.services.tactic_profile import get_tactic_delta


def test_merge_aggressive_ev_shift_lowers_primary_thresholds() -> None:
    base = get_tactic_delta("aggressive")
    assert base is not None
    tuning = replace(TacticTuningParams.aggressive_defaults(), ev_primary_adopt_shift=-0.04)
    merged = merge_tactic_delta_with_tuning(base, tuning)
    assert merged.ev_threshold_add["win"] == 0.0
    assert merged.ev_threshold_add["quinella"] == 0.0
    assert merged.ev_threshold_add["trio"] == pytest.approx(0.01)


def test_merge_conservative_overrides_show_wide_ev() -> None:
    base = get_tactic_delta("conservative")
    assert base is not None
    tuning = replace(
        TacticTuningParams.conservative_defaults(),
        show_ev_threshold_add=0.14,
        wide_ev_threshold_add=0.16,
    )
    merged = merge_tactic_delta_with_tuning(base, tuning)
    assert merged.ev_threshold_add["show"] == 0.14
    assert merged.ev_threshold_add["wide"] == 0.16


def test_portfolio_params_for_aggressive_tuning_raises_ticket_ceiling() -> None:
    from vanguard.analysis.portfolio_simulator import PortfolioParams

    base = PortfolioParams(max_bet_per_race=3000, single_race_min_expected_return_index=1.03)
    tuning = replace(
        TacticTuningParams.aggressive_defaults(),
        max_tickets_ceiling=18,
        ticket_slot_jpy=250,
        min_tickets_gate=1,
    )
    params = portfolio_params_for_tactic_tuning(base, tactic="aggressive", tuning=tuning)
    assert params.single_race_max_tickets_total >= 10
    assert params.single_race_selector_mode == "greedy"


def test_score_aggressive_prefers_higher_purchase_rate_when_roi_ok() -> None:
    good: PresetExperimentMetrics = {
        "available": True,
        "roi": 1.12,
        "purchase_rate": 0.35,
    }
    low_part: PresetExperimentMetrics = {
        "available": True,
        "roi": 1.15,
        "purchase_rate": 0.18,
    }
    assert score_aggressive_tuning_metrics(good) > score_aggressive_tuning_metrics(low_part)


def test_score_aggressive_prefers_purchase_rate_target_over_marginal_roi() -> None:
    on_target: PresetExperimentMetrics = {"available": True, "roi": 0.96, "purchase_rate": 0.72}
    high_roi_low_part: PresetExperimentMetrics = {"available": True, "roi": 1.28, "purchase_rate": 0.30}
    assert score_aggressive_tuning_metrics(on_target) > score_aggressive_tuning_metrics(high_roi_low_part)


def test_score_conservative_prefers_higher_roi() -> None:
    high_roi: PresetExperimentMetrics = {"available": True, "roi": 1.18, "purchase_rate": 0.12}
    mid_roi: PresetExperimentMetrics = {"available": True, "roi": 1.05, "purchase_rate": 0.20}
    assert score_conservative_tuning_metrics(high_roi) > score_conservative_tuning_metrics(mid_roi)


def test_enrich_metrics_computes_purchase_rate_from_n_races() -> None:
    raw: PresetExperimentMetrics = {"available": True, "roi": 1.1, "n_races": 420}
    enriched = enrich_metrics_with_purchase_rate(raw, total_oof_races=4198)
    assert enriched["purchase_rate"] == pytest.approx(420 / 4198)
    assert enriched["n_bet_races"] == 420
    assert enriched["oof_race_count"] == 4198


def test_score_conservative_penalizes_roi_below_one() -> None:
    bad: PresetExperimentMetrics = {"available": True, "roi": 0.88, "purchase_rate": 0.10}
    assert score_conservative_tuning_metrics(bad) < 0.0
