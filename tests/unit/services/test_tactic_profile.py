"""TacticProfile v2 / v3 O1-a Delta · O1-b 四戦術写像の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import ProRaceTactic
from vanguard.services.tactic_profile import (
    Q4_SEALED_TACTICS,
    TACTIC_DELTAS,
    TACTIC_PROFILES,
    ProTacticKey,
    SealedProRaceTacticError,
    apply_conservative_wide_odds_v1,
    apply_defensive_s2_u4,
    apply_diversified_compound_v1,
    apply_standard_psych_v1,
    apply_standard_psych_v2_participation,
    apply_standard_wide_exclude_u4,
    apply_tactic_delta,
    apply_tactic_profile_to_portfolio_params,
    assert_pro_race_tactic_not_sealed,
    build_tactic_profile_snapshot,
    extract_standard_surface,
    get_q4_sealed_pro_race_tactics_for_ui,
    get_tactic_delta,
    get_tactic_profile,
    is_tactic_sealed_for_q4,
    resolve_budget,
    resolve_max_tickets,
    resolve_max_tickets_from_delta,
    resolve_per_ticket_cap_jpy,
    resolve_pro_race_tactic_canonical,
    resolve_pro_race_tactic_for_execution,
    resolve_standard_pro_race_params,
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
        ("diversify", 5000, 38),
        ("diversify", 2400, 24),
        ("aggressive", 5000, 19),
        ("gamble", 5000, 15),
    ],
)
def test_resolve_max_tickets(tactic: ProTacticKey, b_disp: int, expected_tickets: int) -> None:
    profile = TACTIC_PROFILES[tactic]
    assert resolve_max_tickets(profile=profile, b_disp=b_disp) == expected_tickets


def test_resolve_per_ticket_cap_diversify_5000() -> None:
    profile = TACTIC_PROFILES["diversify"]
    assert resolve_per_ticket_cap_jpy(profile=profile, b_disp=5000) == 500


def test_resolve_per_ticket_cap_diversify_2400() -> None:
    profile = TACTIC_PROFILES["diversify"]
    assert resolve_per_ticket_cap_jpy(profile=profile, b_disp=2400) == 240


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
    assert merged.single_race_max_tickets_total == 38
    assert merged.single_race_objective_or_hit_weight == pytest.approx(0.56)
    assert merged.single_race_objective_ticket_count_weight == pytest.approx(0.46)
    assert merged.w_wide == pytest.approx(0.39)
    assert merged.single_race_min_distinct_horses == 3
    assert merged.single_race_stake_scaling_mode == "none"
    assert merged.single_race_selector_mode == "greedy"
    assert merged.min_odds_wide == pytest.approx(2.5)
    assert merged.wide_min_odds_exclude_enabled is True
    assert merged.ev_threshold_wide == pytest.approx(0.10)


def test_apply_diversified_compound_v1_not_applied_to_other_tactics() -> None:
    """分散以外の戦術には compound v1 が付かないこと."""
    base = PortfolioParams(max_bet_per_race=5000)
    for tactic in ("conservative", "aggressive", "gamble"):
        merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic=tactic)  # type: ignore[arg-type]
        if tactic == "conservative":
            assert merged.min_odds_wide == pytest.approx(3.0)
        else:
            assert merged.wide_min_odds_exclude_enabled is False


def test_apply_conservative_scales_budget_and_tickets() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        ev_threshold_show=0.025,
        ev_threshold_wide=0.097,
    )
    merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 1900
    assert merged.single_race_max_tickets_total == 3
    assert merged.w_win == 0.0
    assert merged.w_show == pytest.approx(0.72)
    assert merged.single_race_min_expected_return_index == pytest.approx(1.18)
    assert merged.ev_threshold_show == pytest.approx(0.065)
    assert merged.ev_threshold_wide == pytest.approx(0.157)
    assert merged.single_race_min_total_expected_profit_jpy == 45
    assert merged.single_race_stake_scaling_mode == "moderate"
    assert merged.min_odds_wide == pytest.approx(3.0)
    assert merged.wide_min_odds_exclude_enabled is True


def test_conservative_wide_odds_v1_not_applied_to_other_tactics() -> None:
    """保守以外の戦術には conservative min_odds_wide v1 が付かないこと."""
    base = PortfolioParams(max_bet_per_race=5000)
    for tactic in ("aggressive", "gamble"):
        merged = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic=tactic)  # type: ignore[arg-type]
        assert merged.wide_min_odds_exclude_enabled is False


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
    assert merged.single_race_max_tickets_total == 19
    assert merged.single_race_selector_mode == "greedy"
    assert merged.w_win == pytest.approx(0.28)
    assert merged.w_show == pytest.approx(0.22)
    assert merged.w_wide == pytest.approx(0.18)
    assert merged.w_quinella == pytest.approx(0.18)
    assert merged.single_race_min_distinct_horses == 1
    assert merged.single_race_objective_ticket_count_weight == pytest.approx(0.48)
    assert merged.single_race_min_expected_return_index == pytest.approx(0.97)
    assert merged.single_race_min_total_expected_profit_jpy == 0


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


def test_resolve_pro_race_tactic_canonical_maps_focus_to_gamble() -> None:
    """U4 正本キー focus は実行時 gamble_v1 へ解決する."""
    assert resolve_pro_race_tactic_canonical("focus") == "gamble"
    assert resolve_pro_race_tactic_canonical("gamble") == "gamble"
    assert resolve_pro_race_tactic_for_execution("focus", tactic_profile_version="v3") == "gamble"


def test_apply_focus_equals_gamble_profile() -> None:
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    via_focus = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="focus")  # type: ignore[arg-type]
    via_gamble = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="gamble")
    assert via_focus.model_dump() == via_gamble.model_dump()


def test_resolve_pro_race_tactic_for_execution_v2_snapshot_maps_aggressive_to_gamble() -> None:
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v2") == "gamble"
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version="v3") == "aggressive"
    assert resolve_pro_race_tactic_for_execution("aggressive", tactic_profile_version=None) == "aggressive"
    assert resolve_pro_race_tactic_for_execution("conservative", tactic_profile_version="v2") == "conservative"


def test_resolve_tactic_portfolio_params_for_snapshot_v2_aggressive_equals_gamble() -> None:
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


def test_conservative_entry_gates_stricter_than_aggressive() -> None:
    """保守は積極より参戦しきい値が厳しく、四戦術中の最少参戦を狙う."""
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    conservative = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    aggressive = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="aggressive")
    assert conservative.single_race_min_expected_return_index > aggressive.single_race_min_expected_return_index
    assert conservative.ev_threshold_show > aggressive.ev_threshold_win
    assert conservative.single_race_min_total_expected_profit_jpy > aggressive.single_race_min_total_expected_profit_jpy


def test_q4_diversify_unsealed() -> None:
    assert is_tactic_sealed_for_q4("diversify") is False
    assert is_tactic_sealed_for_q4("conservative") is False
    assert "diversify" not in Q4_SEALED_TACTICS


def test_get_q4_sealed_pro_race_tactics_for_ui_maps_gamble_to_focus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.tactic_profile.Q4_SEALED_TACTICS",
        frozenset({"diversify", "gamble"}),
    )
    assert get_q4_sealed_pro_race_tactics_for_ui() == ("diversify", "focus")


def test_assert_pro_race_tactic_not_sealed_rejects_sealed_tactic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.tactic_profile.Q4_SEALED_TACTICS",
        frozenset({"diversify"}),
    )
    with pytest.raises(SealedProRaceTacticError, match="diversify"):
        assert_pro_race_tactic_not_sealed("diversify")


def test_assert_pro_race_tactic_not_sealed_rejects_focus_when_gamble_sealed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.tactic_profile.Q4_SEALED_TACTICS",
        frozenset({"gamble"}),
    )
    with pytest.raises(SealedProRaceTacticError, match="focus"):
        assert_pro_race_tactic_not_sealed("focus")


@pytest.mark.parametrize(
    "tactic",
    ["conservative", "diversify", "aggressive"],
)
def test_assert_pro_race_tactic_not_sealed_rejects_u4_offline_tactic(
    tactic: ProRaceTactic,
) -> None:
    """U4 本線外戦術は predict/dry-run 選択不可であること."""
    with pytest.raises(SealedProRaceTacticError, match="U4 本線外"):
        assert_pro_race_tactic_not_sealed(tactic)


def test_build_tactic_profile_snapshot() -> None:
    profile = TACTIC_PROFILES["diversify"]
    snap = build_tactic_profile_snapshot(profile=profile, b_0=5000)
    assert snap["tactic_profile_version"] == "v3"
    assert snap["b_disp"] == 5000
    assert snap["max_tickets"] == 38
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


def test_resolve_tactic_portfolio_params_null_unchanged() -> None:
    base = PortfolioParams(max_bet_per_race=5000, w_wide=0.2)
    assert resolve_tactic_portfolio_params(params=base, pro_race_tactic=None) is base


def test_apply_standard_wide_exclude_u4_sets_w_wide_zero() -> None:
    base = PortfolioParams(max_bet_per_race=5000, w_wide=0.2)
    resolved = apply_standard_wide_exclude_u4(base)
    assert resolved.w_wide == 0.0


def test_apply_standard_psych_v1_raises_or_hit_and_ticket_floor() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_max_tickets_total=6,
        single_race_min_distinct_horses=1,
        single_race_gate_min_ticket_count=1,
        single_race_objective_or_hit_weight=0.0,
        single_race_objective_ticket_count_weight=0.0,
    )
    resolved = apply_standard_psych_v1(base)
    assert resolved.single_race_objective_or_hit_weight == pytest.approx(0.20)
    assert resolved.single_race_objective_ticket_count_weight == pytest.approx(0.12)
    assert resolved.single_race_min_distinct_horses == 2
    assert resolved.single_race_max_tickets_total == 8
    assert resolved.single_race_gate_min_ticket_count == 2
    assert resolved.single_race_selector_mode == "greedy"


def test_apply_standard_psych_v2_participation_lowers_gate_and_raises_ticket_floor() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_max_tickets_total=6,
        single_race_min_distinct_horses=1,
        single_race_gate_min_ticket_count=2,
        single_race_objective_or_hit_weight=0.0,
        single_race_objective_ticket_count_weight=0.0,
    )
    resolved = apply_standard_psych_v2_participation(base)
    assert resolved.single_race_objective_or_hit_weight == pytest.approx(0.10)
    assert resolved.single_race_objective_ticket_count_weight == pytest.approx(0.22)
    assert resolved.single_race_max_tickets_total == 10
    assert resolved.single_race_gate_min_ticket_count == 1


def test_resolve_standard_pro_race_params_applies_steady_v1() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        w_wide=0.2,
        single_race_max_bet_per_race=3000,
        single_race_max_tickets_total=6,
        single_race_min_expected_return_index=1.03,
        ev_threshold_win=0.01,
    )
    resolved = resolve_standard_pro_race_params(base)
    assert resolved.single_race_max_bet_per_race == 5000
    assert resolved.single_race_objective_or_hit_weight == pytest.approx(0.20)
    assert resolved.single_race_objective_ticket_count_weight == pytest.approx(0.12)
    assert resolved.single_race_selector_mode == "greedy"
    assert resolved.single_race_max_tickets_total >= 8
    assert resolved.single_race_min_distinct_horses >= 2
    assert resolved.ev_threshold_win < 0.01


def test_apply_defensive_s2_u4_overrides() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        min_odds_wide=2.0,
        wide_min_odds_exclude_enabled=False,
    )
    resolved = apply_defensive_s2_u4(base)
    assert resolved.min_odds_wide == 4.0
    assert resolved.wide_min_odds_exclude_enabled is True
    assert resolved.single_race_min_expected_return_index == pytest.approx(1.06)


def test_apply_pro_race_tactic_preset_defensive() -> None:
    from vanguard.services.prediction_service import _apply_pro_race_tactic_preset

    base = PortfolioParams(max_bet_per_race=5000, w_wide=0.2)
    resolved = _apply_pro_race_tactic_preset(params=base, pro_race_tactic="defensive")
    assert resolved.wide_min_odds_exclude_enabled is True
    assert resolved.min_odds_wide == 4.0
    assert resolved.w_wide > 0.0


def test_apply_pro_race_tactic_preset_standard_uses_steady_v1() -> None:
    from vanguard.services.prediction_service import _apply_pro_race_tactic_preset

    base = PortfolioParams(
        max_bet_per_race=5000,
        w_wide=0.2,
        single_race_min_expected_return_index=1.03,
        ev_threshold_win=0.01,
    )
    resolved = _apply_pro_race_tactic_preset(params=base, pro_race_tactic="standard")
    assert resolved.single_race_max_bet_per_race == 5000
    assert resolved.single_race_objective_or_hit_weight == pytest.approx(0.20)
    assert resolved.single_race_selector_mode == "greedy"
    assert resolved.ev_threshold_win < 0.01


@pytest.mark.parametrize("tactic", ["conservative", "diversify", "aggressive", "gamble"])
def test_apply_tactic_delta_matches_apply_tactic_profile(
    tactic: ProTacticKey,
) -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        ev_threshold_win=0.01,
        kelly_fraction=0.25,
    )
    via_profile = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic=tactic)
    standard = extract_standard_surface(base)
    via_delta = apply_tactic_delta(standard=standard, delta=TACTIC_DELTAS[tactic])
    if tactic == "conservative":
        via_delta = apply_conservative_wide_odds_v1(via_delta)
    elif tactic == "diversify":
        via_delta = apply_diversified_compound_v1(via_delta)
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
