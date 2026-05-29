"""prediction_service 戦術プリセット適用の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.services import prediction_service as ps
from vanguard.services.tactic_profile import apply_tactic_profile_to_portfolio_params


def test_apply_pro_race_tactic_preset_legacy_diversify_cover_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """flag OFF 時は legacy: 分散でカバー通過 ON であること."""
    monkeypatch.setenv("VANGUARD_TACTIC_PROFILE_V2", "0")
    base = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is True
    assert merged.single_race_cover_pass_extra_budget_jpy >= 1000


def test_apply_pro_race_tactic_preset_v2_diversify_cover_off(monkeypatch: pytest.MonkeyPatch) -> None:
    """flag ON 時は v2: 分散でカバー通過 OFF であること."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=5000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is False
    assert merged.single_race_cover_pass_extra_budget_jpy == 0
    assert merged.single_race_max_tickets_total == 25
    assert merged.single_race_stake_scaling_mode == "none"


def test_apply_pro_race_tactic_preset_v2_conservative_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=1000, single_race_max_bet_per_race=3000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 600
    assert merged.single_race_max_tickets_total == 1


def test_apply_pro_race_tactic_preset_v2_conservative_max_tickets_at_5000(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(max_bet_per_race=5000)
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="conservative")
    assert merged.single_race_max_bet_per_race == 3000
    assert merged.single_race_max_tickets_total == 6


def test_get_pro_race_tactic_budget_caps_v2(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    caps = ps.get_pro_race_tactic_budget_caps(
        params=PortfolioParams(max_bet_per_race=5000),
    )
    assert caps == {
        "standard": 5000,
        "conservative": 3000,
        "diversify": 5000,
        "aggressive": 5000,
    }


def test_resolve_selector_mode_profile_over_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-12: env=milp でも分散は profile の greedy を使う."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    monkeypatch.setenv("VANGUARD_SINGLE_RACE_SELECTOR_MODE", "milp")
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    assert params.single_race_selector_mode == "greedy"
    assert ps._resolve_single_race_selector_mode(params=params, pro_race_tactic="diversify") == "greedy"


def _sample_ticket(*, bet_type: BetType = "wide") -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=1,
        horse_name="H1",
        bet_type=bet_type,
        horse_number_2=2,
        confidence=0.15,
        expected_return_index=1.10,
        recommended_bet_unit=400,
    )


def test_ac03_v2_diversify_skips_cover_append(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-03: v2 分散ではカバー通過を呼ばない."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    tickets = [_sample_ticket()]
    merged = ps._maybe_append_single_race_cover(
        tickets=tickets,
        strategy_mode="single_race_opt",
        candidate_pool=[_sample_ticket(), _sample_ticket(bet_type="quinella")],
        ev_thresholds={
            "win": 1.0,
            "show": 1.0,
            "wide": 1.0,
            "frame_quinella": 1.0,
            "quinella": 1.0,
            "exacta": 1.0,
            "trio": 1.0,
            "trifecta": 1.0,
        },
        params=params.model_copy(
            update={"single_race_cover_pass_enabled": True, "single_race_cover_pass_extra_budget_jpy": 1000}
        ),
        budget_override=None,
        max_tickets_override=None,
        race_id="202601010101",
        pro_race_tactic="diversify",
    )
    assert merged == tickets


def test_ac11_profile_overrides_legacy_cover_on(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-11: legacy override で cover ON でも v2 profile が優先して 0 件."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_cover_pass_enabled=True,
        single_race_cover_pass_extra_budget_jpy=1000,
    )
    merged = ps._apply_pro_race_tactic_preset(params=base, pro_race_tactic="diversify")
    assert merged.single_race_cover_pass_enabled is False
    assert merged.single_race_cover_pass_extra_budget_jpy == 0

    tickets = [_sample_ticket()]
    result = ps._maybe_append_single_race_cover(
        tickets=tickets,
        strategy_mode="single_race_opt",
        candidate_pool=[_sample_ticket(), _sample_ticket(bet_type="quinella")],
        ev_thresholds={
            "win": 1.0,
            "show": 1.0,
            "wide": 1.0,
            "frame_quinella": 1.0,
            "quinella": 1.0,
            "exacta": 1.0,
            "trio": 1.0,
            "trifecta": 1.0,
        },
        params=merged,
        budget_override=None,
        max_tickets_override=None,
        race_id="202601010101",
        pro_race_tactic="diversify",
    )
    assert result == tickets


def test_finalize_budget_uses_b_disp_without_cover_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    """finalize 基準は B_disp のみ (カバー上乗せを含めない)."""
    monkeypatch.setattr(ps, "is_tactic_profile_v2_enabled", lambda: True)
    params = apply_tactic_profile_to_portfolio_params(
        params=PortfolioParams(max_bet_per_race=5000),
        pro_race_tactic="diversify",
    )
    legacy_budget = ps._resolve_live_race_budget_cap(
        params=params.model_copy(
            update={"single_race_cover_pass_enabled": True, "single_race_cover_pass_extra_budget_jpy": 1000}
        ),
        strategy_mode="single_race_opt",
        grade_special_target=False,
        budget_override=None,
    )
    finalize_budget = ps._resolve_finalize_budget_per_race(
        params=params,
        strategy_mode="single_race_opt",
        budget_per_race=legacy_budget,
        budget_override=None,
        pro_race_tactic="diversify",
    )
    assert legacy_budget == 6000
    assert finalize_budget == 5000
