"""単体レース最適化モードのチケット選抜ロジック."""

from __future__ import annotations

from dataclasses import dataclass

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.models.prediction import BetType, PredictionTicket


@dataclass(frozen=True)
class SingleRaceOptimizationResult:
    """単体レース最適化の選抜結果."""

    tickets: list[PredictionTicket]
    objective_score: float
    expected_profit_sum: float
    expected_profit_median: float
    expected_profit_p10: float
    ticket_count: int
    concentration_share: float
    gate_passed: bool
    gate_reasons: tuple[str, ...]


def optimize_single_race_tickets(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> SingleRaceOptimizationResult:
    """単体レース向け制約で候補チケットを選抜する.

    目的関数は簡易的に「期待利益(円)」とし、下記制約を適用する。
    - レース総投資上限
    - 総点数上限
    - 券種別点数上限
    - 券種別投資比率上限
    - 最低期待値(ERI)下限
    """
    if not candidates:
        return _empty_result()

    budget = resolve_single_race_budget(params=params)
    if budget_cap_override is not None:
        budget = min(budget, max(budget_cap_override, 0))
    if budget <= 0:
        return _empty_result()

    max_tickets_total = max(params.single_race_max_tickets_total, 0)
    if max_tickets_total <= 0:
        return _empty_result()

    min_eri = max(params.single_race_min_expected_return_index, 0.0)
    feasible = [ticket for ticket in candidates if ticket.expected_return_index >= min_eri]
    if not feasible:
        return _empty_result()

    # score は期待利益(円)を採用し、同値時は ERI/信頼度で優先する。
    sorted_candidates = sorted(
        feasible,
        key=lambda ticket: (
            _ticket_expected_profit(ticket),
            ticket.expected_return_index,
            ticket.confidence,
        ),
        reverse=True,
    )

    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_budget_cap = int(budget * max_share)
    per_horse_budget_cap = int(budget * max_horse_share)
    per_type_count_cap = max(1, int(max_tickets_total * max_share))
    if params.single_race_max_tickets_per_bet_type > 0:
        per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)
    if max_tickets_by_type_override:
        per_type_count_cap = min(
            per_type_count_cap,
            max(max_tickets_by_type_override.get(bet_type, per_type_count_cap) for bet_type in ALL_BET_TYPES),
        )

    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    spending_by_horse: dict[int, int] = {}
    selected: list[PredictionTicket] = []
    total_spend = 0

    for ticket in sorted_candidates:
        if len(selected) >= max_tickets_total:
            break
        if total_spend + ticket.recommended_bet_unit > budget:
            continue
        bet_type = ticket.bet_type
        per_type_limit = per_type_count_cap
        if max_tickets_by_type_override:
            per_type_limit = min(per_type_limit, max_tickets_by_type_override.get(bet_type, per_type_limit))
        if count_by_type[bet_type] >= per_type_limit:
            continue
        if spending_by_type[bet_type] + ticket.recommended_bet_unit > per_type_budget_cap:
            continue
        horse_numbers = _ticket_horse_numbers(ticket)
        if per_horse_budget_cap <= 0:
            continue
        if any(
            spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit > per_horse_budget_cap
            for horse_number in horse_numbers
        ):
            continue
        selected.append(ticket)
        total_spend += ticket.recommended_bet_unit
        count_by_type[bet_type] += 1
        spending_by_type[bet_type] += ticket.recommended_bet_unit
        for horse_number in horse_numbers:
            spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    return _build_result(selected=selected, params=params)


def optimize_single_race_tickets_milp(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> SingleRaceOptimizationResult:
    """単体レース向け制約で MILP 最適化を行う."""
    if not candidates:
        return _empty_result()
    try:
        selected = _solve_single_race_milp(
            candidates=candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
        )
        if selected is None:
            return optimize_single_race_tickets(
                candidates=candidates,
                params=params,
                budget_cap_override=budget_cap_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
            )
        return _build_result(selected=selected, params=params)
    except Exception:
        return optimize_single_race_tickets(
            candidates=candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
        )


def _solve_single_race_milp(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None,
    max_tickets_by_type_override: dict[BetType, int] | None,
) -> list[PredictionTicket] | None:
    import pulp

    budget = resolve_single_race_budget(params=params)
    if budget_cap_override is not None:
        budget = min(budget, max(budget_cap_override, 0))
    if budget <= 0:
        return []

    min_eri = max(params.single_race_min_expected_return_index, 0.0)
    feasible = [ticket for ticket in candidates if ticket.expected_return_index >= min_eri]
    if not feasible:
        return []
    max_tickets_total = max(params.single_race_max_tickets_total, 0)
    if max_tickets_total <= 0:
        return []

    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_budget_cap = int(budget * max_share)
    per_horse_budget_cap = int(budget * max_horse_share)
    per_type_count_cap = max(1, int(max_tickets_total * max_share))
    if params.single_race_max_tickets_per_bet_type > 0:
        per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)

    idx = list(range(len(feasible)))
    prob = pulp.LpProblem("single_race_ticket_selection", pulp.LpMaximize)
    x = [pulp.LpVariable(f"x_{i}", cat="Binary") for i in idx]
    expected_profit = [_ticket_expected_profit(ticket) for ticket in feasible]

    prob += pulp.lpSum(x[i] * expected_profit[i] for i in idx)
    prob += pulp.lpSum(x[i] * feasible[i].recommended_bet_unit for i in idx) <= budget
    prob += pulp.lpSum(x[i] for i in idx) <= max_tickets_total

    for bet_type in ALL_BET_TYPES:
        bt_idx = [i for i in idx if feasible[i].bet_type == bet_type]
        if not bt_idx:
            continue
        type_limit = per_type_count_cap
        if max_tickets_by_type_override:
            type_limit = min(type_limit, max_tickets_by_type_override.get(bet_type, type_limit))
        prob += pulp.lpSum(x[i] for i in bt_idx) <= type_limit
        prob += pulp.lpSum(x[i] * feasible[i].recommended_bet_unit for i in bt_idx) <= per_type_budget_cap

    if per_horse_budget_cap <= 0:
        return []
    all_horse_numbers = sorted({horse for ticket in feasible for horse in _ticket_horse_numbers(ticket)})
    for horse_number in all_horse_numbers:
        horse_idx = [i for i in idx if horse_number in _ticket_horse_numbers(feasible[i])]
        if not horse_idx:
            continue
        prob += pulp.lpSum(x[i] * feasible[i].recommended_bet_unit for i in horse_idx) <= per_horse_budget_cap

    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=5))
    if status != pulp.constants.LpStatusOptimal:
        return None
    return [feasible[i] for i in idx if pulp.value(x[i]) is not None and pulp.value(x[i]) >= 0.5]


def _build_result(*, selected: list[PredictionTicket], params: PortfolioParams) -> SingleRaceOptimizationResult:
    expected_profits = sorted(_ticket_expected_profit(ticket) for ticket in selected)
    expected_profit_sum = float(sum(expected_profits))
    expected_profit_median = _quantile(expected_profits, 0.5)
    expected_profit_p10 = _quantile(expected_profits, 0.1)
    concentration_share = _concentration_share(selected)
    ticket_count = len(selected)
    objective_score = (
        expected_profit_sum * float(params.single_race_objective_profit_sum_weight)
        + expected_profit_median * float(params.single_race_objective_profit_median_weight)
        + expected_profit_p10 * float(params.single_race_objective_profit_p10_weight)
        + float(ticket_count) * float(params.single_race_objective_ticket_count_weight)
        - concentration_share * float(params.single_race_objective_concentration_penalty_weight) * 1000.0
    )
    gate_reasons: list[str] = []
    if expected_profit_sum < float(params.single_race_min_total_expected_profit_jpy):
        gate_reasons.append("min_total_expected_profit_jpy")
    if ticket_count < max(1, int(params.single_race_gate_min_ticket_count)):
        gate_reasons.append("single_race_gate_min_ticket_count")
    if expected_profit_p10 < float(params.single_race_gate_min_profit_p10_jpy):
        gate_reasons.append("single_race_gate_min_profit_p10_jpy")
    if concentration_share > min(max(float(params.single_race_gate_max_concentration_share), 0.0), 1.0):
        gate_reasons.append("single_race_gate_max_concentration_share")

    if gate_reasons:
        return SingleRaceOptimizationResult(
            tickets=[],
            objective_score=float(objective_score),
            expected_profit_sum=expected_profit_sum,
            expected_profit_median=expected_profit_median,
            expected_profit_p10=expected_profit_p10,
            ticket_count=ticket_count,
            concentration_share=concentration_share,
            gate_passed=False,
            gate_reasons=tuple(gate_reasons),
        )

    return SingleRaceOptimizationResult(
        tickets=selected,
        objective_score=float(objective_score),
        expected_profit_sum=expected_profit_sum,
        expected_profit_median=expected_profit_median,
        expected_profit_p10=expected_profit_p10,
        ticket_count=ticket_count,
        concentration_share=concentration_share,
        gate_passed=True,
        gate_reasons=tuple(),
    )


def resolve_single_race_budget(*, params: PortfolioParams) -> int:
    """単体レース最適化モードの予算上限を返す."""
    return max(params.single_race_max_bet_per_race, 0)


def _ticket_expected_profit(ticket: PredictionTicket) -> float:
    return (ticket.expected_return_index - 1.0) * float(ticket.recommended_bet_unit)


def _quantile(values: list[float], quantile: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return float(values[0])
    q = min(max(quantile, 0.0), 1.0)
    pos = q * (len(values) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    if lo == hi:
        return float(values[lo])
    frac = pos - float(lo)
    return float(values[lo] * (1.0 - frac) + values[hi] * frac)


def _concentration_share(selected: list[PredictionTicket]) -> float:
    if not selected:
        return 0.0
    total = float(sum(ticket.recommended_bet_unit for ticket in selected))
    if total <= 0:
        return 0.0
    by_type: dict[BetType, float] = {bet_type: 0.0 for bet_type in ALL_BET_TYPES}
    for ticket in selected:
        by_type[ticket.bet_type] += float(ticket.recommended_bet_unit)
    return float(max(by_type.values()) / total)


def _ticket_horse_numbers(ticket: PredictionTicket) -> tuple[int, ...]:
    horses: list[int] = [ticket.horse_number]
    if ticket.horse_number_2 is not None:
        horses.append(ticket.horse_number_2)
    if ticket.horse_number_3 is not None:
        horses.append(ticket.horse_number_3)
    return tuple(sorted(set(horses)))


def _empty_result() -> SingleRaceOptimizationResult:
    return SingleRaceOptimizationResult(
        tickets=[],
        objective_score=0.0,
        expected_profit_sum=0.0,
        expected_profit_median=0.0,
        expected_profit_p10=0.0,
        ticket_count=0,
        concentration_share=0.0,
        gate_passed=False,
        gate_reasons=("no_feasible_tickets",),
    )
