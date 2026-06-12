"""tactic_stake_policy / AC-06, AC-07 の単体テスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.tactic_stake_policy import _scale_down_to_budget, apply_tactic_stake_policy
from vanguard.models.prediction import PredictionTicket
from vanguard.services.tactic_profile import (
    apply_tactic_profile_to_portfolio_params,
    get_tactic_profile,
    resolve_max_tickets,
    resolve_per_ticket_cap_jpy,
)


def _ticket(*, horse_number: int, bet: int) -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=horse_number,
        horse_name=f"H{horse_number}",
        bet_type="wide",
        horse_number_2=horse_number + 1,
        confidence=0.15,
        expected_return_index=1.10,
        recommended_bet_unit=bet,
    )


def test_none_mode_caps_per_ticket_without_expansion() -> None:
    """AC-07: 分散 none は 1 点 cap のみ適用し拡大しない."""
    base = PortfolioParams(max_bet_per_race=2400, kelly_max_bet_per_ticket=5000)
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")
    profile = get_tactic_profile("diversify")
    assert profile is not None
    b_disp = params.single_race_max_bet_per_race
    per_ticket_cap = resolve_per_ticket_cap_jpy(profile=profile, b_disp=b_disp)
    assert b_disp == 2400
    assert per_ticket_cap == 240
    assert resolve_max_tickets(profile=profile, b_disp=b_disp) == 24

    tickets = [_ticket(horse_number=1, bet=2000), _ticket(horse_number=3, bet=2000)]
    result = apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile)
    assert result.stake_scaling_applied is False
    assert all(ticket.recommended_bet_unit <= 240 for ticket in result.tickets)
    assert sum(ticket.recommended_bet_unit for ticket in result.tickets) <= b_disp


def test_diversify_does_not_thicken_per_ticket_when_underutilized() -> None:
    """分散: 合計が低くても 1 点あたりの stake は Kelly/cap のまま維持する."""
    base = PortfolioParams(max_bet_per_race=1500, kelly_max_bet_per_ticket=500)
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")
    profile = get_tactic_profile("diversify")
    assert profile is not None
    tickets = [_ticket(horse_number=1, bet=200), _ticket(horse_number=3, bet=200)]
    result = apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile)
    assert result.stake_scaling_applied is False
    assert [ticket.recommended_bet_unit for ticket in result.tickets] == [100, 100]


def test_none_mode_scales_down_when_over_budget() -> None:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_max_bet_per_race=3000,
        single_race_stake_scaling_mode="none",
        kelly_max_bet_per_ticket=5000,
    )
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    profile = get_tactic_profile("conservative")
    assert profile is not None
    tickets = [
        _ticket(horse_number=1, bet=2000),
        _ticket(horse_number=3, bet=2000),
        _ticket(horse_number=5, bet=2000),
        _ticket(horse_number=7, bet=2000),
    ]
    result = apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile)
    assert result.stake_scaling_applied is True
    assert sum(ticket.recommended_bet_unit for ticket in result.tickets) <= params.single_race_max_bet_per_race


def test_moderate_mode_does_not_thicken_per_ticket() -> None:
    """moderate でも 1 点あたりの stake は拡大しない (予算消化は選抜層)."""
    base = PortfolioParams(max_bet_per_race=5000, kelly_max_bet_per_ticket=5000)
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    profile = get_tactic_profile("conservative")
    assert profile is not None
    assert params.single_race_stake_scaling_mode == "moderate"

    tickets = [_ticket(horse_number=1, bet=200), _ticket(horse_number=3, bet=200)]
    result = apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile)
    assert result.stake_scaling_applied is False
    assert [ticket.recommended_bet_unit for ticket in result.tickets] == [200, 200]


def test_stake_policy_uses_b_disp_not_cover_extra() -> None:
    """AC-06: カバー上乗せ設定があっても B_disp を scaling 基準とする."""
    params = PortfolioParams(
        max_bet_per_race=5000,
        single_race_max_bet_per_race=5000,
        single_race_stake_scaling_mode="none",
        single_race_cover_pass_enabled=True,
        single_race_cover_pass_extra_budget_jpy=1000,
        kelly_max_bet_per_ticket=5000,
    )
    profile = get_tactic_profile("diversify")
    assert profile is not None
    tickets = [_ticket(horse_number=1, bet=3000)]
    result = apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile)
    assert result.b_disp == 5000
    assert sum(ticket.recommended_bet_unit for ticket in result.tickets) <= 5000


def test_g8_scale_down_to_budget_does_not_exceed_b_disp() -> None:
    """§G-8 / M-12: 1000 円 x 5 券 · b_disp=300 → 合計 ≤ 300 (100 円下駄で超過しない)."""
    tickets = [_ticket(horse_number=i, bet=1000) for i in range(1, 6)]
    scaled, applied = _scale_down_to_budget(
        tickets,
        b_disp=300,
        per_ticket_cap=1000,
        kelly_max=1000,
    )
    assert applied is True
    assert sum(ticket.recommended_bet_unit for ticket in scaled) <= 300


def test_g8_scale_down_drops_tickets_below_100_yen() -> None:
    """§G-8 / M-12: 縮小後 100 円未満の券は除外され、合計が b_disp を超えない."""
    tickets = [_ticket(horse_number=1, bet=1000), _ticket(horse_number=2, bet=1000)]
    scaled, applied = _scale_down_to_budget(
        tickets,
        b_disp=150,
        per_ticket_cap=1000,
        kelly_max=1000,
    )
    assert applied is True
    assert all(ticket.recommended_bet_unit >= 100 for ticket in scaled)
    assert sum(ticket.recommended_bet_unit for ticket in scaled) <= 150
