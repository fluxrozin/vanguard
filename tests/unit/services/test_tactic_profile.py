"""TacticProfile v2 写像の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactic_profile import (
    TACTIC_PROFILES,
    ProTacticKey,
    apply_tactic_profile_to_portfolio_params,
    build_tactic_profile_snapshot,
    get_tactic_profile,
    resolve_budget,
    resolve_max_tickets,
    resolve_per_ticket_cap_jpy,
)


@pytest.mark.parametrize(
    ("b_0", "ratio", "expected"),
    [
        (5000, 1.0, 5000),
        (5000, 0.6, 3000),
        (2400, 1.0, 2400),
        (100, 0.6, 60),
    ],
)
def test_resolve_budget(b_0: int, ratio: float, expected: int) -> None:
    assert resolve_budget(b_0=b_0, budget_ratio=ratio) == expected


@pytest.mark.parametrize(
    ("tactic", "b_disp", "expected_tickets"),
    [
        ("conservative", 3000, 6),
        ("diversify", 5000, 25),
        ("diversify", 2400, 12),
        ("aggressive", 5000, 15),
    ],
)
def test_resolve_max_tickets(tactic: ProTacticKey, b_disp: int, expected_tickets: int) -> None:
    profile = TACTIC_PROFILES[tactic]
    assert resolve_max_tickets(profile=profile, b_disp=b_disp) == expected_tickets


def test_resolve_per_ticket_cap_diversify_5000() -> None:
    profile = TACTIC_PROFILES["diversify"]
    assert resolve_per_ticket_cap_jpy(profile=profile, b_disp=5000) == 1250


def test_resolve_per_ticket_cap_diversify_2400() -> None:
    profile = TACTIC_PROFILES["diversify"]
    assert resolve_per_ticket_cap_jpy(profile=profile, b_disp=2400) == 600


def test_diversify_profile_cover_pass_disabled() -> None:
    profile = get_tactic_profile("diversify")
    assert profile is not None
    assert profile.cover_pass_enabled is False
    assert profile.stake_scaling_mode == "none"
    assert profile.min_distinct_horses == 3


def test_apply_diversify_writes_v2_objective_weights() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        single_race_objective_or_hit_weight=0.0,
    )
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is False
    assert merged.single_race_cover_pass_extra_budget_jpy == 0
    assert merged.single_race_max_bet_per_race == 5000
    assert merged.single_race_max_tickets_total == 25
    assert merged.single_race_objective_or_hit_weight == pytest.approx(0.55)
    assert merged.single_race_objective_ticket_count_weight == pytest.approx(0.35)
    assert merged.w_wide == pytest.approx(0.39)
    assert merged.single_race_min_distinct_horses == 3
    assert merged.single_race_stake_scaling_mode == "none"
    assert merged.single_race_selector_mode == "greedy"


def test_apply_conservative_scales_budget_and_tickets() -> None:
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 3000
    assert merged.single_race_max_tickets_total == 6
    assert merged.w_win == 0.0
    assert merged.w_show == pytest.approx(0.48)
    assert merged.single_race_min_expected_return_index == pytest.approx(1.08)
    assert merged.single_race_stake_scaling_mode == "moderate"


def test_apply_aggressive_uses_milp_selector() -> None:
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="aggressive")
    assert merged.single_race_max_tickets_total == 15
    assert merged.single_race_selector_mode == "milp"
    assert merged.w_win == pytest.approx(0.45)
    assert merged.single_race_objective_or_hit_weight == 0.0


def test_apply_conservative_b0_100_ac10() -> None:
    base = PortfolioParams(max_bet_per_race=100, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 60
    assert merged.single_race_max_tickets_total >= 1


def test_build_tactic_profile_snapshot() -> None:
    profile = TACTIC_PROFILES["diversify"]
    snap = build_tactic_profile_snapshot(profile=profile, b_0=5000)
    assert snap["tactic_profile_version"] == "v2"
    assert snap["b_disp"] == 5000
    assert snap["max_tickets"] == 25
    assert snap["cover_pass_enabled"] is False


def test_get_tactic_profile_none_for_standard() -> None:
    assert get_tactic_profile("standard") is None
    assert get_tactic_profile("gamble") is None
