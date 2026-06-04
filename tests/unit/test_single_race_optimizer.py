"""single_race_optimizer のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_optimizer import (
    _or_hit_probability,
    optimize_single_race_tickets,
    optimize_single_race_tickets_milp,
    scale_single_race_selected_stakes,
    scale_single_race_selected_stakes_to_util_target,
)
from vanguard.models.prediction import BetType, PredictionTicket


def _ticket(
    *,
    horse_number: int,
    eri: float,
    bet: int,
    bet_type: BetType = "win",
    confidence: float = 0.5,
) -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=horse_number,
        horse_name=f"H{horse_number}",
        bet_type=bet_type,
        confidence=confidence,
        expected_return_index=eri,
        recommended_bet_unit=bet,
    )


def test_single_race_objective_and_gate_are_applied() -> None:
    params = PortfolioParams(
        single_race_max_bet_per_race=300,
        single_race_max_tickets_total=3,
        single_race_max_tickets_per_bet_type=3,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
        single_race_objective_profit_sum_weight=1.0,
        single_race_objective_profit_median_weight=2.0,
        single_race_objective_profit_p10_weight=3.0,
        single_race_objective_ticket_count_weight=10.0,
        single_race_objective_concentration_penalty_weight=1.0,
        single_race_gate_min_ticket_count=2,
        single_race_gate_min_profit_p10_jpy=5.0,
        single_race_gate_max_concentration_share=1.0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.10, bet=100),
        _ticket(horse_number=2, eri=1.05, bet=100),
        _ticket(horse_number=3, eri=1.01, bet=100),
    ]
    result = optimize_single_race_tickets(candidates=candidates, params=params)
    assert result.ticket_count == 3
    assert result.expected_profit_sum > 0
    assert result.objective_score != pytest.approx(result.expected_profit_sum)
    assert result.gate_passed is False
    assert "single_race_gate_min_profit_p10_jpy" in result.gate_reasons
    assert result.tickets == []


def test_or_hit_probability_independent_approximation() -> None:
    assert _or_hit_probability([]) == pytest.approx(0.0)
    a = _ticket(horse_number=1, eri=1.1, bet=100, confidence=0.5)
    assert _or_hit_probability([a]) == pytest.approx(0.5)
    b = _ticket(horse_number=2, eri=1.1, bet=100, confidence=0.5)
    assert _or_hit_probability([a, b]) == pytest.approx(0.75)


def test_greedy_or_weight_prefers_high_confidence_when_profit_tied() -> None:
    """限界貪欲: 期待利益が同水準なら OR 限界増分が大きい高 confidence を先に取る."""
    params = PortfolioParams(
        single_race_max_bet_per_race=200,
        single_race_max_tickets_total=2,
        single_race_max_tickets_per_bet_type=2,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
        single_race_objective_profit_sum_weight=1.0,
        single_race_objective_or_hit_weight=1000.0,
    )
    low_c = _ticket(horse_number=1, eri=1.1, bet=100, confidence=0.2)
    high_c = _ticket(horse_number=2, eri=1.1, bet=100, confidence=0.8)
    candidates = [low_c, high_c]
    result = optimize_single_race_tickets(candidates=candidates, params=params)
    assert result.ticket_count == 2
    assert result.tickets[0].horse_number == 2
    assert result.tickets[1].horse_number == 1
    assert result.estimated_or_hit_probability == pytest.approx(0.84)


def test_milp_routes_to_greedy_when_or_hit_weight_positive() -> None:
    """OR 目的が正のとき MILP は非線形のため greedy 経路に委譲する."""
    params = PortfolioParams(
        single_race_max_bet_per_race=300,
        single_race_max_tickets_total=2,
        single_race_max_tickets_per_bet_type=2,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
        single_race_objective_or_hit_weight=500.0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.4, bet=300),
        _ticket(horse_number=2, eri=1.7, bet=100),
        _ticket(horse_number=3, eri=1.7, bet=100),
    ]
    milp = optimize_single_race_tickets_milp(candidates=candidates, params=params)
    greedy = optimize_single_race_tickets(candidates=candidates, params=params)
    assert milp.ticket_count == greedy.ticket_count
    assert {t.horse_number for t in milp.tickets} == {t.horse_number for t in greedy.tickets}


def test_single_race_milp_can_beat_greedy() -> None:
    params = PortfolioParams(
        single_race_max_bet_per_race=300,
        single_race_max_tickets_total=2,
        single_race_max_tickets_per_bet_type=2,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.40, bet=300),
        _ticket(horse_number=2, eri=1.70, bet=100),
        _ticket(horse_number=3, eri=1.70, bet=100),
    ]
    greedy = optimize_single_race_tickets(candidates=candidates, params=params)
    milp = optimize_single_race_tickets_milp(candidates=candidates, params=params)
    assert greedy.expected_profit_sum == pytest.approx(120.0)
    assert milp.expected_profit_sum == pytest.approx(140.0)
    assert milp.expected_profit_sum > greedy.expected_profit_sum
    assert len(milp.tickets) == 2


def test_single_race_max_tickets_override_is_applied() -> None:
    params = PortfolioParams(
        single_race_max_bet_per_race=500,
        single_race_max_tickets_total=4,
        single_race_max_tickets_per_bet_type=4,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.10, bet=100, bet_type="win"),
        _ticket(horse_number=2, eri=1.09, bet=100, bet_type="win"),
        _ticket(horse_number=3, eri=1.08, bet=100, bet_type="show"),
    ]
    result = optimize_single_race_tickets(
        candidates=candidates,
        params=params,
        max_tickets_by_type_override={
            "win": 1,
            "show": 2,
            "wide": 0,
            "frame_quinella": 0,
            "quinella": 0,
            "exacta": 0,
            "trio": 0,
            "trifecta": 0,
        },
    )
    selected_win = [ticket for ticket in result.tickets if ticket.bet_type == "win"]
    assert len(selected_win) == 1


def test_single_race_horse_share_cap_blocks_over_exposure_in_greedy() -> None:
    params = PortfolioParams(
        single_race_max_bet_per_race=400,
        single_race_max_tickets_total=4,
        single_race_max_tickets_per_bet_type=4,
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=0.5,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.30, bet=200, bet_type="win"),
        _ticket(horse_number=1, eri=1.20, bet=200, bet_type="show"),
        _ticket(horse_number=2, eri=1.10, bet=200, bet_type="wide"),
    ]
    result = optimize_single_race_tickets(candidates=candidates, params=params)
    assert len(result.tickets) == 2
    horse_1_exposure = sum(
        ticket.recommended_bet_unit
        for ticket in result.tickets
        if ticket.horse_number == 1 or ticket.horse_number_2 == 1 or ticket.horse_number_3 == 1
    )
    assert horse_1_exposure <= 200


def test_scale_single_race_selected_stakes_does_not_expand_per_ticket() -> None:
    """合計が予算未満のとき 1 点あたりの stake は変更しないこと."""
    params = PortfolioParams(
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=1.0,
        kelly_max_bet_per_ticket=5000,
    )
    tickets = [
        _ticket(horse_number=1, eri=1.1, bet=600),
        _ticket(horse_number=2, eri=1.08, bet=600),
    ]
    scaled = scale_single_race_selected_stakes(tickets, params=params, budget_cap=5000)
    assert [t.recommended_bet_unit for t in scaled] == [600, 600]
    assert sum(t.recommended_bet_unit for t in scaled) == 1200


def test_scale_single_race_selected_stakes_scales_down_when_over_budget() -> None:
    """合計が予算超過のときのみ比例縮小すること."""
    params = PortfolioParams(kelly_max_bet_per_ticket=5000)
    tickets = [_ticket(horse_number=1, eri=1.1, bet=800), _ticket(horse_number=2, eri=1.08, bet=800)]
    scaled = scale_single_race_selected_stakes(tickets, params=params, budget_cap=1000)
    assert sum(t.recommended_bet_unit for t in scaled) <= 1000
    assert all(t.recommended_bet_unit <= 800 for t in scaled)


def test_scale_single_race_selected_stakes_to_util_target_does_not_expand() -> None:
    """util_target 指定でも 1 点あたりの stake は拡大しないこと."""
    params = PortfolioParams(
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=1.0,
        kelly_max_bet_per_ticket=375,
    )
    tickets = [_ticket(horse_number=i, eri=1.1, bet=300) for i in range(1, 7)]
    budget_cap = 3000
    util_scaled = scale_single_race_selected_stakes_to_util_target(
        tickets,
        params=params,
        budget_cap=budget_cap,
        util_target=0.85,
    )
    assert all(t.recommended_bet_unit == 300 for t in util_scaled)
    assert sum(t.recommended_bet_unit for t in util_scaled) == 1800


def test_scale_single_race_selected_stakes_respects_no_expansion_under_kelly_max() -> None:
    """予算未満では kelly_max に関わらず per-ticket 額を維持すること."""
    params = PortfolioParams(
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=1.0,
        kelly_max_bet_per_ticket=1000,
    )
    tickets = [_ticket(horse_number=1, eri=1.1, bet=500), _ticket(horse_number=2, eri=1.09, bet=500)]
    scaled = scale_single_race_selected_stakes(tickets, params=params, budget_cap=5000)
    assert all(t.recommended_bet_unit == 500 for t in scaled)
    assert sum(t.recommended_bet_unit for t in scaled) == 1000


def test_optimize_fills_budget_by_adding_tickets_not_thickening() -> None:
    """予算未達時は追加点数で消化し、既存 ticket の unit は維持する."""
    params = PortfolioParams(
        single_race_max_bet_per_race=3000,
        single_race_max_tickets_total=6,
        single_race_max_tickets_per_bet_type=6,
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_stake_scaling_mode="none",
    )
    candidates = [_ticket(horse_number=i, eri=1.15 - i * 0.01, bet=400) for i in range(1, 8)]
    result = optimize_single_race_tickets(candidates=candidates, params=params)
    assert result.ticket_count >= 2
    assert all(ticket.recommended_bet_unit == 400 for ticket in result.tickets)
    assert sum(ticket.recommended_bet_unit for ticket in result.tickets) > 400


def test_single_race_horse_share_cap_blocks_over_exposure_in_milp() -> None:
    params = PortfolioParams(
        single_race_max_bet_per_race=400,
        single_race_max_tickets_total=4,
        single_race_max_tickets_per_bet_type=4,
        single_race_max_share_per_bet_type=1.0,
        single_race_max_share_per_horse=0.5,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.30, bet=200, bet_type="win"),
        _ticket(horse_number=1, eri=1.20, bet=200, bet_type="show"),
        _ticket(horse_number=2, eri=1.10, bet=200, bet_type="wide"),
    ]
    result = optimize_single_race_tickets_milp(candidates=candidates, params=params)
    assert len(result.tickets) == 2
    horse_1_exposure = sum(
        ticket.recommended_bet_unit
        for ticket in result.tickets
        if ticket.horse_number == 1 or ticket.horse_number_2 == 1 or ticket.horse_number_3 == 1
    )
    assert horse_1_exposure <= 200


def test_per_type_budget_caps_limits_win_spend() -> None:
    """w_win cap 経由で単勝への投資が券種別上限を超えないこと."""
    from vanguard.analysis.bet_type_budget_caps import compute_effective_bet_type_caps

    params = PortfolioParams(
        single_race_max_bet_per_race=5000,
        single_race_max_tickets_total=4,
        single_race_max_tickets_per_bet_type=4,
        single_race_max_share_per_bet_type=0.70,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
        w_win=0.45,
        w_show=0.0,
        w_wide=0.0,
        w_frame_quinella=0.0,
        w_quinella=0.09,
        w_exacta=0.32,
        w_trio=0.09,
        w_trifecta=0.05,
    )
    caps = compute_effective_bet_type_caps(
        5000,
        {
            "win": 0.45,
            "show": 0.0,
            "wide": 0.0,
            "frame_quinella": 0.0,
            "quinella": 0.09,
            "exacta": 0.32,
            "trio": 0.09,
            "trifecta": 0.05,
        },
        uniform_share=0.70,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.40, bet=3000, bet_type="win"),
        _ticket(horse_number=2, eri=1.35, bet=1000, bet_type="exacta"),
        _ticket(horse_number=3, eri=1.30, bet=500, bet_type="quinella"),
    ]
    result = optimize_single_race_tickets_milp(
        candidates=candidates,
        params=params,
        per_type_budget_caps=caps,
    )
    win_spend = sum(t.recommended_bet_unit for t in result.tickets if t.bet_type == "win")
    assert win_spend <= 2250


def test_ticket_count_weight_encourages_extra_ticket() -> None:
    """ticket_count_weight を限界目的に入れると同利益なら多点数を選びやすい."""
    params = PortfolioParams(
        single_race_max_bet_per_race=400,
        single_race_max_tickets_total=3,
        single_race_max_tickets_per_bet_type=3,
        single_race_max_share_per_bet_type=1.0,
        single_race_min_expected_return_index=1.0,
        single_race_min_total_expected_profit_jpy=0,
        single_race_objective_profit_sum_weight=0.0,
        single_race_objective_or_hit_weight=0.0,
        single_race_objective_ticket_count_weight=1000.0,
    )
    candidates = [
        _ticket(horse_number=1, eri=1.10, bet=100, confidence=0.1),
        _ticket(horse_number=2, eri=1.10, bet=100, confidence=0.1),
        _ticket(horse_number=3, eri=1.10, bet=100, confidence=0.1),
    ]
    result = optimize_single_race_tickets(candidates=candidates, params=params)
    assert result.ticket_count == 3
