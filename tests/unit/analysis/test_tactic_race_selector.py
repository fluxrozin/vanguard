"""tactic_race_selector / AC シナリオの単体テスト."""

from __future__ import annotations

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_optimizer import distinct_horse_numbers
from vanguard.analysis.tactic_race_selector import select_tactic_race_tickets
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.services.tactic_profile import apply_tactic_profile_to_portfolio_params


def _ticket(
    *,
    horse_number: int,
    eri: float,
    bet: int,
    bet_type: BetType = "wide",
    horse_number_2: int | None = None,
    confidence: float = 0.15,
) -> PredictionTicket:
    return PredictionTicket(
        race_id="202601010101",
        horse_number=horse_number,
        horse_name=f"H{horse_number}",
        bet_type=bet_type,
        horse_number_2=horse_number_2,
        confidence=confidence,
        expected_return_index=eri,
        recommended_bet_unit=bet,
    )


def _diversify_params() -> PortfolioParams:
    base = PortfolioParams(
        max_bet_per_race=5000,
        single_race_min_expected_return_index=1.03,
        kelly_max_bet_per_ticket=2000,
    )
    return apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")


def test_ac01_diversify_wide_only_multi_ticket_or_no_bet() -> None:
    """AC-01: 分散・ワイドのみ EV 可 → 2 点以上 or NO_BET."""
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, horse_number_2=2, eri=1.10, bet=400),
        _ticket(horse_number=3, horse_number_2=4, eri=1.08, bet=400),
        _ticket(horse_number=5, horse_number_2=6, eri=1.06, bet=400),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert result.ticket_count >= 2
    assert all(t.bet_type == "wide" for t in result.tickets)
    assert sum(t.recommended_bet_unit for t in result.tickets) <= 5000


def test_ac02_diversify_multi_bet_type_respects_type_cap() -> None:
    """AC-02: 複数券種 EV 可 → 2 券種以上、1 券種 ≤1750 円."""
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, horse_number_2=2, eri=1.10, bet=500, bet_type="wide"),
        PredictionTicket(
            race_id="202601010101",
            horse_number=5,
            horse_name="H5",
            bet_type="quinella",
            horse_number_2=6,
            confidence=0.14,
            expected_return_index=1.12,
            recommended_bet_unit=500,
        ),
        PredictionTicket(
            race_id="202601010101",
            horse_number=7,
            horse_name="H7",
            bet_type="trio",
            horse_number_2=8,
            horse_number_3=9,
            confidence=0.14,
            expected_return_index=1.11,
            recommended_bet_unit=500,
        ),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    bet_types = {t.bet_type for t in result.tickets}
    assert len(bet_types) >= 2
    spend_by_type: dict[BetType, int] = {}
    for t in result.tickets:
        spend_by_type[t.bet_type] = spend_by_type.get(t.bet_type, 0) + t.recommended_bet_unit
    assert max(spend_by_type.values()) <= 1750


def test_clamp_high_kelly_units_before_selection() -> None:
    """Kelly 5000 円候補は type_cap / 1 点 cap 内に揃えてから選抜する."""
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, horse_number_2=2, eri=1.10, bet=5000),
        _ticket(horse_number=3, horse_number_2=4, eri=1.08, bet=5000),
        _ticket(horse_number=5, horse_number_2=6, eri=1.06, bet=5000),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert result.ticket_count >= 2
    assert all(t.recommended_bet_unit <= 500 for t in result.tickets)


def test_diversify_gate_aware_greedy_meets_min_distinct_and_tickets() -> None:
    """分散: min_distinct=3 / min_tickets=2 を gate-aware 貪欲で満たす."""
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, horse_number_2=2, eri=1.10, bet=400),
        _ticket(horse_number=3, horse_number_2=4, eri=1.08, bet=400),
        _ticket(horse_number=5, horse_number_2=6, eri=1.06, bet=400),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert result.ticket_count >= 2
    horse_numbers = {
        horse
        for ticket in result.tickets
        for horse in (ticket.horse_number, ticket.horse_number_2, ticket.horse_number_3)
        if horse is not None
    }
    assert len(horse_numbers) >= 3


def test_ac13_insufficient_distinct_horses_no_bet() -> None:
    """AC-13: 2 点・2 頭のみ → min_distinct=3 で NO_BET."""
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, eri=1.10, bet=300, bet_type="show"),
        _ticket(horse_number=1, horse_number_2=2, eri=1.08, bet=300, bet_type="wide"),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is False
    assert result.tickets == []
    assert "tactic_min_distinct_horses" in result.gate_reasons


def test_ac08_conservative_profit_gate_no_bet() -> None:
    """AC-08: min_total_expected_profit 未達は NO_BET (primary へ silent 縮退しない)."""
    base = PortfolioParams(
        max_bet_per_race=3000,
        single_race_min_expected_return_index=1.03,
    )
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="conservative")
    params = params.model_copy(
        update={
            "single_race_min_total_expected_profit_jpy": 500,
            "single_race_min_expected_return_index": 1.03,
        }
    )
    candidates = [
        _ticket(horse_number=1, eri=1.12, bet=400, bet_type="show", confidence=0.15),
        _ticket(horse_number=2, eri=1.11, bet=400, bet_type="show", confidence=0.14),
        _ticket(horse_number=3, eri=1.10, bet=400, bet_type="wide", confidence=0.13),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="conservative",
    )
    assert result.gate_passed is False
    assert result.tickets == []
    assert "min_total_expected_profit_jpy" in result.gate_reasons


def test_ac09_gamble_milp_selects_feasible_tickets() -> None:
    """AC-09: 勝負 (gamble) MILP 経路で feasible 候補から BET できる."""
    base = PortfolioParams(max_bet_per_race=5000, single_race_min_expected_return_index=1.03)
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="gamble")
    assert params.single_race_selector_mode == "milp"
    candidates = [
        _ticket(horse_number=1, eri=1.20, bet=500, bet_type="win", confidence=0.4),
        PredictionTicket(
            race_id="202601010101",
            horse_number=5,
            horse_name="H5",
            bet_type="exacta",
            horse_number_2=6,
            confidence=0.12,
            expected_return_index=1.15,
            recommended_bet_unit=500,
        ),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="gamble",
    )
    assert result.gate_passed is True
    assert result.ticket_count >= 1
    assert all(t.recommended_bet_unit >= 100 for t in result.tickets)


def test_excluded_bet_type_win_not_selected_for_diversify() -> None:
    params = _diversify_params()
    candidates = [
        _ticket(horse_number=1, eri=1.50, bet=500, bet_type="win", confidence=0.5),
        _ticket(horse_number=2, horse_number_2=3, eri=1.10, bet=400, bet_type="wide"),
        _ticket(horse_number=4, horse_number_2=5, eri=1.08, bet=400, bet_type="wide"),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert all(t.bet_type != "win" for t in result.tickets)


def test_diversify_prefers_new_axis_horses_over_same_axis_bet_types() -> None:
    """同一軸に EV が集中していても、券種だけ変えず別軸馬の候補を優先する."""
    params = _diversify_params()
    candidates = [
        _ticket(
            horse_number=11,
            horse_number_2=5,
            eri=2.0,
            bet=300,
            bet_type="wide",
            confidence=0.99,
        ),
        PredictionTicket(
            race_id="202601010101",
            horse_number=11,
            horse_name="H11",
            bet_type="quinella",
            horse_number_2=5,
            confidence=0.75,
            expected_return_index=1.9,
            recommended_bet_unit=300,
        ),
        PredictionTicket(
            race_id="202601010101",
            horse_number=11,
            horse_name="H11",
            bet_type="trio",
            horse_number_2=5,
            horse_number_3=13,
            confidence=0.7,
            expected_return_index=1.8,
            recommended_bet_unit=300,
        ),
        _ticket(horse_number=3, horse_number_2=4, eri=1.15, bet=300, bet_type="wide", confidence=0.5),
        _ticket(horse_number=7, horse_number_2=8, eri=1.12, bet=300, bet_type="wide", confidence=0.45),
        _ticket(horse_number=9, eri=1.10, bet=300, bet_type="show", confidence=0.4),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    horses = distinct_horse_numbers(result.tickets)
    assert len(horses) >= 4
    tickets_with_11 = sum(
        1
        for ticket in result.tickets
        if ticket.horse_number == 11 or ticket.horse_number_2 == 11 or ticket.horse_number_3 == 11
    )
    assert tickets_with_11 <= max(2, len(result.tickets) // 2)


def test_diversify_repairs_concentration_gate_instead_of_no_bet() -> None:
    """同一軸に EV 候補が集中しても券種組み替え再最適化で BET できること."""
    params = _diversify_params()
    candidates = [
        _ticket(
            horse_number=11,
            horse_number_2=5,
            eri=1.956,
            bet=300,
            bet_type="wide",
            confidence=0.99,
        ),
        PredictionTicket(
            race_id="202601010101",
            horse_number=11,
            horse_name="H11",
            bet_type="quinella",
            horse_number_2=5,
            confidence=0.75,
            expected_return_index=2.051,
            recommended_bet_unit=300,
        ),
        _ticket(
            horse_number=5,
            horse_number_2=13,
            eri=1.313,
            bet=300,
            bet_type="wide",
            confidence=0.67,
        ),
        _ticket(horse_number=13, eri=1.12, bet=300, bet_type="show", confidence=0.5),
        _ticket(horse_number=3, horse_number_2=4, eri=1.08, bet=300, bet_type="wide", confidence=0.4),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert len(result.tickets) >= 2
    assert result.concentration_share <= 0.50 + 1e-9
    assert len(distinct_horse_numbers(result.tickets)) >= 3
    bet_types = {ticket.bet_type for ticket in result.tickets}
    assert len(bet_types) >= 2


def test_diversify_budget_1500_three_candidates_passes_gates_instead_of_no_bet() -> None:
    """予算 1,500・実質 3 候補 (馬連/ワイド2点) でも NO_BET にならないこと."""
    base = PortfolioParams(
        max_bet_per_race=1500,
        single_race_min_expected_return_index=1.03,
        kelly_max_bet_per_ticket=500,
    )
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")
    candidates = [
        PredictionTicket(
            race_id="202605310507",
            horse_number=11,
            horse_name="H11",
            bet_type="quinella",
            horse_number_2=5,
            confidence=0.75,
            expected_return_index=2.051,
            recommended_bet_unit=300,
        ),
        _ticket(
            horse_number=11,
            horse_number_2=5,
            eri=1.956,
            bet=300,
            bet_type="wide",
            confidence=0.99,
        ),
        _ticket(
            horse_number=5,
            horse_number_2=13,
            eri=1.313,
            bet=300,
            bet_type="wide",
            confidence=0.67,
        ),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert result.ticket_count >= 2
    assert len(distinct_horse_numbers(result.tickets)) >= 3
    # slot=100・1点cap=150 の少額多買い: 最低 2 点 x 100 円
    assert sum(t.recommended_bet_unit for t in result.tickets) >= 200
    assert all(t.recommended_bet_unit == 100 for t in result.tickets)


def test_diversify_fills_three_wide_tickets_within_budget() -> None:
    """ワイドのみ 3 候補でも min 枚数・異馬数を満たし複数点 BET できること."""
    base = PortfolioParams(
        max_bet_per_race=1500,
        single_race_min_expected_return_index=1.03,
        kelly_max_bet_per_ticket=500,
    )
    params = apply_tactic_profile_to_portfolio_params(params=base, pro_race_tactic="diversify")
    candidates = [
        _ticket(horse_number=11, horse_number_2=5, eri=1.956, bet=300, bet_type="wide", confidence=0.99),
        _ticket(horse_number=11, horse_number_2=13, eri=1.418, bet=300, bet_type="wide", confidence=0.67),
        _ticket(horse_number=5, horse_number_2=13, eri=1.313, bet=300, bet_type="wide", confidence=0.67),
    ]
    result = select_tactic_race_tickets(
        candidates=candidates,
        params=params,
        pro_race_tactic="diversify",
    )
    assert result.gate_passed is True
    assert result.ticket_count == 3
    assert sum(t.recommended_bet_unit for t in result.tickets) == 300
