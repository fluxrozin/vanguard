"""PRO 戦術 v2 単レース選抜エンジン (design §B)."""

from __future__ import annotations

from collections import Counter

import structlog

from vanguard.analysis.bet_type_budget_caps import compute_effective_bet_type_caps_from_params
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    optimize_single_race_tickets,
    optimize_single_race_tickets_milp,
    resolve_single_race_budget,
    resolve_single_race_budget_spend_target,
)
from vanguard.models.prediction import BetType, PredictionTicket, ProRaceTactic
from vanguard.services.tactic_profile import (
    TacticProfile,
    build_tactic_profile_snapshot,
    get_tactic_profile,
    resolve_per_ticket_cap_jpy,
)

logger = structlog.get_logger()

_BET_UNIT_JPY = 100


def _clamp_candidates_for_tactic_selection(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    profile: TacticProfile | None,
) -> list[PredictionTicket]:
    """Kelly 提案額を §C の 1 点 cap / type_cap 以内に揃え、選抜制約と整合させる."""
    if not candidates:
        return candidates

    b_disp = resolve_single_race_budget(params=params)
    if b_disp <= 0:
        return []

    if profile is not None:
        per_ticket_cap = resolve_per_ticket_cap_jpy(profile=profile, b_disp=b_disp)
    else:
        per_ticket_cap = int(b_disp * 0.25) if b_disp > 0 else 0

    kelly_max = max(int(params.kelly_max_bet_per_ticket), _BET_UNIT_JPY)
    type_caps = compute_effective_bet_type_caps_from_params(params=params, budget_exec=b_disp)
    effective_per_ticket_cap = max(per_ticket_cap, _BET_UNIT_JPY) if per_ticket_cap > 0 else kelly_max
    type_counts = Counter(ticket.bet_type for ticket in candidates if type_caps.get(ticket.bet_type, 0) > 0)
    spread_caps_by_type: dict[BetType, int] = {}
    for bet_type, count in type_counts.items():
        type_cap = type_caps.get(bet_type, 0)
        if type_cap <= 0:
            continue
        spread_cap = max(_BET_UNIT_JPY, int(type_cap // count))
        spread_caps_by_type[bet_type] = int(spread_cap // _BET_UNIT_JPY) * _BET_UNIT_JPY
    global_spread_cap = min(spread_caps_by_type.values()) if spread_caps_by_type else effective_per_ticket_cap

    clamped: list[PredictionTicket] = []
    for ticket in candidates:
        type_cap = type_caps.get(ticket.bet_type, b_disp)
        if type_cap <= 0:
            continue
        per_type_unit_cap = min(
            type_cap,
            spread_caps_by_type.get(ticket.bet_type, type_cap),
            global_spread_cap,
            effective_per_ticket_cap,
        )
        unit = min(
            ticket.recommended_bet_unit,
            effective_per_ticket_cap,
            kelly_max,
            per_type_unit_cap,
            b_disp,
        )
        unit = max(_BET_UNIT_JPY, int(unit // _BET_UNIT_JPY) * _BET_UNIT_JPY)
        if unit >= _BET_UNIT_JPY and unit <= type_cap:
            clamped.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
    return clamped


def select_tactic_race_tickets(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
) -> SingleRaceOptimizationResult:
    """TacticProfile 写像済み params で w_* cap・馬数制約付き選抜を行う."""
    budget = resolve_single_race_budget(params=params)
    if budget_cap_override is not None:
        budget = min(budget, max(budget_cap_override, 0))

    profile = get_tactic_profile(pro_race_tactic) if pro_race_tactic is not None else None
    clamped_candidates = _clamp_candidates_for_tactic_selection(
        candidates=candidates,
        params=params,
        profile=profile,
    )

    effective_caps = compute_effective_bet_type_caps_from_params(params=params, budget_exec=budget)
    budget_spend_target = resolve_single_race_budget_spend_target(params=params, budget=budget)
    if profile is not None and profile.tactic == "diversify":
        budget_spend_target = resolve_single_race_budget_spend_target(
            params=params,
            budget=budget,
            budget_util_ratio=0.55,
        )
    selector_mode = str(params.single_race_selector_mode)
    milp_fallback = False

    if selector_mode == "milp":
        result = optimize_single_race_tickets_milp(
            candidates=clamped_candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=effective_caps,
            enforce_distinct_horse_limits=True,
            budget_spend_target=budget_spend_target,
        )
        if float(params.single_race_objective_or_hit_weight) <= 0.0 and result.ticket_count == 0:
            milp_fallback = True
    else:
        result = optimize_single_race_tickets(
            candidates=clamped_candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=effective_caps,
            enforce_distinct_horse_limits=True,
            budget_spend_target=budget_spend_target,
        )

    snapshot = (
        build_tactic_profile_snapshot(profile=profile, b_0=max(params.max_bet_per_race, 0))
        if profile is not None
        else None
    )
    logger.info(
        "tactic_race_selector",
        selector_mode=selector_mode,
        pro_race_tactic=pro_race_tactic,
        milp_fallback=milp_fallback,
        ticket_count=result.ticket_count,
        gate_passed=result.gate_passed,
        gate_reasons=list(result.gate_reasons),
        bet_type_effective_caps=effective_caps,
        tactic_profile_snapshot=snapshot,
    )
    return result
