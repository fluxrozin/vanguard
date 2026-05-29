"""PRO 戦術 v2 賭け金ポリシー (design §C / §2.9)."""

from __future__ import annotations

from dataclasses import dataclass

from vanguard.analysis.bet_type_budget_caps import compute_effective_bet_type_caps_from_params
from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.analysis.single_race_optimizer import resolve_single_race_budget
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.services.tactic_profile import TacticProfile, resolve_per_ticket_cap_jpy

_BET_UNIT_JPY = 100
_MODERATE_TARGET_RATIO = 0.85


@dataclass(frozen=True)
class TacticStakePolicyResult:
    """§C 賭け金ポリシーの適用結果."""

    tickets: list[PredictionTicket]
    b_disp: int
    per_ticket_cap_jpy: int
    stake_scaling_applied: bool


def _ticket_horse_numbers(ticket: PredictionTicket) -> tuple[int, ...]:
    horses: list[int] = [ticket.horse_number]
    if ticket.horse_number_2 is not None:
        horses.append(ticket.horse_number_2)
    if ticket.horse_number_3 is not None:
        horses.append(ticket.horse_number_3)
    return tuple(sorted(set(horses)))


def _round_down_bet_unit(unit: int) -> int:
    return max(_BET_UNIT_JPY, int(unit // _BET_UNIT_JPY) * _BET_UNIT_JPY)


def _apply_per_ticket_caps(
    tickets: list[PredictionTicket],
    *,
    per_ticket_cap: int,
    kelly_max: int,
) -> list[PredictionTicket]:
    capped: list[PredictionTicket] = []
    effective_cap = max(per_ticket_cap, _BET_UNIT_JPY) if per_ticket_cap > 0 else kelly_max
    for ticket in tickets:
        unit = min(ticket.recommended_bet_unit, effective_cap, kelly_max)
        unit = _round_down_bet_unit(unit)
        if unit >= _BET_UNIT_JPY:
            capped.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
    return capped


def _scale_down_to_budget(
    tickets: list[PredictionTicket],
    *,
    b_disp: int,
    per_ticket_cap: int,
    kelly_max: int,
) -> list[PredictionTicket]:
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    if total <= b_disp:
        return tickets
    scale = b_disp / max(total, 1)
    scaled: list[PredictionTicket] = []
    for ticket in tickets:
        unit = int(ticket.recommended_bet_unit * scale)
        unit = _round_down_bet_unit(unit)
        unit = min(unit, per_ticket_cap if per_ticket_cap > 0 else kelly_max, kelly_max)
        if unit >= _BET_UNIT_JPY:
            scaled.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
    while scaled and sum(ticket.recommended_bet_unit for ticket in scaled) > b_disp:
        over_total = sum(ticket.recommended_bet_unit for ticket in scaled)
        scale = b_disp / max(over_total, 1)
        next_scaled: list[PredictionTicket] = []
        for ticket in scaled:
            unit = int(ticket.recommended_bet_unit * scale)
            unit = _round_down_bet_unit(unit)
            if unit >= _BET_UNIT_JPY:
                next_scaled.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
        if len(next_scaled) == len(scaled) and all(
            left.recommended_bet_unit == right.recommended_bet_unit
            for left, right in zip(scaled, next_scaled, strict=True)
        ):
            break
        scaled = next_scaled
    return scaled


def _moderate_scale_up(
    tickets: list[PredictionTicket],
    *,
    params: PortfolioParams,
    b_disp: int,
    per_ticket_cap: int,
    kelly_max: int,
) -> list[PredictionTicket]:
    if not tickets or b_disp <= 0:
        return tickets
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    target = int(b_disp * _MODERATE_TARGET_RATIO)
    if total >= target:
        return tickets

    type_caps = compute_effective_bet_type_caps_from_params(params=params, budget_exec=b_disp)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_horse_cap = int(b_disp * max_horse_share) if max_horse_share > 0 else b_disp

    by_type: dict[BetType, int] = dict.fromkeys(ALL_BET_TYPES, 0)
    by_horse: dict[int, int] = {}
    for ticket in tickets:
        by_type[ticket.bet_type] += ticket.recommended_bet_unit
        for horse_number in _ticket_horse_numbers(ticket):
            by_horse[horse_number] = by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    s_max = min(float(target) / float(max(total, 1)), float(b_disp) / float(max(total, 1)))
    for bet_type, type_spend in by_type.items():
        cap = type_caps.get(bet_type, b_disp)
        if type_spend > 0 and cap > 0:
            s_max = min(s_max, float(cap) / float(type_spend))
    if per_horse_cap > 0:
        for horse_spend in by_horse.values():
            if horse_spend > 0:
                s_max = min(s_max, float(per_horse_cap) / float(horse_spend))
    for ticket in tickets:
        unit = ticket.recommended_bet_unit
        if unit > 0:
            s_max = min(s_max, float(per_ticket_cap if per_ticket_cap > 0 else kelly_max) / float(unit))
            s_max = min(s_max, float(kelly_max) / float(unit))

    if s_max < 1.0 - 1e-9:
        return tickets

    scaled: list[PredictionTicket] = []
    for ticket in tickets:
        next_unit = _round_down_bet_unit(int(ticket.recommended_bet_unit * s_max))
        next_unit = min(next_unit, per_ticket_cap if per_ticket_cap > 0 else kelly_max, kelly_max)
        scaled.append(ticket.model_copy(update={"recommended_bet_unit": next_unit}))

    if sum(ticket.recommended_bet_unit for ticket in scaled) > b_disp:
        return _scale_down_to_budget(
            scaled,
            b_disp=b_disp,
            per_ticket_cap=per_ticket_cap,
            kelly_max=kelly_max,
        )
    return scaled


def apply_tactic_stake_policy(
    *,
    tickets: list[PredictionTicket],
    params: PortfolioParams,
    profile: TacticProfile | None = None,
    budget_override: int | None = None,
) -> TacticStakePolicyResult:
    """Kelly 提案額を B_disp 基準で cap し、moderate 時のみ §2.9 に従い拡大する."""
    b_disp = resolve_single_race_budget(params=params)
    if budget_override is not None:
        b_disp = min(b_disp, max(budget_override, 0))

    if profile is not None:
        per_ticket_cap = resolve_per_ticket_cap_jpy(profile=profile, b_disp=b_disp)
    elif b_disp > 0:
        per_ticket_cap = int(b_disp * 0.25)
    else:
        per_ticket_cap = 0

    kelly_max = max(int(params.kelly_max_bet_per_ticket), _BET_UNIT_JPY)

    if not tickets or b_disp <= 0:
        return TacticStakePolicyResult(
            tickets=[],
            b_disp=b_disp,
            per_ticket_cap_jpy=per_ticket_cap,
            stake_scaling_applied=False,
        )

    capped = _apply_per_ticket_caps(tickets, per_ticket_cap=per_ticket_cap, kelly_max=kelly_max)
    scaled_down = _scale_down_to_budget(
        capped,
        b_disp=b_disp,
        per_ticket_cap=per_ticket_cap,
        kelly_max=kelly_max,
    )

    stake_scaling_applied = False
    final = scaled_down
    if params.single_race_stake_scaling_mode == "moderate":
        before_moderate = sum(ticket.recommended_bet_unit for ticket in scaled_down)
        moderate_result = _moderate_scale_up(
            scaled_down,
            params=params,
            b_disp=b_disp,
            per_ticket_cap=per_ticket_cap,
            kelly_max=kelly_max,
        )
        after_moderate = sum(ticket.recommended_bet_unit for ticket in moderate_result)
        stake_scaling_applied = after_moderate > before_moderate
        final = moderate_result

    return TacticStakePolicyResult(
        tickets=final,
        b_disp=b_disp,
        per_ticket_cap_jpy=per_ticket_cap,
        stake_scaling_applied=stake_scaling_applied,
    )
