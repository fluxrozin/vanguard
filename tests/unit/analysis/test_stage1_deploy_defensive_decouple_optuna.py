"""stage1_deploy_defensive_decouple_optuna の単体テスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    CORR_THRESHOLD,
    OVERLAP_THRESHOLD,
    DefensiveDecoupleMetrics,
    DeployDefensiveDecoupleKnobs,
    assign_decouple_tier,
    compute_decouple_objective_score,
    defensive_decouple_knobs_from_dict,
    defensive_decouple_knobs_to_dict,
    fpa009_recovery_penalty,
    legacy_copy_penalty,
    only_wide_tickets,
    roi_penalty,
)
from vanguard.analysis.stage1_deploy_remediation import DeployPortfolioLevers, DeployRaceGateParams


def _sample_knobs(**overrides: object) -> DeployDefensiveDecoupleKnobs:
    base = DeployDefensiveDecoupleKnobs(
        milp_base="gamble_sparse",
        wide_policy="orthogonal_profile",
        min_expected_return_index=1.08,
        max_tickets_total=3,
        min_odds_wide=4.0,
        gamble_min_eri_extra=0.06,
        race_gates=DeployRaceGateParams(),
        portfolio_levers=DeployPortfolioLevers(
            normalize_budget_jpy=2500,
            single_race_max_tickets_total=3,
            ev_threshold_bump=0.04,
            bet_type_profile="exacta_only",
        ),
        selector_mode="milp",
        or_hit_weight=0.15,
    )
    data = defensive_decouple_knobs_to_dict(base)
    data.update(overrides)
    return defensive_decouple_knobs_from_dict(data)


def test_only_wide_tickets_filters() -> None:
    """ワイドのみ残す後処理が機能すること."""
    import pandas as pd

    purchased = pd.DataFrame(
        {
            "bet_type": ["wide", "exacta", "wide"],
            "race_id": ["a", "a", "b"],
        }
    )
    filtered = only_wide_tickets(purchased)
    assert len(filtered) == 2
    assert set(filtered["bet_type"].astype(str)) == {"wide"}


def test_lower_correlation_scores_higher() -> None:
    """相関が低いほどスコアが高いこと."""
    knobs = _sample_knobs()
    high_corr = DefensiveDecoupleMetrics(
        purchase_rate=0.08,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=95.0,
        return_correlation_vs_standard=0.9,
        overlap_pct_of_defensive=0.95,
        overlap_pct_of_standard=0.90,
    )
    low_corr = DefensiveDecoupleMetrics(
        purchase_rate=0.08,
        n_bets=40,
        n_races=35,
        recovery_rate_pct=95.0,
        return_correlation_vs_standard=0.1,
        overlap_pct_of_defensive=0.2,
        overlap_pct_of_standard=0.15,
    )
    high_score, _ = compute_decouple_objective_score(high_corr, knobs)
    low_score, _ = compute_decouple_objective_score(low_corr, knobs)
    assert low_score > high_score


def test_decouple_success_at_thresholds() -> None:
    """G-CORR 閾値内かつ FPA009 比非劣化で success になること."""
    knobs = _sample_knobs()
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=0.07,
        n_bets=30,
        n_races=28,
        recovery_rate_pct=93.0,
        return_correlation_vs_standard=0.2,
        overlap_pct_of_defensive=0.3,
        overlap_pct_of_standard=0.25,
    )
    _, success = compute_decouple_objective_score(metrics, knobs)
    assert success is True


def test_assign_decouple_tier_s_when_g_corr_and_roi() -> None:
    """相関・重複・回収率100%超で Tier S であること."""
    metrics = DefensiveDecoupleMetrics(
        purchase_rate=0.08,
        n_bets=30,
        n_races=28,
        recovery_rate_pct=101.0,
        return_correlation_vs_standard=0.2,
        overlap_pct_of_defensive=0.3,
        overlap_pct_of_standard=0.25,
    )
    assert assign_decouple_tier(metrics) == "S"


def test_legacy_copy_penalty_for_standard_wide_exclude() -> None:
    """標準ワイド除外コピー疑いにペナルティが付くこと."""
    knobs = _sample_knobs(
        milp_base="standard_milp_alt",
        wide_policy="legacy_wide_exclude",
    )
    assert legacy_copy_penalty(knobs) > 0.0


def test_knobs_dict_roundtrip() -> None:
    """knobs dict の往復変換が整合すること."""
    knobs = _sample_knobs()
    restored = defensive_decouple_knobs_from_dict(defensive_decouple_knobs_to_dict(knobs))
    assert restored.milp_base == knobs.milp_base
    assert restored.wide_policy == knobs.wide_policy
    assert restored.portfolio_levers.bet_type_profile == knobs.portfolio_levers.bet_type_profile


def test_roi_penalty_zero_at_target() -> None:
    """回収率が目標以上なら ROI ペナルティ 0 であること."""
    assert roi_penalty(105.0) == 0.0
    assert roi_penalty(90.0) > 0.0


def test_fpa009_recovery_penalty_below_baseline() -> None:
    """FPA009 守備ベースライン未達でペナルティが付くこと."""
    assert fpa009_recovery_penalty(80.0) > 0.0
    assert fpa009_recovery_penalty(95.0) == 0.0


def test_threshold_constants_match_postpurchase_gate() -> None:
    """G-CORR 閾値が購入後ゲート Optuna と一致すること."""
    assert CORR_THRESHOLD == 0.4
    assert OVERLAP_THRESHOLD == 0.4
