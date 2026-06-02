"""experimental_preset_candidate のユニットテスト."""

from __future__ import annotations

from dataclasses import replace

from vanguard.analysis.candidate_v3_tuning import score_candidate_experiment_metrics
from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_STANDARD_V1,
    CANDIDATE_STANDARD_V2,
    CANDIDATE_V3_TUNING,
    apply_candidate_standard_v1,
    apply_candidate_standard_v2,
    apply_candidate_standard_v3,
    apply_candidate_tuning,
    apply_ev_threshold_shift,
    resolve_candidate_max_tickets,
    resolve_candidate_v2_max_tickets,
    sync_candidate_from_budget,
    sync_candidate_v2_from_budget,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams


def test_resolve_candidate_v2_max_tickets_slides_with_budget() -> None:
    assert resolve_candidate_v2_max_tickets(3000) == 7
    assert resolve_candidate_v2_max_tickets(5000) == 12
    assert resolve_candidate_v2_max_tickets(1500) == 3


def test_resolve_candidate_v3_max_tickets_at_3000() -> None:
    assert resolve_candidate_max_tickets(3000, tuning=CANDIDATE_V3_TUNING) == 8


def test_apply_candidate_standard_v2_default_budget_3000() -> None:
    out = apply_candidate_standard_v2(PortfolioParams())
    assert out.single_race_max_bet_per_race == 3000
    assert out.single_race_max_tickets_total == 7
    assert out.kelly_max_bet_per_ticket == 400


def test_apply_candidate_standard_v3_kelly_linked_to_budget() -> None:
    out = apply_candidate_standard_v3(PortfolioParams())
    assert out.single_race_max_bet_per_race == 3000
    assert out.single_race_max_tickets_total == 8
    assert out.single_race_gate_min_ticket_count == 4
    assert out.single_race_min_total_expected_profit_jpy == 800.0
    assert out.kelly_max_bet_per_ticket == 375
    assert out.kelly_fraction == 0.2


def test_sync_candidate_v2_from_budget_after_normalize() -> None:
    base = apply_candidate_standard_v2(PortfolioParams())
    synced = sync_candidate_v2_from_budget(
        base.model_copy(update={"single_race_max_bet_per_race": 5000, "max_bet_per_race": 5000})
    )
    assert synced.single_race_max_tickets_total == 12
    assert synced.single_race_max_bet_per_race == 5000


def test_sync_candidate_from_budget_v3_tuning() -> None:
    base = apply_candidate_standard_v3(PortfolioParams())
    synced = sync_candidate_from_budget(
        base.model_copy(update={"single_race_max_bet_per_race": 5000, "max_bet_per_race": 5000}),
        CANDIDATE_V3_TUNING,
    )
    assert synced.single_race_max_tickets_total == 14


def test_apply_candidate_standard_v1_fixed_cap() -> None:
    out = apply_candidate_standard_v1(PortfolioParams())
    assert out.single_race_max_bet_per_race == CANDIDATE_STANDARD_V1.race_budget_jpy
    assert out.single_race_max_tickets_total == CANDIDATE_STANDARD_V1.target_tickets_max
    assert out.single_race_selector_mode == "greedy"


def test_v2_slot_metadata() -> None:
    assert CANDIDATE_STANDARD_V2.ticket_slot_jpy == 400


def test_score_prunes_low_utilization() -> None:
    from vanguard.analysis.candidate_v3_tuning import score_candidate_experiment_metrics

    low_util = score_candidate_experiment_metrics(
        {
            "available": True,
            "roi": 0.95,
            "max_drawdown": -0.5,
            "mean_tickets_per_bet_race": 7.0,
            "mean_budget_utilization": 0.55,
            "pct_races_in_target_tickets": 0.5,
        }
    )
    ok_util = score_candidate_experiment_metrics(
        {
            "available": True,
            "roi": 0.95,
            "max_drawdown": -0.5,
            "mean_tickets_per_bet_race": 7.0,
            "mean_budget_utilization": 0.82,
            "pct_races_in_target_tickets": 0.5,
        }
    )
    assert ok_util > low_util


def test_apply_ev_threshold_shift_offsets_all_bet_types() -> None:
    base = PortfolioParams()
    shifted = apply_ev_threshold_shift(base, -0.03)
    assert shifted.ev_threshold_win == base.ev_threshold_win - 0.03
    assert shifted.ev_threshold_trifecta == base.ev_threshold_trifecta - 0.03


def test_apply_candidate_tuning_min_expected_profit() -> None:
    tuning = replace(CANDIDATE_V3_TUNING, min_total_expected_profit_jpy=500.0)
    out = apply_candidate_tuning(PortfolioParams(), tuning, default_budget_jpy=3000)
    assert out.single_race_min_total_expected_profit_jpy == 500.0


def test_score_rebalance_prefers_more_races_and_shallower_dd() -> None:
    from vanguard.analysis.candidate_v3_tuning import score_candidate_experiment_metrics

    base = {
        "available": True,
        "roi": 1.012,
        "mean_tickets_per_bet_race": 6.0,
        "mean_budget_utilization": 0.80,
        "pct_races_in_target_tickets": 0.75,
    }
    few_races = score_candidate_experiment_metrics(
        {**base, "max_drawdown": -0.88, "n_races": 220},
        total_oof_races=1000,
        util_target=0.80,
        rebalance=True,
    )
    more_races = score_candidate_experiment_metrics(
        {**base, "max_drawdown": -0.75, "n_races": 380},
        total_oof_races=1000,
        util_target=0.80,
        rebalance=True,
    )
    assert more_races > few_races


def test_score_prefers_in_band_tickets() -> None:
    low = score_candidate_experiment_metrics(
        {
            "available": True,
            "roi": 0.88,
            "max_drawdown": -1.5,
            "mean_tickets_per_bet_race": 3.0,
            "mean_budget_utilization": 0.5,
            "pct_races_in_target_tickets": 0.0,
        }
    )
    mid = score_candidate_experiment_metrics(
        {
            "available": True,
            "roi": 0.88,
            "max_drawdown": -1.5,
            "mean_tickets_per_bet_race": 7.5,
            "mean_budget_utilization": 0.82,
            "pct_races_in_target_tickets": 0.1,
        }
    )
    assert mid > low


def test_apply_candidate_tuning_kelly_fraction_override() -> None:
    from dataclasses import replace

    from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams

    tuning = replace(CandidateTuningParams.v3_defaults(), kelly_fraction=0.15)
    out = apply_candidate_tuning(PortfolioParams(), tuning)
    assert out.kelly_fraction == 0.15
