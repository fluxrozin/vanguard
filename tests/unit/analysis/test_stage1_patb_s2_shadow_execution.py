"""PATB-S2 Shadow 実行ヘルパーのユニットテスト."""

from __future__ import annotations

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import DeployDefensiveDecoupleKnobs
from vanguard.analysis.stage1_deploy_remediation import DeployPortfolioLevers, DeployRaceGateParams
from vanguard.analysis.stage1_patb_s2_shadow_execution import (
    apply_bet_type_profile_to_knobs,
    summarize_patb_s2_run,
)


def _sample_knobs() -> DeployDefensiveDecoupleKnobs:
    return DeployDefensiveDecoupleKnobs(
        milp_base="gamble_sparse",
        wide_policy="orthogonal_profile",
        min_expected_return_index=1.04,
        max_tickets_total=3,
        min_odds_wide=4.5,
        gamble_min_eri_extra=0.08,
        race_gates=DeployRaceGateParams(),
        portfolio_levers=DeployPortfolioLevers(bet_type_profile="default"),
        selector_mode="milp",
        or_hit_weight=0.0,
    )


def test_apply_bet_type_profile_to_knobs() -> None:
    knobs = _sample_knobs()
    updated = apply_bet_type_profile_to_knobs(knobs, "exacta_only")
    assert updated.portfolio_levers.bet_type_profile == "exacta_only"
    assert updated.milp_base == knobs.milp_base


def test_summarize_patb_s2_run_detects_d1_pass() -> None:
    summary = summarize_patb_s2_run(
        design_id="S2-D1",
        artifacts={
            "gate_recovery": {
                "best_trial": {
                    "defensive_metrics": {
                        "overall_recovery_rate_pct": 101.2,
                        "purchase_rate": 0.12,
                        "n_bets": 500,
                    }
                }
            }
        },
    )
    assert summary["d1_roi_ge_100"] is True
    assert summary["max_roi_pct"] == 101.2


def test_summarize_patb_s2_run_rejects_sparse_high_roi() -> None:
    summary = summarize_patb_s2_run(
        design_id="S2-D1",
        artifacts={
            "roi_recovery": {
                "best_trial": {
                    "detail": {"roi_pct": 164.6, "purchase_rate": 0.026},
                }
            },
            "full_window": {
                "defensive_vs_standard": {
                    "metrics": {
                        "recovery_rate_pct": 130.0,
                        "purchase_rate": 0.0002,
                        "n_bets": 1,
                    }
                }
            },
            "gate_recovery": {
                "best_trial": {
                    "defensive_metrics": {
                        "overall_recovery_rate_pct": 130.0,
                        "purchase_rate": 0.0002,
                        "n_bets": 1,
                    }
                }
            },
        },
    )
    assert summary["d1_roi_ge_100"] is False
    assert summary["verdict"] == "s2_r_rejected_candidate"


def test_summarize_patb_s2_run_detects_d1_fail() -> None:
    summary = summarize_patb_s2_run(
        design_id="S2-D2",
        artifacts={
            "gate": {
                "best_trial": {
                    "roi_pct": 88.5,
                }
            }
        },
    )
    assert summary["d1_roi_ge_100"] is False
    assert summary["verdict"] == "s2_r_rejected_candidate"
