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


def optimize_single_race_tickets(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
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
        return SingleRaceOptimizationResult(tickets=[], objective_score=0.0)

    budget = _resolve_single_race_budget(params=params)
    if budget <= 0:
        return SingleRaceOptimizationResult(tickets=[], objective_score=0.0)

    max_tickets_total = max(params.single_race_max_tickets_total, 0)
    if max_tickets_total <= 0:
        return SingleRaceOptimizationResult(tickets=[], objective_score=0.0)

    min_eri = max(params.single_race_min_expected_return_index, 0.0)
    feasible = [ticket for ticket in candidates if ticket.expected_return_index >= min_eri]
    if not feasible:
        return SingleRaceOptimizationResult(tickets=[], objective_score=0.0)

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
    per_type_budget_cap = int(budget * max_share)
    per_type_count_cap = max(1, int(max_tickets_total * max_share))
    if params.single_race_max_tickets_per_bet_type > 0:
        per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)

    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    selected: list[PredictionTicket] = []
    total_spend = 0

    for ticket in sorted_candidates:
        if len(selected) >= max_tickets_total:
            break
        if total_spend + ticket.recommended_bet_unit > budget:
            continue
        bet_type = ticket.bet_type
        if count_by_type[bet_type] >= per_type_count_cap:
            continue
        if spending_by_type[bet_type] + ticket.recommended_bet_unit > per_type_budget_cap:
            continue
        selected.append(ticket)
        total_spend += ticket.recommended_bet_unit
        count_by_type[bet_type] += 1
        spending_by_type[bet_type] += ticket.recommended_bet_unit

    objective_score = float(sum(_ticket_expected_profit(ticket) for ticket in selected))
    if objective_score < float(params.single_race_min_total_expected_profit_jpy):
        return SingleRaceOptimizationResult(tickets=[], objective_score=objective_score)

    return SingleRaceOptimizationResult(tickets=selected, objective_score=objective_score)


def _resolve_single_race_budget(*, params: PortfolioParams) -> int:
    mode_budget = max(params.single_race_max_bet_per_race, 0)
    base_budget = max(params.max_bet_per_race, 0)
    if mode_budget <= 0:
        return base_budget
    if base_budget <= 0:
        return mode_budget
    return min(mode_budget, base_budget)


def _ticket_expected_profit(ticket: PredictionTicket) -> float:
    return (ticket.expected_return_index - 1.0) * float(ticket.recommended_bet_unit)
