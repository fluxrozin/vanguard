"""stage1_deploy_pg7_defensive_roi_recovery_optuna の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    DefensiveDecoupleMetrics,
    DeployDefensiveDecoupleKnobs,
    defensive_decouple_knobs_from_dict,
    defensive_decouple_knobs_to_dict,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_roi_recovery_optuna import (
    HARD_G_CORR_REJECT_SCORE,
    compute_roi_recovery_objective_score,
    defensive_decouple_knobs_to_trial_params,
    g_corr_violated,
)
from vanguard.analysis.stage1_deploy_remediation import DeployPortfolioLevers, DeployRaceGateParams


def _sample_knobs() -> DeployDefensiveDecoupleKnobs:
    base = DeployDefensiveDecoupleKnobs(
        milp_base="gamble_sparse",
        wide_policy="orthogonal_profile",
        min_expected_return_index=1.06,
        max_tickets_total=3,
        min_odds_wide=4.0,
        gamble_min_eri_extra=0.06,
        race_gates=DeployRaceGateParams(),
        portfolio_levers=DeployPortfolioLevers(normalize_budget_jpy=2500, single_race_max_tickets_total=3),
        selector_mode="milp",
        or_hit_weight=0.0,
    )
    return defensive_decouple_knobs_from_dict(defensive_decouple_knobs_to_dict(base))


def test_roi_recovery_prefers_roi_over_low_corr_when_g_corr_holds() -> None:
    """G-CORR 充足時は ROI が高い方がスコアが高いこと."""
    low_roi = DefensiveDecoupleMetrics(
        purchase_rate=0.11,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=90.0,
        return_correlation_vs_standard=0.1,
        overlap_pct_of_defensive=0.2,
        overlap_pct_of_standard=0.15,
    )
    high_roi = DefensiveDecoupleMetrics(
        purchase_rate=0.11,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=105.0,
        return_correlation_vs_standard=0.1,
        overlap_pct_of_defensive=0.2,
        overlap_pct_of_standard=0.15,
    )
    pairwise = {
        "return_correlation": 0.1,
        "overlap_pct_of_defensive": 0.2,
    }
    low_score, _ = compute_roi_recovery_objective_score(low_roi, pairwise)
    high_score, _ = compute_roi_recovery_objective_score(high_roi, pairwise)
    assert high_score > low_score


def test_roi_recovery_penalizes_g_corr_violation() -> None:
    """G-CORR 違反時は ROI が高くてもスコアが下がること."""
    good_corr = DefensiveDecoupleMetrics(
        purchase_rate=0.11,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=102.0,
        return_correlation_vs_standard=0.1,
        overlap_pct_of_defensive=0.2,
        overlap_pct_of_standard=0.15,
    )
    bad_corr = DefensiveDecoupleMetrics(
        purchase_rate=0.11,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=102.0,
        return_correlation_vs_standard=0.9,
        overlap_pct_of_defensive=0.9,
        overlap_pct_of_standard=0.85,
    )
    good_score, good_detail = compute_roi_recovery_objective_score(
        good_corr,
        {"return_correlation": 0.1, "overlap_pct_of_defensive": 0.2},
    )
    bad_score, bad_detail = compute_roi_recovery_objective_score(
        bad_corr,
        {"return_correlation": 0.9, "overlap_pct_of_defensive": 0.9},
    )
    assert good_score > bad_score
    assert good_detail["g_corr_met"] is True
    assert bad_detail["g_corr_met"] is False


def test_knobs_to_trial_params_roundtrip_keys() -> None:
    """knobs → trial params に主要キーが含まれること."""
    knobs = _sample_knobs()
    params = defensive_decouple_knobs_to_trial_params(knobs)
    assert params["def_milp_base"] == knobs.milp_base
    assert params["def_gamble_min_eri_extra"] == knobs.gamble_min_eri_extra


def test_threshold_constants() -> None:
    """G-CORR 閾値が postpurchase gate と一致すること."""
    assert CORR_THRESHOLD == 0.4
    assert OVERLAP_THRESHOLD == 0.4


def test_g_corr_violated_detects_overlap_and_corr() -> None:
    """overlap≥40% または |corr|≥0.4 で G-CORR 違反となること."""
    assert g_corr_violated({"return_correlation": 0.5, "overlap_pct_of_defensive": 0.1}) is True
    assert g_corr_violated({"return_correlation": 0.1, "overlap_pct_of_defensive": 0.5}) is True
    assert g_corr_violated({"return_correlation": 0.1, "overlap_pct_of_defensive": 0.2}) is False


def test_hard_g_corr_reject_returns_fixed_bad_score() -> None:
    """hard_g_corr_reject 時は G-CORR 違反 trial が -1e9 となること."""
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=0.11,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=120.0,
        return_correlation_vs_standard=0.9,
        overlap_pct_of_defensive=0.9,
        overlap_pct_of_standard=0.85,
    )
    score, detail = compute_roi_recovery_objective_score(
        metrics,
        {"return_correlation": 0.9, "overlap_pct_of_defensive": 0.9},
        hard_g_corr_reject=True,
    )
    assert score == HARD_G_CORR_REJECT_SCORE
    assert detail["hard_g_corr_reject"] is True
