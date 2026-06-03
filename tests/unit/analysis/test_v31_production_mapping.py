"""v3.1 本番パイプライン写像のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.v31_production_pipeline import DEFAULT_PARITY_TOLERANCE, _compare_parity_value
from vanguard.analysis.v31_production_preset import (
    STANDARD_V31_BALANCED,
    STANDARD_V31_STRICT,
    V31_BALANCED_MIN_TICKETS_GATE,
    V31_FILTER_PIPELINE_STAGES,
    assert_v31_balanced_gate_spec,
    build_v31_experiment_reference_spec,
    build_v31_production_spec,
    get_v31_production_preset,
    resolve_v31_profile,
)


def test_v31_production_presets_cover_balanced_and_strict() -> None:
    keys = {p.key for p in (STANDARD_V31_BALANCED, STANDARD_V31_STRICT)}
    assert keys == {"standard_v31_balanced", "standard_v31_strict"}


def test_balanced_maps_to_d6_profile() -> None:
    preset = get_v31_production_preset("standard_v31_balanced")
    profile = resolve_v31_profile("standard_v31_balanced")
    assert preset.phase_d_profile_id == "D6"
    assert profile.ablation_id == "D6"
    assert profile.excluded_odds_bands is not None
    assert profile.excluded_ev_bands is not None


def test_strict_maps_to_d3_profile() -> None:
    preset = get_v31_production_preset("standard_v31_strict")
    profile = resolve_v31_profile("standard_v31_strict")
    assert preset.phase_d_profile_id == "D3"
    assert profile.ablation_id == "D3"
    tuning = profile.resolve_tuning()
    defaults = CandidateTuningParams.v3_defaults()
    assert tuning.min_tickets_gate == defaults.min_tickets_gate
    assert tuning.min_total_expected_profit_jpy == defaults.min_total_expected_profit_jpy


def test_balanced_gate_relaxation_matches_d6_spec() -> None:
    profile = resolve_v31_profile("standard_v31_balanced")
    assert_v31_balanced_gate_spec(profile)
    tuning = profile.resolve_tuning()
    assert tuning.min_tickets_gate == V31_BALANCED_MIN_TICKETS_GATE
    assert tuning.min_total_expected_profit_jpy == 400.0
    assert tuning.objective_or_hit_weight == 450.0


def test_production_spec_uses_milp_without_tactic_gates() -> None:
    spec = build_v31_production_spec("standard_v31_balanced")
    assert spec.key == "standard_v31_balanced"
    assert spec.enforce_tactic_gates is False
    assert spec.scale_stakes_to_budget is True
    resolved = spec.resolve_params(PortfolioParams())
    assert resolved.single_race_selector_mode == "milp"


def test_experiment_reference_and_production_specs_match_tuning() -> None:
    for key in ("standard_v31_balanced", "standard_v31_strict"):
        exp = build_v31_experiment_reference_spec(key)
        prod = build_v31_production_spec(key)
        assert exp.candidate_tuning == prod.candidate_tuning
        assert exp.enforce_tactic_gates == prod.enforce_tactic_gates
        assert exp.scale_stakes_to_budget == prod.scale_stakes_to_budget


def test_filter_pipeline_stages_order() -> None:
    assert V31_FILTER_PIPELINE_STAGES[0] == "candidate_generation"
    assert "low_odds_exclusion" in V31_FILTER_PIPELINE_STAGES
    assert "weak_ev_band_exclusion" in V31_FILTER_PIPELINE_STAGES
    assert V31_FILTER_PIPELINE_STAGES.index("low_odds_exclusion") < V31_FILTER_PIPELINE_STAGES.index(
        "milp_or_greedy_selector"
    )


def test_parity_tolerance_n_bet_races_exact() -> None:
    check = _compare_parity_value(
        metric="n_bet_races",
        experiment_value=446,
        production_value=446,
        tolerance=DEFAULT_PARITY_TOLERANCE,
    )
    assert check["passed"] is True


def test_parity_tolerance_purchase_rate_within_0_1pt() -> None:
    ok = _compare_parity_value(
        metric="purchase_rate",
        experiment_value=0.106,
        production_value=0.10605,
        tolerance=DEFAULT_PARITY_TOLERANCE,
    )
    ng = _compare_parity_value(
        metric="purchase_rate",
        experiment_value=0.106,
        production_value=0.108,
        tolerance=DEFAULT_PARITY_TOLERANCE,
    )
    assert ok["passed"] is True
    assert ng["passed"] is False
