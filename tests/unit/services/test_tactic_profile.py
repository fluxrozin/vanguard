"""TacticProfile v2 / v3 O1-a Delta · O1-b 四戦術写像の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.tactic_profile import (
    Q4_SEALED_TACTICS,
    TACTIC_DELTAS,
    TACTIC_PROFILES,
    ProTacticKey,
    apply_tactic_delta,
    apply_tactic_profile_to_portfolio_params,
    build_tactic_profile_snapshot,
    extract_standard_surface,
    get_tactic_delta,
    get_tactic_profile,
    is_tactic_sealed_for_q4,
    resolve_budget,
    resolve_max_tickets,
    resolve_max_tickets_from_delta,
    resolve_per_ticket_cap_jpy,
    resolve_pro_race_tactic_for_execution,
    resolve_tactic_portfolio_params,
    resolve_tactic_portfolio_params_for_snapshot,
    tactic_delta_forbidden_portfolio_fields_unchanged,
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
        ("conservative", 1900, 3),
        ("diversify", 5000, 25),
        ("diversify", 2400, 12),
        ("aggressive", 5000, 14),
        ("gamble", 5000, 15),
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
    assert merged.single_race_max_bet_per_race == 1900
    assert merged.single_race_max_tickets_total == 3
    assert merged.w_win == 0.0
    assert merged.w_show == pytest.approx(0.72)
    assert merged.single_race_min_expected_return_index == pytest.approx(1.23)
    assert merged.single_race_stake_scaling_mode == "moderate"


def test_apply_gamble_uses_milp_selector() -> None:
    """v2 aggressive 相当は gamble (勝負) = MILP."""
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="gamble")
    assert merged.single_race_max_tickets_total == 15
    assert merged.single_race_selector_mode == "milp"
    assert merged.w_win == pytest.approx(0.45)
    assert merged.single_race_objective_or_hit_weight == 0.0


def test_apply_aggressive_uses_greedy_max_participation() -> None:
    """v3 積極は greedy + max_participation 重み."""
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="aggressive")
    assert merged.single_race_max_tickets_total == 14
    assert merged.single_race_selector_mode == "greedy"
    assert merged.w_win == pytest.approx(0.42)
    assert merged.w_quinella == pytest.approx(0.38)
    assert merged.w_wide == 0.0
    assert merged.single_race_min_distinct_horses == 2
    assert merged.single_race_objective_ticket_count_weight == pytest.approx(0.30)
    assert merged.single_race_min_expected_return_index == pytest.approx(1.01)


def test_gamble_differs_from_new_aggressive() -> None:
    gamble = TACTIC_PROFILES["gamble"]
    aggressive = TACTIC_PROFILES["aggressive"]
    assert gamble.selector_mode == "milp"
    assert aggressive.selector_mode == "greedy_marginal"
    assert gamble.objective_mode == "max_expected_profit"
    assert aggressive.objective_mode == "max_participation"
    assert gamble.bet_type_weights["exacta"] > aggressive.bet_type_weights["exacta"]
    assert gamble.bet_type_weights["win"] > aggressive.bet_type_weights["win"]
    assert aggressive.bet_type_weights["quinella"] > gamble.bet_type_weights["quinella"]


def test_resolve_pro_race_tactic_for_execution_v2_snapshot_maps_aggressive_to_gamble() -> None:
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v2") == "gamble"
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v3") == "aggressive"
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version=None) == "aggressive"
    assert resolve_pro_race_tactic_for_execution("conservative", tactic_profile_version="v2") == "conservative"


def test_resolve_tactic_portfolio_params_for_snapshot_v2_aggressive_equals_gamble(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "1")
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    via_snapshot = resolve_tactic_portfolio_params_for_snapshot(
        params=base,
        pro_race_tactic="aggressive",
        tactic_profile_version="v2",
    )
    via_gamble = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="gamble")
    assert via_snapshot.model_dump() == via_gamble.model_dump()


def test_apply_conservative_b0_100_ac10() -> None:
    base = PortfolioParams(max_bet_per_race=100, single_race_min_expected_return_index=1.03)
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 38
    assert merged.single_race_max_tickets_total >= 1


def test_q4_diversify_sealed() -> None:
    assert is_tactic_sealed_for_q4("diversify") is True
    assert is_tactic_sealed_for_q4("conservative") is False
    assert "diversify" in Q4_SEALED_TACTICS


def test_build_tactic_profile_snapshot() -> None:
    profile = TACTIC_PROFILES["diversify"]
    snap = build_tactic_profile_snapshot(profile=profile, b_0=5000)
    assert snap["tactic_profile_version"] == "v3"
    assert snap["b_disp"] == 5000
    assert snap["max_tickets"] == 25
    assert snap["cover_pass_enabled"] is False


def test_get_tactic_profile_none_for_standard() -> None:
    assert get_tactic_profile("standard") is None
    assert get_tactic_delta("standard") is None
    assert get_tactic_profile("gamble") is not None
    assert get_tactic_delta("gamble") is not None


def test_tactic_deltas_cover_v2_profiles() -> None:
    for key in TACTIC_PROFILES:
        delta = TACTIC_DELTAS[key]
        assert delta.tactic == key
        assert delta.budget_ratio == TACTIC_PROFILES[key].budget_ratio


def test_extract_standard_surface_overlays_b0() -> None:
    base = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    standard = extract_standard_surface(base)
    assert standard.max_bet_per_race == 5000
    assert standard.single_race_max_bet_per_race == 5000
    assert standard.ev_threshold_win == base.ev_threshold_win
    assert standard.kelly_fraction == base.kelly_fraction


def test_extract_standard_surface_skips_overlay_when_b0_zero() -> None:
    base = PortfolioParams(max_bet_per_race=0, single_race_max_bet_per_race=3000)
    standard = extract_standard_surface(base)
    assert standard.single_race_max_bet_per_race == 3000


def test_resolve_tactic_portfolio_params_null_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "1")
    base = PortfolioParams(max_bet_per_race=5000)
    assert resolve_tactic_portfolio_params(params=base, pro_race_tactic=None) is base


@pytest.mark.parametrize("tactic", ["conservative", "diversify", "aggressive", "gamble"])
def test_apply_tactic_delta_matches_apply_tactic_profile(
    tactic: ProTacticKey,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "1")
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        ev_threshold_win=0.01,
        kelly_fraction=0.25,
    )
    via_profile = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic=tactic)
    standard = extract_standard_surface(base)
    via_delta = apply_tactic_delta(standard=standard, delta=TACTIC_DELTAS[tactic])
    assert via_delta.model_dump() == via_profile.model_dump()


@pytest.mark.parametrize("tactic", ["conservative", "diversify", "aggressive", "gamble"])
def test_apply_tactic_delta_preserves_forbidden_fields(
    tactic: ProTacticKey,
) -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        kelly_fraction=0.25,
        staking_mode="fractional_kelly",
        decision_score_threshold=0.42,
    )
    standard = extract_standard_surface(base)
    resolved = apply_tactic_delta(standard=standard, delta=TACTIC_DELTAS[tactic])
    assert tactic_delta_forbidden_portfolio_fields_unchanged(standard=standard, resolved=resolved)
    assert resolved.kelly_fraction == pytest.approx(0.25)
    assert resolved.staking_mode == "fractional_kelly"
    assert resolved.decision_score_threshold == pytest.approx(0.42)


def test_resolve_max_tickets_from_delta_matches_profile() -> None:
    profile = TACTIC_PROFILES["diversify"]
    delta = TACTIC_DELTAS["diversify"]
    b_disp = 5000
    assert resolve_max_tickets_from_delta(delta=delta, b_disp=b_disp) == resolve_max_tickets(
        profile=profile,
        b_disp=b_disp,
    )
