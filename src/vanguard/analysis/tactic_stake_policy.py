"""PRO 戦術 v2 賭け金ポリシー (design §C / §2.9)."""

from __future__ import annotations

from dataclasses import dataclass

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.single_race_optimizer import resolve_single_race_budget
from vanguard.models.prediction import PredictionTicket
from vanguard.services.tactic_profile import TacticProfile, resolve_per_ticket_cap_jpy

_BET_UNIT_JPY = 100


@dataclass(frozen=True)
class TacticStakePolicyResult:
    """§C 賭け金ポリシーの適用結果."""

    tickets: list[PredictionTicket]
    b_disp: int
    per_ticket_cap_jpy: int
    stake_scaling_applied: bool


def _round_down_bet_unit(unit: int) -> int:
    return max(_BET_UNIT_JPY, int(unit // _BET_UNIT_JPY) * _BET_UNIT_JPY)


def _round_down_bet_unit_for_scale(unit: int) -> int:
    """縮小文脈: 100 円未満はドロップ (0)。prediction_service._scale_prediction_tickets_to_cap と同方針."""
    floored = int(unit // _BET_UNIT_JPY) * _BET_UNIT_JPY
    return floored if floored >= _BET_UNIT_JPY else 0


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
) -> tuple[list[PredictionTicket], bool]:
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    if total <= b_disp:
        return tickets, False
    scale = b_disp / max(total, 1)
    scaled: list[PredictionTicket] = []
    for ticket in tickets:
        unit = int(ticket.recommended_bet_unit * scale)
        unit = _round_down_bet_unit_for_scale(unit)
        unit = min(unit, per_ticket_cap if per_ticket_cap > 0 else kelly_max, kelly_max)
        if unit >= _BET_UNIT_JPY:
            scaled.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
    max_rounds = max(b_disp // _BET_UNIT_JPY + 1, 1)
    for _round in range(max_rounds):
        if not scaled or sum(ticket.recommended_bet_unit for ticket in scaled) <= b_disp:
            break
        over_total = sum(ticket.recommended_bet_unit for ticket in scaled)
        scale = b_disp / max(over_total, 1)
        next_scaled: list[PredictionTicket] = []
        for ticket in scaled:
            unit = int(ticket.recommended_bet_unit * scale)
            unit = _round_down_bet_unit_for_scale(unit)
            if unit >= _BET_UNIT_JPY:
                next_scaled.append(ticket.model_copy(update={"recommended_bet_unit": unit}))
        if len(next_scaled) == len(scaled) and all(
            left.recommended_bet_unit == right.recommended_bet_unit
            for left, right in zip(scaled, next_scaled, strict=True)
        ):
            break
        scaled = next_scaled
    scaled = _drop_tickets_until_within_budget(scaled, b_disp=b_disp)
    total_after = sum(ticket.recommended_bet_unit for ticket in scaled)
    if total_after > b_disp:
        msg = f"_scale_down_to_budget: invariant violated total={total_after} b_disp={b_disp}"
        raise ValueError(msg)
    return scaled, True


def _drop_tickets_until_within_budget(
    tickets: list[PredictionTicket],
    *,
    b_disp: int,
) -> list[PredictionTicket]:
    """合計が b_disp を超えるとき EV 昇順で券をドロップする."""
    remaining = list(tickets)
    while remaining and sum(ticket.recommended_bet_unit for ticket in remaining) > b_disp:
        drop_idx = min(
            range(len(remaining)),
            key=lambda i: (
                remaining[i].expected_return_index,
                remaining[i].recommended_bet_unit,
                remaining[i].horse_number,
            ),
        )
        remaining.pop(drop_idx)
    return remaining


def apply_tactic_stake_policy(
    *,
    tickets: list[PredictionTicket],
    params: PortfolioParams,
    profile: TacticProfile | None = None,
    budget_override: int | None = None,
) -> TacticStakePolicyResult:
    """Kelly 提案額を 1 点 cap で切り、合計が B_disp を超えるときのみ縮小する.

    予算消化の拡大は選抜層の点数追加に委ねる (1 点あたりの stake は変更しない).
    """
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
    scaled_down, stake_scaling_applied = _scale_down_to_budget(
        capped,
        b_disp=b_disp,
        per_ticket_cap=per_ticket_cap,
        kelly_max=kelly_max,
    )

    return TacticStakePolicyResult(
        tickets=scaled_down,
        b_disp=b_disp,
        per_ticket_cap_jpy=per_ticket_cap,
        stake_scaling_applied=stake_scaling_applied,
    )
