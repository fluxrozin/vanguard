"""stage1_deploy_volume_v2_gates_joint_optuna の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig, PresetGatedMetrics
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_remediation import DeployPortfolioLevers, DeployRaceGateParams
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DeployStandardVolumeV2Knobs,
    volume_v2_knobs_from_dict,
    volume_v2_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import (
    _joint_goals,
    standard_focus_identity_gate_trial_params,
    volume_v2_knobs_to_trial_params,
)


def _sample_volume_knobs() -> DeployStandardVolumeV2Knobs:
    base = DeployStandardVolumeV2Knobs(
        doctrine_mode="greedy_volume",
        objective_mode="min_drawdown",
        wide_post_policy="keep_all",
        selector_mode="milp",
        min_eri_delta=-0.2,
        max_tickets_total=28,
        ev_threshold_relief=0.16,
        or_hit_weight=0.25,
        ticket_count_weight=0.2,
        race_gates=DeployRaceGateParams(gate_min_ticket_count=1),
        portfolio_levers=DeployPortfolioLevers(
            normalize_budget_jpy=3000,
            single_race_max_tickets_total=28,
            ev_threshold_bump=0.04,
            bet_type_profile="no_trio",
        ),
    )
    return volume_v2_knobs_from_dict(volume_v2_knobs_to_dict(base))


def test_volume_v2_knobs_to_trial_params() -> None:
    """volume_v2 knobs が trial params に変換できること."""
    knobs = _sample_volume_knobs()
    params = volume_v2_knobs_to_trial_params(knobs)
    assert params["vol_doctrine_mode"] == knobs.doctrine_mode
    assert params["vol_min_eri_delta"] == knobs.min_eri_delta


def test_standard_focus_identity_gate_params_only_two_presets() -> None:
    """identity ゲート params が standard/focus のみであること."""
    params = standard_focus_identity_gate_trial_params()
    assert "standard_halt_month_07" in params
    assert "focus_halt_month_07" in params
    assert "defensive_halt_month_07" not in params


def _gated_metrics(pr_std: float, pr_foc: float, pr_def: float) -> dict[PresetKey, PresetGatedMetrics]:
    return {
        "standard": PresetGatedMetrics("standard", {"overall": {"n_races": 200}}, pr_std, 100),
        "focus": PresetGatedMetrics("focus", {"overall": {"n_races": 200}}, pr_foc, 80),
        "defensive": PresetGatedMetrics("defensive", {"overall": {"n_races": 200}}, pr_def, 40),
    }


def test_joint_goals_standard_pr_in_band() -> None:
    """標準 PR が帯内のとき standard_pr_in_band が true になること."""
    metrics = _gated_metrics(0.16, 0.24, 0.11)
    goals = _joint_goals(metrics, [])
    assert goals["standard_pr_in_band"] is True
    assert goals["g_pr_product_order"] is True


def test_identity_gate_is_empty_config() -> None:
    """identity ゲートが無フィルタであること."""
    gate = PresetGateConfig()
    assert gate.excluded_odds_bands() == frozenset()
    assert gate.effective_halt_months() == frozenset()
