"""単体レース最適化モードのチケット選抜ロジック."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import structlog

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.models.prediction import BetType, PredictionTicket

logger = structlog.get_logger()

_REPAIRABLE_GATE_REASONS = frozenset(
    {
        "single_race_gate_max_concentration_share",
        "single_race_gate_min_ticket_count",
        "tactic_min_distinct_horses",
    }
)

_PENDING_UNTIL_MIN_TICKETS_GATE_REASONS = frozenset(
    {
        "single_race_gate_min_ticket_count",
        "tactic_min_distinct_horses",
    }
)

_INCREMENTAL_SELECTION_GATE_REASONS = frozenset(
    {
        "single_race_gate_max_concentration_share",
        "tactic_min_distinct_horses",
    }
)

_BET_UNIT_JPY = 100

# カバー通過で複勝・ワイド等を優先する順序(小さいほど先)
_COVER_BET_TYPE_PRIORITY: dict[BetType, int] = {
    "show": 0,
    "wide": 1,
    "frame_quinella": 2,
    "quinella": 3,
    "win": 4,
    "exacta": 5,
    "trio": 6,
    "trifecta": 7,
}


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
    # confidence を券別的中確率の代理とした「少なくとも1枚的中」の推定確率 (独立近似)
    estimated_or_hit_probability: float
    gate_passed: bool
    gate_reasons: tuple[str, ...]


def scale_single_race_selected_stakes(
    tickets: list[PredictionTicket],
    *,
    params: PortfolioParams,
    budget_cap: int,
) -> list[PredictionTicket]:
    """採用済みチケットの推奨額を、単体レース予算上限に沿って比例拡大する.

    候補の ``recommended_bet_unit`` は Kelly / 固定額由来で予算上限と独立に決まるため、
    選抜後の合計が ``budget_cap`` を大きく下回ることがある。UI 上の「レース予算」と
    推奨投資の合計が乖離しないよう、券種別・馬別の比率上限および ``kelly_max_bet_per_ticket``
    を保ちつつ拡大する。拡大余地がない場合は入力をそのまま返す。
    """
    if not tickets or budget_cap <= 0:
        return tickets
    total = sum(ticket.recommended_bet_unit for ticket in tickets)
    if total <= 0 or total >= budget_cap:
        return tickets

    kelly_max = max(int(params.kelly_max_bet_per_ticket), _BET_UNIT_JPY)
    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_cap = int(budget_cap * max_share)
    per_horse_cap = int(budget_cap * max_horse_share)

    by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    by_horse: dict[int, int] = {}
    for ticket in tickets:
        by_type[ticket.bet_type] += ticket.recommended_bet_unit
        for hn in _ticket_horse_numbers(ticket):
            by_horse[hn] = by_horse.get(hn, 0) + ticket.recommended_bet_unit

    s_max = float(budget_cap) / float(total)
    if per_type_cap > 0:
        for _bet_type, type_spend in by_type.items():
            if type_spend > 0:
                s_max = min(s_max, float(per_type_cap) / float(type_spend))
    if per_horse_cap > 0:
        for horse_spend in by_horse.values():
            if horse_spend > 0:
                s_max = min(s_max, float(per_horse_cap) / float(horse_spend))
    for ticket in tickets:
        u = ticket.recommended_bet_unit
        if u > 0:
            s_max = min(s_max, float(kelly_max) / float(u))

    if s_max < 1.0 - 1e-9:
        return tickets

    scaled: list[PredictionTicket] = []
    for ticket in tickets:
        u = ticket.recommended_bet_unit
        next_unit = int((float(u) * s_max) // _BET_UNIT_JPY) * _BET_UNIT_JPY
        next_unit = min(next_unit, kelly_max)
        next_unit = max(next_unit, _BET_UNIT_JPY)
        scaled.append(ticket.model_copy(update={"recommended_bet_unit": next_unit}))

    current_sum = sum(t.recommended_bet_unit for t in scaled)
    if current_sum > budget_cap:
        scale = float(budget_cap) / float(max(current_sum, 1))
        adjusted: list[PredictionTicket] = []
        for ticket in scaled:
            nu = int(ticket.recommended_bet_unit * scale) // _BET_UNIT_JPY * _BET_UNIT_JPY
            nu = max(nu, _BET_UNIT_JPY)
            adjusted.append(ticket.model_copy(update={"recommended_bet_unit": nu}))
        scaled = adjusted

    return scaled


def scale_single_race_selected_stakes_to_util_target(
    tickets: list[PredictionTicket],
    *,
    params: PortfolioParams,
    budget_cap: int,
    util_target: float = 0.85,
) -> list[PredictionTicket]:
    """採用済みチケットの合計を ``budget_cap * util_target`` 付近まで拡大する.

    ``scale_single_race_selected_stakes`` は ``budget_cap`` 満額を上限とするが、
    ``kelly_max_bet_per_ticket`` と券種・馬シェアで頭打ちになりやすい。
    候補標準の「消化 ~85%」は本関数で、目標投資額と 1 点あたり下限に合わせて Kelly 上限を
    選抜後のみ一時緩和してから比例拡大する。
    """
    if not tickets or budget_cap <= 0:
        return tickets
    util = min(max(float(util_target), 0.0), 1.0)
    if util <= 1e-9:
        return scale_single_race_selected_stakes(tickets, params=params, budget_cap=budget_cap)

    spend_target = int(int(budget_cap) * util)
    spend_target = max(_BET_UNIT_JPY, spend_target // _BET_UNIT_JPY * _BET_UNIT_JPY)
    spend_target = min(spend_target, budget_cap)
    if spend_target <= 0:
        return tickets

    n_tickets = len(tickets)
    per_ticket_floor = max(_BET_UNIT_JPY, (spend_target + n_tickets - 1) // n_tickets)
    per_ticket_floor = ((per_ticket_floor + _BET_UNIT_JPY - 1) // _BET_UNIT_JPY) * _BET_UNIT_JPY
    per_ticket_floor = min(per_ticket_floor, budget_cap)

    share_floor = min(1.0, float(spend_target) / float(max(budget_cap, 1)) + 0.02)
    relaxed_kelly = max(int(params.kelly_max_bet_per_ticket), per_ticket_floor)
    relaxed = params.model_copy(
        update={
            "kelly_max_bet_per_ticket": relaxed_kelly,
            "single_race_max_share_per_bet_type": max(
                float(params.single_race_max_share_per_bet_type),
                share_floor,
            ),
            "single_race_max_share_per_horse": max(
                float(params.single_race_max_share_per_horse),
                share_floor,
            ),
        }
    )
    scaled = scale_single_race_selected_stakes(
        tickets,
        params=relaxed,
        budget_cap=spend_target,
    )
    current = sum(ticket.recommended_bet_unit for ticket in scaled)
    if current < spend_target - _BET_UNIT_JPY and spend_target < budget_cap:
        scaled = scale_single_race_selected_stakes(
            scaled,
            params=relaxed,
            budget_cap=budget_cap,
        )
    return scaled


def _ticket_hit_probability_proxy(ticket: PredictionTicket) -> float:
    """券の confidence を [ε, 1-ε] に収め、OR 積の数値安定性を確保する."""
    p = float(ticket.confidence)
    return min(max(p, 1e-9), 1.0 - 1e-9)


def _or_hit_probability(tickets: Sequence[PredictionTicket]) -> float:
    """少なくとも1枚が当たる確率の独立近似: 1 - Π(1 - p_i)."""
    if not tickets:
        return 0.0
    log_survival = 0.0
    for t in tickets:
        p = _ticket_hit_probability_proxy(t)
        log_survival += math.log1p(-p)
    # log_survival <= 0、枚数が多いと極めて負になりうる
    return 1.0 - math.exp(min(log_survival, 0.0))


def _can_add_single_race_ticket(
    *,
    ticket: PredictionTicket,
    selected: list[PredictionTicket],
    total_spend: int,
    budget: int,
    max_tickets_total: int,
    spending_by_type: dict[BetType, int],
    count_by_type: dict[BetType, int],
    spending_by_horse: dict[int, int],
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None = None,
    max_distinct_horses: int | None = None,
) -> bool:
    if len(selected) >= max_tickets_total:
        return False
    if total_spend + ticket.recommended_bet_unit > budget:
        return False
    bet_type = ticket.bet_type
    if per_type_budget_caps is not None:
        type_budget_limit = per_type_budget_caps.get(bet_type, 0)
        if type_budget_limit <= 0:
            return False
        if spending_by_type[bet_type] + ticket.recommended_bet_unit > type_budget_limit:
            return False
    elif spending_by_type[bet_type] + ticket.recommended_bet_unit > per_type_budget_cap:
        return False
    per_type_limit = per_type_count_cap
    if max_tickets_by_type_override:
        per_type_limit = min(per_type_limit, max_tickets_by_type_override.get(bet_type, per_type_limit))
    if count_by_type[bet_type] >= per_type_limit:
        return False
    if per_horse_budget_cap <= 0:
        return False
    horse_numbers = _ticket_horse_numbers(ticket)
    if max_distinct_horses is not None:
        current_horses = {horse for t in selected for horse in _ticket_horse_numbers(t)}
        trial_horses = current_horses | set(horse_numbers)
        if len(trial_horses) > max_distinct_horses:
            return False
    return not any(
        spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit > per_horse_budget_cap
        for horse_number in horse_numbers
    )


def _apply_selected_ticket(
    ticket: PredictionTicket,
    *,
    spending_by_type: dict[BetType, int],
    count_by_type: dict[BetType, int],
    spending_by_horse: dict[int, int],
    total_spend: int,
) -> tuple[dict[BetType, int], dict[BetType, int], dict[int, int], int]:
    """状態辞書をコピー更新して返す(限界貪欲で試行錯誤するため)."""
    st = dict(spending_by_type)
    ct = dict(count_by_type)
    sh = dict(spending_by_horse)
    bet_type = ticket.bet_type
    st[bet_type] = st[bet_type] + ticket.recommended_bet_unit
    ct[bet_type] = ct[bet_type] + 1
    for horse_number in _ticket_horse_numbers(ticket):
        sh[horse_number] = sh.get(horse_number, 0) + ticket.recommended_bet_unit
    return st, ct, sh, total_spend + ticket.recommended_bet_unit


def optimize_single_race_tickets(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
    per_type_budget_caps: dict[BetType, int] | None = None,
    enforce_distinct_horse_limits: bool = False,
    allow_gate_repair: bool = True,
) -> SingleRaceOptimizationResult:
    """単体レース向け制約で候補チケットを選抜する.

    目的は期待利益(円)の加重に集中度・枚数項を加えた複合である。
    ``single_race_objective_or_hit_weight > 0`` のときは、confidence を券別的中確率の代理とした
    「少なくとも1枚的中」確率(独立近似)の限界増分を目的に含め、限界貪欲で選抜する(MILP 非対応)。

    制約:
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
    if per_type_budget_caps is not None:
        feasible = [ticket for ticket in feasible if per_type_budget_caps.get(ticket.bet_type, 0) > 0]
    if not feasible:
        return _empty_result()

    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_budget_cap = int(budget * max_share)
    per_horse_budget_cap = int(budget * max_horse_share)
    if per_type_budget_caps is not None:
        per_type_count_cap = max(1, int(params.single_race_max_tickets_per_bet_type))
    else:
        per_type_count_cap = max(1, int(max_tickets_total * max_share))
        if params.single_race_max_tickets_per_bet_type > 0:
            per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)
    if max_tickets_by_type_override and per_type_budget_caps is None:
        per_type_count_cap = min(
            per_type_count_cap,
            max(max_tickets_by_type_override.get(bet_type, per_type_count_cap) for bet_type in ALL_BET_TYPES),
        )

    max_distinct_horses = max(int(params.single_race_max_distinct_horses), 1) if enforce_distinct_horse_limits else None

    w_or = float(params.single_race_objective_or_hit_weight)
    if w_or > 0.0:
        selected = _greedy_select_marginal_or_hit(
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        )
    else:
        sorted_candidates = sorted(
            feasible,
            key=lambda ticket: (
                _ticket_expected_profit(ticket),
                ticket.expected_return_index,
                ticket.confidence,
            ),
            reverse=True,
        )
        spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
        count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
        spending_by_horse: dict[int, int] = {}
        selected = []
        total_spend = 0
        for ticket in sorted_candidates:
            if _incremental_selection_gate_violations(
                selected=selected,
                ticket=ticket,
                params=params,
                enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            ):
                continue
            if not _can_add_single_race_ticket(
                ticket=ticket,
                selected=selected,
                total_spend=total_spend,
                budget=budget,
                max_tickets_total=max_tickets_total,
                spending_by_type=spending_by_type,
                count_by_type=count_by_type,
                spending_by_horse=spending_by_horse,
                per_type_budget_cap=per_type_budget_cap,
                per_horse_budget_cap=per_horse_budget_cap,
                per_type_count_cap=per_type_count_cap,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                max_distinct_horses=max_distinct_horses,
            ):
                continue
            selected.append(ticket)
            total_spend += ticket.recommended_bet_unit
            count_by_type[ticket.bet_type] += 1
            spending_by_type[ticket.bet_type] += ticket.recommended_bet_unit
            for horse_number in _ticket_horse_numbers(ticket):
                spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    return _finalize_single_race_selection(
        selected=selected,
        feasible=feasible,
        params=params,
        budget=budget,
        max_tickets_total=max_tickets_total,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        per_type_count_cap=per_type_count_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        max_distinct_horses=max_distinct_horses,
        allow_gate_repair=allow_gate_repair,
    )


def _tactic_gate_marginal_bonus(
    *,
    ticket: PredictionTicket,
    selected: list[PredictionTicket],
    params: PortfolioParams,
) -> float:
    """min_distinct / min_tickets 未達時に新規馬・枚数を優先する限界加点."""
    min_distinct = max(1, int(params.single_race_min_distinct_horses))
    min_tickets = max(1, int(params.single_race_gate_min_ticket_count))
    current_horses = distinct_horse_numbers(selected)
    trial_horses = current_horses | set(_ticket_horse_numbers(ticket))
    bonus = 0.0
    if len(current_horses) < min_distinct:
        new_horses = len(trial_horses) - len(current_horses)
        if new_horses > 0:
            bonus += 1_000.0 * float(new_horses)
    if len(selected) < min_tickets:
        bonus += 500.0
    selected_types = {ticket.bet_type for ticket in selected}
    if len(selected) < min_tickets and ticket.bet_type not in selected_types:
        bonus += 800.0
    return bonus


def _extend_selection_for_tactic_gates(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    max_distinct_horses: int | None,
) -> list[PredictionTicket]:
    """初回貪欲後も tactic ゲート未達なら、新規馬・枚数を優先して追加する."""
    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    spending_by_horse: dict[int, int] = {}
    working = list(selected)
    total_spend = 0
    selected_keys: set[tuple[object, ...]] = set()
    for ticket in working:
        selected_keys.add(_ticket_dedup_key(ticket))
        total_spend += ticket.recommended_bet_unit
        count_by_type[ticket.bet_type] += 1
        spending_by_type[ticket.bet_type] += ticket.recommended_bet_unit
        for horse_number in _ticket_horse_numbers(ticket):
            spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    while len(working) < max_tickets_total:
        gate_reasons = _selection_gate_reasons(working, params, enforce_distinct_horse_limits=True)
        if "tactic_min_distinct_horses" not in gate_reasons and "single_race_gate_min_ticket_count" not in gate_reasons:
            break

        best_ticket: PredictionTicket | None = None
        best_rank: tuple[float, float, float, int] | None = None
        for ticket in feasible:
            key = _ticket_dedup_key(ticket)
            if key in selected_keys:
                continue
            if _incremental_selection_gate_violations(
                selected=working,
                ticket=ticket,
                params=params,
                enforce_distinct_horse_limits=True,
            ):
                continue
            if not _can_add_single_race_ticket(
                ticket=ticket,
                selected=working,
                total_spend=total_spend,
                budget=budget,
                max_tickets_total=max_tickets_total,
                spending_by_type=spending_by_type,
                count_by_type=count_by_type,
                spending_by_horse=spending_by_horse,
                per_type_budget_cap=per_type_budget_cap,
                per_horse_budget_cap=per_horse_budget_cap,
                per_type_count_cap=per_type_count_cap,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                max_distinct_horses=max_distinct_horses,
            ):
                continue
            gate_bonus = _tactic_gate_marginal_bonus(ticket=ticket, selected=working, params=params)
            rank = (
                gate_bonus,
                _ticket_expected_profit(ticket),
                float(ticket.expected_return_index),
                -int(ticket.horse_number),
            )
            if best_rank is None or rank > best_rank:
                best_rank = rank
                best_ticket = ticket

        if best_ticket is None:
            break

        working.append(best_ticket)
        selected_keys.add(_ticket_dedup_key(best_ticket))
        spending_by_type, count_by_type, spending_by_horse, total_spend = _apply_selected_ticket(
            best_ticket,
            spending_by_type=spending_by_type,
            count_by_type=count_by_type,
            spending_by_horse=spending_by_horse,
            total_spend=total_spend,
        )

    return working


def _greedy_select_marginal_or_hit(
    *,
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None = None,
    max_distinct_horses: int | None = None,
    enforce_distinct_horse_limits: bool = False,
) -> list[PredictionTicket]:
    """期待利益に single_race_objective_profit_sum_weight を掛けた限界に OR 的中の限界増分を加えて貪欲に選抜する."""
    w_sum = float(params.single_race_objective_profit_sum_weight)
    w_or = float(params.single_race_objective_or_hit_weight)
    w_n = float(params.single_race_objective_ticket_count_weight)
    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    spending_by_horse: dict[int, int] = {}
    selected: list[PredictionTicket] = []
    total_spend = 0
    selected_keys: set[tuple[object, ...]] = set()

    while len(selected) < max_tickets_total:
        or_base = _or_hit_probability(selected)
        best_ticket: PredictionTicket | None = None
        best_rank: tuple[float, float, float, int] | None = None

        for ticket in feasible:
            key = _ticket_dedup_key(ticket)
            if key in selected_keys:
                continue
            if _incremental_selection_gate_violations(
                selected=selected,
                ticket=ticket,
                params=params,
                enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            ):
                continue
            if not _can_add_single_race_ticket(
                ticket=ticket,
                selected=selected,
                total_spend=total_spend,
                budget=budget,
                max_tickets_total=max_tickets_total,
                spending_by_type=spending_by_type,
                count_by_type=count_by_type,
                spending_by_horse=spending_by_horse,
                per_type_budget_cap=per_type_budget_cap,
                per_horse_budget_cap=per_horse_budget_cap,
                per_type_count_cap=per_type_count_cap,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                max_distinct_horses=max_distinct_horses,
            ):
                continue
            profit_c = _ticket_expected_profit(ticket)
            or_new = _or_hit_probability([*selected, ticket])
            marginal_or = or_new - or_base
            gate_bonus = (
                _tactic_gate_marginal_bonus(ticket=ticket, selected=selected, params=params)
                if max_distinct_horses is not None
                else 0.0
            )
            w_conc = float(params.single_race_objective_concentration_penalty_weight)
            marginal_conc = 0.0
            if w_conc > 0.0 and selected:
                conc_before = _concentration_share(selected)
                conc_after = _concentration_share([*selected, ticket])
                marginal_conc = (conc_after - conc_before) * 1000.0 * w_conc
            marginal = w_sum * profit_c + w_or * marginal_or + w_n + gate_bonus - marginal_conc
            rank = (
                marginal,
                float(ticket.expected_return_index),
                float(ticket.confidence),
                -int(ticket.horse_number),
            )
            if best_rank is None or rank > best_rank:
                best_rank = rank
                best_ticket = ticket

        if best_ticket is None:
            break
        selected.append(best_ticket)
        selected_keys.add(_ticket_dedup_key(best_ticket))
        spending_by_type, count_by_type, spending_by_horse, total_spend = _apply_selected_ticket(
            best_ticket,
            spending_by_type=spending_by_type,
            count_by_type=count_by_type,
            spending_by_horse=spending_by_horse,
            total_spend=total_spend,
        )

    return selected


def _ticket_dedup_key(ticket: PredictionTicket) -> tuple[object, ...]:
    return (
        ticket.race_id,
        ticket.bet_type,
        ticket.horse_number,
        ticket.horse_number_2,
        ticket.horse_number_3,
    )


def _count_exacta_by_second(tickets: Sequence[PredictionTicket]) -> dict[int, int]:
    """馬単の2着馬番ごとの枚数."""
    out: dict[int, int] = {}
    for t in tickets:
        if t.bet_type == "exacta" and t.horse_number_2 is not None:
            s = t.horse_number_2
            out[s] = out.get(s, 0) + 1
    return out


def _cover_exacta_same_second_relaxed_ok(ticket: PredictionTicket, params: PortfolioParams) -> bool:
    """第2段で同一2着の馬単を追加する際の ERI・期待利益の緩和条件."""
    if ticket.bet_type != "exacta":
        return False
    min_eri = max(float(params.single_race_cover_exacta_same_second_min_eri), 1.0)
    if float(ticket.expected_return_index) < min_eri:
        return False
    min_profit = max(float(params.single_race_cover_exacta_same_second_min_expected_profit_jpy), 0.0)
    return _ticket_expected_profit(ticket) >= min_profit


def _incremental_selection_gate_violations(
    *,
    selected: list[PredictionTicket],
    ticket: PredictionTicket,
    params: PortfolioParams,
    enforce_distinct_horse_limits: bool,
) -> list[str]:
    """1 点追加試行で即判定すべきゲート違反を返す (枚数・異馬数不足は min 枚数未満では保留)."""
    if not enforce_distinct_horse_limits and len({t.bet_type for t in selected} | {ticket.bet_type}) <= 1:
        return []
    trial = [*selected, ticket]
    reasons = _selection_gate_reasons(
        trial,
        params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    min_tickets = max(1, int(params.single_race_gate_min_ticket_count))
    filtered: list[str] = []
    for reason in reasons:
        if reason not in _INCREMENTAL_SELECTION_GATE_REASONS:
            continue
        if reason in _PENDING_UNTIL_MIN_TICKETS_GATE_REASONS and len(trial) < min_tickets:
            continue
        filtered.append(reason)
    return filtered


def _reselect_gate_feasible_greedy(
    *,
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    enforce_distinct_horse_limits: bool,
    max_distinct_horses: int | None,
) -> list[PredictionTicket] | None:
    """ゲート逐次チェック付き貪欲で feasible な選抜をゼロから組み立てる."""
    if float(params.single_race_objective_or_hit_weight) > 0.0:
        selected = _greedy_select_marginal_or_hit(
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        )
    else:
        sorted_candidates = sorted(
            feasible,
            key=lambda ticket: (
                _ticket_expected_profit(ticket),
                ticket.expected_return_index,
                ticket.confidence,
            ),
            reverse=True,
        )
        spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
        count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
        spending_by_horse: dict[int, int] = {}
        selected = []
        total_spend = 0
        for ticket in sorted_candidates:
            if _incremental_selection_gate_violations(
                selected=selected,
                ticket=ticket,
                params=params,
                enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            ):
                continue
            if not _can_add_single_race_ticket(
                ticket=ticket,
                selected=selected,
                total_spend=total_spend,
                budget=budget,
                max_tickets_total=max_tickets_total,
                spending_by_type=spending_by_type,
                count_by_type=count_by_type,
                spending_by_horse=spending_by_horse,
                per_type_budget_cap=per_type_budget_cap,
                per_horse_budget_cap=per_horse_budget_cap,
                per_type_count_cap=per_type_count_cap,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                max_distinct_horses=max_distinct_horses,
            ):
                continue
            selected.append(ticket)
            total_spend += ticket.recommended_bet_unit
            count_by_type[ticket.bet_type] += 1
            spending_by_type[ticket.bet_type] += ticket.recommended_bet_unit
            for horse_number in _ticket_horse_numbers(ticket):
                spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    if enforce_distinct_horse_limits:
        selected = _extend_selection_for_tactic_gates(
            selected=selected,
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
        )

    if _selection_gate_reasons(selected, params, enforce_distinct_horse_limits=enforce_distinct_horse_limits):
        return None
    return selected


def _selection_gate_reasons(
    selected: list[PredictionTicket],
    params: PortfolioParams,
    *,
    enforce_distinct_horse_limits: bool = False,
) -> list[str]:
    """単体レース最適化のゲート違反理由を列挙する(空なら通過)."""
    expected_profits = sorted(_ticket_expected_profit(ticket) for ticket in selected)
    expected_profit_sum = float(sum(expected_profits))
    expected_profit_p10 = _quantile(expected_profits, 0.1)
    concentration_share = _concentration_share(selected)
    ticket_count = len(selected)
    gate_reasons: list[str] = []
    if expected_profit_sum < float(params.single_race_min_total_expected_profit_jpy):
        gate_reasons.append("min_total_expected_profit_jpy")
    if ticket_count < max(1, int(params.single_race_gate_min_ticket_count)):
        gate_reasons.append("single_race_gate_min_ticket_count")
    if expected_profit_p10 < float(params.single_race_gate_min_profit_p10_jpy):
        gate_reasons.append("single_race_gate_min_profit_p10_jpy")
    bet_types_in_selection = {ticket.bet_type for ticket in selected}
    if len(bet_types_in_selection) > 1 and concentration_share > min(
        max(float(params.single_race_gate_max_concentration_share), 0.0), 1.0
    ):
        gate_reasons.append("single_race_gate_max_concentration_share")
    if enforce_distinct_horse_limits:
        distinct_horses = len(distinct_horse_numbers(selected))
        if distinct_horses < max(1, int(params.single_race_min_distinct_horses)):
            gate_reasons.append("tactic_min_distinct_horses")
    return gate_reasons


def _build_sorted_cover_pool_single_race(
    candidate_pool: Sequence[PredictionTicket],
    *,
    primary_keys: set[tuple[object, ...]],
    primary_exacta_by_second: dict[int, int],
    ev_thresholds: Mapping[BetType, float],
    cover_floor: float,
    params: PortfolioParams,
) -> list[PredictionTicket]:
    """第1段に無い候補から、カバー通過用のプールを構築して優先順位でソートする."""
    cover_pool: list[PredictionTicket] = []
    for ticket in candidate_pool:
        if _ticket_dedup_key(ticket) in primary_keys:
            continue
        eri_t = float(ticket.expected_return_index)
        if eri_t < float(ev_thresholds[ticket.bet_type]):
            continue
        if eri_t < cover_floor:
            continue
        if ticket.bet_type == "exacta" and ticket.horse_number_2 is not None:
            s = ticket.horse_number_2
            if primary_exacta_by_second.get(s, 0) >= 1 and not _cover_exacta_same_second_relaxed_ok(ticket, params):
                continue
        cover_pool.append(ticket)
    cover_pool.sort(
        key=lambda t: (
            _COVER_BET_TYPE_PRIORITY[t.bet_type],
            -t.confidence,
            -t.expected_return_index,
        )
    )
    return cover_pool


def _greedy_append_cover_tickets_single_race(
    primary: list[PredictionTicket],
    cover_pool: list[PredictionTicket],
    *,
    cover_ceiling: int,
    max_tickets_total: int,
    per_type_count_cap: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    params: PortfolioParams,
) -> list[PredictionTicket]:
    """プールから予算・枚数制約下で貪欲にチケットを追加したリストを返す."""
    total_spend = sum(t.recommended_bet_unit for t in primary)
    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    spending_by_horse: dict[int, int] = {}
    for t in primary:
        spending_by_type[t.bet_type] += t.recommended_bet_unit
        count_by_type[t.bet_type] += 1
        for hn in _ticket_horse_numbers(t):
            spending_by_horse[hn] = spending_by_horse.get(hn, 0) + t.recommended_bet_unit

    selected = list(primary)
    cover_extra_exacta_by_second: dict[int, int] = {}
    max_same_second_extra = max(0, int(params.single_race_cover_exacta_same_second_max_extra_per_second))

    for ticket in cover_pool:
        if len(selected) >= max_tickets_total:
            break
        if total_spend + ticket.recommended_bet_unit > cover_ceiling:
            continue
        bet_type = ticket.bet_type
        per_type_limit = per_type_count_cap
        if max_tickets_by_type_override:
            per_type_limit = min(per_type_limit, max_tickets_by_type_override.get(bet_type, per_type_limit))
        if count_by_type[bet_type] >= per_type_limit:
            continue
        if spending_by_type[bet_type] + ticket.recommended_bet_unit > per_type_budget_cap:
            continue
        if per_horse_budget_cap <= 0:
            continue
        horse_numbers = _ticket_horse_numbers(ticket)
        if any(
            spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit > per_horse_budget_cap
            for horse_number in horse_numbers
        ):
            continue
        if ticket.bet_type == "exacta" and ticket.horse_number_2 is not None:
            s = ticket.horse_number_2
            n_same_second = sum(1 for t in selected if t.bet_type == "exacta" and t.horse_number_2 == s)
            if n_same_second >= 1:
                if not _cover_exacta_same_second_relaxed_ok(ticket, params):
                    continue
                if cover_extra_exacta_by_second.get(s, 0) >= max_same_second_extra:
                    continue

        selected.append(ticket)
        total_spend += ticket.recommended_bet_unit
        count_by_type[bet_type] += 1
        spending_by_type[bet_type] += ticket.recommended_bet_unit
        for horse_number in horse_numbers:
            spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit
        if ticket.bet_type == "exacta" and ticket.horse_number_2 is not None:
            s = ticket.horse_number_2
            n_before = sum(1 for t in selected[:-1] if t.bet_type == "exacta" and t.horse_number_2 == s)
            if n_before >= 1:
                cover_extra_exacta_by_second[s] = cover_extra_exacta_by_second.get(s, 0) + 1

    return selected


def append_single_race_cover_pass(
    *,
    primary: list[PredictionTicket],
    candidate_pool: Sequence[PredictionTicket],
    ev_thresholds: Mapping[BetType, float],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> list[PredictionTicket]:
    """第1段選抜の後に残予算でカバー券を貪欲に追加する.

    - 券種は複勝・ワイド・馬連を優先し、馬単は原則同一2着を増やさない。
    - 例外: ERI・期待利益が `single_race_cover_exacta_same_second_*` を満たす馬単は、
      同一2着でも `single_race_cover_exacta_same_second_max_extra_per_second` 枚まで追加し得る。
    - ERI は第1段しきい値より `single_race_cover_eri_discount` だけ緩めた下限を用いる(最低1.0)。
    - `single_race_cover_pass_extra_budget_jpy` が正のとき、第1段のレース予算に上乗せした上限まで第2段で追加し得る。
    - 合計が単体レースゲートを満たさなくなる場合は追加を破棄し primary を返す。
    """
    if not params.single_race_cover_pass_enabled or not primary:
        return primary

    budget_base = resolve_single_race_budget(params=params)
    if budget_cap_override is not None:
        budget_base = min(budget_base, max(budget_cap_override, 0))
    if budget_base <= 0:
        return primary

    extra = max(0, int(params.single_race_cover_pass_extra_budget_jpy))
    cover_ceiling = budget_base + extra

    max_tickets_total = max(params.single_race_max_tickets_total, 0)
    if max_tickets_total <= 0:
        return primary

    min_eri_primary = max(params.single_race_min_expected_return_index, 0.0)
    cover_floor = max(1.0, min_eri_primary - max(params.single_race_cover_eri_discount, 0.0))

    primary_keys = {_ticket_dedup_key(t) for t in primary}
    primary_exacta_by_second = _count_exacta_by_second(primary)
    cover_pool = _build_sorted_cover_pool_single_race(
        candidate_pool,
        primary_keys=primary_keys,
        primary_exacta_by_second=primary_exacta_by_second,
        ev_thresholds=ev_thresholds,
        cover_floor=cover_floor,
        params=params,
    )

    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_budget_cap = int(cover_ceiling * max_share)
    per_horse_budget_cap = int(cover_ceiling * max_horse_share)
    per_type_count_cap = max(1, int(max_tickets_total * max_share))
    if params.single_race_max_tickets_per_bet_type > 0:
        per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)
    if max_tickets_by_type_override:
        per_type_count_cap = min(
            per_type_count_cap,
            max(max_tickets_by_type_override.get(bet_type, per_type_count_cap) for bet_type in ALL_BET_TYPES),
        )

    selected = _greedy_append_cover_tickets_single_race(
        primary,
        cover_pool,
        cover_ceiling=cover_ceiling,
        max_tickets_total=max_tickets_total,
        per_type_count_cap=per_type_count_cap,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        params=params,
    )

    if len(selected) == len(primary):
        return primary

    if _selection_gate_reasons(selected, params):
        return primary
    return selected


def optimize_single_race_tickets_milp(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
    per_type_budget_caps: dict[BetType, int] | None = None,
    enforce_distinct_horse_limits: bool = False,
) -> SingleRaceOptimizationResult:
    """単体レース向け制約で MILP 最適化を行う."""
    if float(params.single_race_objective_or_hit_weight) > 0.0:
        return optimize_single_race_tickets(
            candidates=candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        )
    if not candidates:
        return _empty_result()
    try:
        selected = _solve_single_race_milp(
            candidates=candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
        )
        if selected is None:
            return optimize_single_race_tickets(
                candidates=candidates,
                params=params,
                budget_cap_override=budget_cap_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            )
        budget = resolve_single_race_budget(params=params)
        if budget_cap_override is not None:
            budget = min(budget, max(budget_cap_override, 0))
        min_eri = max(params.single_race_min_expected_return_index, 0.0)
        milp_feasible = [ticket for ticket in candidates if ticket.expected_return_index >= min_eri]
        if per_type_budget_caps is not None:
            milp_feasible = [ticket for ticket in milp_feasible if per_type_budget_caps.get(ticket.bet_type, 0) > 0]
        max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
        per_type_budget_cap = int(budget * max_share)
        per_horse_budget_cap = int(budget * min(max(params.single_race_max_share_per_horse, 0.0), 1.0))
        max_tickets_total = max(params.single_race_max_tickets_total, 0)
        if per_type_budget_caps is not None:
            per_type_count_cap = max(1, int(params.single_race_max_tickets_per_bet_type))
        else:
            per_type_count_cap = max(1, int(max_tickets_total * max_share))
            if params.single_race_max_tickets_per_bet_type > 0:
                per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)
        max_distinct_horses = (
            max(int(params.single_race_max_distinct_horses), 1) if enforce_distinct_horse_limits else None
        )
        return _finalize_single_race_selection(
            selected=selected,
            feasible=milp_feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            max_distinct_horses=max_distinct_horses,
        )
    except Exception:
        return optimize_single_race_tickets(
            candidates=candidates,
            params=params,
            budget_cap_override=budget_cap_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        )


def _solve_single_race_milp(
    *,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None = None,
) -> list[PredictionTicket] | None:
    import pulp

    budget = resolve_single_race_budget(params=params)
    if budget_cap_override is not None:
        budget = min(budget, max(budget_cap_override, 0))
    if budget <= 0:
        return []

    min_eri = max(params.single_race_min_expected_return_index, 0.0)
    feasible = [ticket for ticket in candidates if ticket.expected_return_index >= min_eri]
    if per_type_budget_caps is not None:
        feasible = [ticket for ticket in feasible if per_type_budget_caps.get(ticket.bet_type, 0) > 0]
    if not feasible:
        return []
    max_tickets_total = max(params.single_race_max_tickets_total, 0)
    if max_tickets_total <= 0:
        return []

    max_share = min(max(params.single_race_max_share_per_bet_type, 0.0), 1.0)
    max_horse_share = min(max(params.single_race_max_share_per_horse, 0.0), 1.0)
    per_type_budget_cap = int(budget * max_share)
    per_horse_budget_cap = int(budget * max_horse_share)
    if per_type_budget_caps is not None:
        per_type_count_cap = max(1, int(params.single_race_max_tickets_per_bet_type))
    else:
        per_type_count_cap = max(1, int(max_tickets_total * max_share))
        if params.single_race_max_tickets_per_bet_type > 0:
            per_type_count_cap = min(per_type_count_cap, params.single_race_max_tickets_per_bet_type)

    idx = list(range(len(feasible)))
    prob = pulp.LpProblem("single_race_ticket_selection", pulp.LpMaximize)
    x = [prob.add_variable(f"x_{i}", cat="Binary") for i in idx]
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
        if per_type_budget_caps is not None:
            type_budget_limit = per_type_budget_caps.get(bet_type, 0)
            if type_budget_limit <= 0:
                continue
            prob += pulp.lpSum(x[i] * feasible[i].recommended_bet_unit for i in bt_idx) <= type_budget_limit
        else:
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


def _finalize_single_race_selection(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    enforce_distinct_horse_limits: bool,
    max_distinct_horses: int | None,
    allow_gate_repair: bool = True,
) -> SingleRaceOptimizationResult:
    """初回選抜後の tactic 拡張・ゲート判定・必要なら券種組み替え再最適化を行う."""
    if enforce_distinct_horse_limits:
        selected = _extend_selection_for_tactic_gates(
            selected=selected,
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
        )
        selected = _fill_selection_within_budget(
            selected=selected,
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
        )

    result = _build_result(
        selected=selected,
        params=params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    if result.gate_passed or not allow_gate_repair:
        return result

    non_repairable = set(result.gate_reasons) - _REPAIRABLE_GATE_REASONS
    if non_repairable:
        return result

    repaired = _attempt_repair_selection_for_gates(
        selected=selected,
        feasible=feasible,
        params=params,
        gate_reasons=result.gate_reasons,
        budget=budget,
        max_tickets_total=max_tickets_total,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        per_type_count_cap=per_type_count_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        max_distinct_horses=max_distinct_horses,
    )
    if repaired is None:
        return result

    repair_result = _build_result(
        selected=repaired,
        params=params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    if repair_result.gate_passed:
        logger.info(
            "single_race_gate_repair_succeeded",
            gate_reasons_before=list(result.gate_reasons),
            ticket_count=repair_result.ticket_count,
            concentration_share=repair_result.concentration_share,
        )
        return repair_result
    return result


def _attempt_repair_selection_for_gates(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    gate_reasons: tuple[str, ...],
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    enforce_distinct_horse_limits: bool,
    max_distinct_horses: int | None,
) -> list[PredictionTicket] | None:
    """ゲート未達時に券種・組み合わせを組み替えて再選抜する."""
    gate_set = set(gate_reasons)
    working = list(selected)

    if "single_race_gate_max_concentration_share" in gate_set:
        concentration_repaired = _repair_concentration_gate_selection(
            selected=working,
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            enforce_distinct_horse_limits=enforce_distinct_horse_limits,
            max_distinct_horses=max_distinct_horses,
        )
        if concentration_repaired is not None:
            working = concentration_repaired

    if enforce_distinct_horse_limits and (
        "tactic_min_distinct_horses" in gate_set or "single_race_gate_min_ticket_count" in gate_set
    ):
        working = _extend_selection_for_tactic_gates(
            selected=working,
            feasible=feasible,
            params=params,
            budget=budget,
            max_tickets_total=max_tickets_total,
            per_type_budget_cap=per_type_budget_cap,
            per_horse_budget_cap=per_horse_budget_cap,
            per_type_count_cap=per_type_count_cap,
            max_tickets_by_type_override=max_tickets_by_type_override,
            per_type_budget_caps=per_type_budget_caps,
            max_distinct_horses=max_distinct_horses,
        )

    if not _selection_gate_reasons(
        working,
        params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    ):
        return working

    reselected = _reselect_gate_feasible_greedy(
        feasible=feasible,
        params=params,
        budget=budget,
        max_tickets_total=max_tickets_total,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        per_type_count_cap=per_type_count_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        max_distinct_horses=max_distinct_horses,
    )
    if reselected is not None:
        return reselected
    return None


def _dominant_bet_type_by_spend(selected: list[PredictionTicket]) -> BetType | None:
    if not selected:
        return None
    by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    for ticket in selected:
        by_type[ticket.bet_type] += ticket.recommended_bet_unit
    dominant = max(by_type.items(), key=lambda item: item[1])
    if dominant[1] <= 0:
        return None
    return dominant[0]


def _repair_concentration_gate_selection(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    enforce_distinct_horse_limits: bool,
    max_distinct_horses: int | None,
) -> list[PredictionTicket] | None:
    """集中度ゲート未達時、支配券種の低 EV 点を外し別券種で再構成する."""
    min_tickets = max(1, int(params.single_race_gate_min_ticket_count))
    gate_max = min(max(float(params.single_race_gate_max_concentration_share), 0.0), 1.0)
    working = list(selected)
    excluded_keys: set[tuple[object, ...]] = set()
    max_iterations = max(len(feasible), len(working) * 3, 8)

    for _ in range(max_iterations):
        if _concentration_share(working) <= gate_max:
            break
        dominant = _dominant_bet_type_by_spend(working)
        if dominant is None:
            break
        dominant_tickets = [ticket for ticket in working if ticket.bet_type == dominant]
        if len(working) <= min_tickets and len(dominant_tickets) <= 1:
            break
        if not dominant_tickets:
            break
        remove_ticket = min(dominant_tickets, key=_ticket_expected_profit)
        excluded_keys.add(_ticket_dedup_key(remove_ticket))
        working = [ticket for ticket in working if ticket is not remove_ticket]

    dominant_after_trim = _dominant_bet_type_by_spend(working)
    forbid_bet_type: BetType | None = None
    if dominant_after_trim is not None and _concentration_share(working) > gate_max:
        forbid_bet_type = dominant_after_trim

    working = _greedy_fill_selection_preferring_diversity(
        selected=working,
        feasible=feasible,
        params=params,
        budget=budget,
        max_tickets_total=max_tickets_total,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        per_type_count_cap=per_type_count_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        max_distinct_horses=max_distinct_horses,
        excluded_keys=excluded_keys,
        forbid_bet_type=forbid_bet_type,
    )

    gate_reasons = _selection_gate_reasons(
        working,
        params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    if not gate_reasons:
        return working

    if "single_race_gate_max_concentration_share" not in gate_reasons:
        return None

    reoptimized = _reoptimize_with_reduced_dominant_type_cap(
        selected=working,
        feasible=feasible,
        params=params,
        budget_cap_override=budget,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    if reoptimized is not None:
        return reoptimized

    gate_reasons = _selection_gate_reasons(
        working,
        params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )
    if not gate_reasons:
        return working
    return None


def _fill_selection_within_budget(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    max_distinct_horses: int | None,
) -> list[PredictionTicket]:
    """ゲート通過後も残予算・残枠があれば券種分散を優先して追加する."""
    if not selected:
        return selected
    filled = _greedy_fill_selection_preferring_diversity(
        selected=selected,
        feasible=feasible,
        params=params,
        budget=budget,
        max_tickets_total=max_tickets_total,
        per_type_budget_cap=per_type_budget_cap,
        per_horse_budget_cap=per_horse_budget_cap,
        per_type_count_cap=per_type_count_cap,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=per_type_budget_caps,
        max_distinct_horses=max_distinct_horses,
        enforce_distinct_horse_limits=True,
    )
    if _selection_gate_reasons(filled, params, enforce_distinct_horse_limits=True):
        return selected
    return filled


def _greedy_fill_selection_preferring_diversity(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget: int,
    max_tickets_total: int,
    per_type_budget_cap: int,
    per_horse_budget_cap: int,
    per_type_count_cap: int,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    max_distinct_horses: int | None,
    excluded_keys: set[tuple[object, ...]] | None = None,
    forbid_bet_type: BetType | None = None,
    enforce_distinct_horse_limits: bool = False,
) -> list[PredictionTicket]:
    """残予算内で券種分散を優先して候補を追加する."""
    spending_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    count_by_type: dict[BetType, int] = {bet_type: 0 for bet_type in ALL_BET_TYPES}
    spending_by_horse: dict[int, int] = {}
    working = list(selected)
    total_spend = 0
    selected_keys: set[tuple[object, ...]] = set()
    blocked_keys = set(excluded_keys or ())
    for ticket in working:
        selected_keys.add(_ticket_dedup_key(ticket))
        total_spend += ticket.recommended_bet_unit
        count_by_type[ticket.bet_type] += 1
        spending_by_type[ticket.bet_type] += ticket.recommended_bet_unit
        for horse_number in _ticket_horse_numbers(ticket):
            spending_by_horse[horse_number] = spending_by_horse.get(horse_number, 0) + ticket.recommended_bet_unit

    while len(working) < max_tickets_total:
        dominant = _dominant_bet_type_by_spend(working)
        best_ticket: PredictionTicket | None = None
        best_rank: tuple[float, float, float, float, int] | None = None
        for ticket in feasible:
            key = _ticket_dedup_key(ticket)
            if key in selected_keys or key in blocked_keys:
                continue
            if forbid_bet_type is not None and ticket.bet_type == forbid_bet_type:
                continue
            if enforce_distinct_horse_limits and _incremental_selection_gate_violations(
                selected=working,
                ticket=ticket,
                params=params,
                enforce_distinct_horse_limits=True,
            ):
                continue
            if not _can_add_single_race_ticket(
                ticket=ticket,
                selected=working,
                total_spend=total_spend,
                budget=budget,
                max_tickets_total=max_tickets_total,
                spending_by_type=spending_by_type,
                count_by_type=count_by_type,
                spending_by_horse=spending_by_horse,
                per_type_budget_cap=per_type_budget_cap,
                per_horse_budget_cap=per_horse_budget_cap,
                per_type_count_cap=per_type_count_cap,
                max_tickets_by_type_override=max_tickets_by_type_override,
                per_type_budget_caps=per_type_budget_caps,
                max_distinct_horses=max_distinct_horses,
            ):
                continue
            diversity_bonus = 800.0 if dominant is not None and ticket.bet_type != dominant else 0.0
            trial = [*working, ticket]
            conc_after = _concentration_share(trial)
            rank = (
                diversity_bonus,
                -conc_after,
                _ticket_expected_profit(ticket),
                float(ticket.expected_return_index),
                -int(ticket.horse_number),
            )
            if best_rank is None or rank > best_rank:
                best_rank = rank
                best_ticket = ticket

        if best_ticket is None:
            break

        working.append(best_ticket)
        selected_keys.add(_ticket_dedup_key(best_ticket))
        spending_by_type, count_by_type, spending_by_horse, total_spend = _apply_selected_ticket(
            best_ticket,
            spending_by_type=spending_by_type,
            count_by_type=count_by_type,
            spending_by_horse=spending_by_horse,
            total_spend=total_spend,
        )

    return working


def _reoptimize_with_reduced_dominant_type_cap(
    *,
    selected: list[PredictionTicket],
    feasible: list[PredictionTicket],
    params: PortfolioParams,
    budget_cap_override: int | None,
    max_tickets_by_type_override: dict[BetType, int] | None,
    per_type_budget_caps: dict[BetType, int] | None,
    enforce_distinct_horse_limits: bool,
) -> list[PredictionTicket] | None:
    """支配券種 cap を 1 点分削って全体を再選抜する."""
    if per_type_budget_caps is None:
        return None
    dominant = _dominant_bet_type_by_spend(selected)
    if dominant is None:
        return None
    current_cap = per_type_budget_caps.get(dominant, 0)
    reduced_cap = max(0, current_cap - _BET_UNIT_JPY)
    if reduced_cap <= 0 or reduced_cap >= current_cap:
        return None

    adjusted_caps = dict(per_type_budget_caps)
    adjusted_caps[dominant] = reduced_cap
    inner = optimize_single_race_tickets(
        candidates=feasible,
        params=params,
        budget_cap_override=budget_cap_override,
        max_tickets_by_type_override=max_tickets_by_type_override,
        per_type_budget_caps=adjusted_caps,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
        allow_gate_repair=False,
    )
    if not inner.gate_passed:
        return None
    return inner.tickets


def build_single_race_result_from_tickets(
    *, selected: list[PredictionTicket], params: PortfolioParams
) -> SingleRaceOptimizationResult:
    """選抜済みチケットから監査指標を再計算する.

    API のカバー通過・stake scaling 後の最終チケット列に対して objective / gate を揃える用途。
    """
    return _build_result(selected=selected, params=params)


def _build_result(
    *,
    selected: list[PredictionTicket],
    params: PortfolioParams,
    enforce_distinct_horse_limits: bool = False,
) -> SingleRaceOptimizationResult:
    expected_profits = sorted(_ticket_expected_profit(ticket) for ticket in selected)
    expected_profit_sum = float(sum(expected_profits))
    expected_profit_median = _quantile(expected_profits, 0.5)
    expected_profit_p10 = _quantile(expected_profits, 0.1)
    concentration_share = _concentration_share(selected)
    ticket_count = len(selected)
    or_hit = float(_or_hit_probability(selected))
    objective_score = (
        expected_profit_sum * float(params.single_race_objective_profit_sum_weight)
        + expected_profit_median * float(params.single_race_objective_profit_median_weight)
        + expected_profit_p10 * float(params.single_race_objective_profit_p10_weight)
        + float(ticket_count) * float(params.single_race_objective_ticket_count_weight)
        - concentration_share * float(params.single_race_objective_concentration_penalty_weight) * 1000.0
        + or_hit * float(params.single_race_objective_or_hit_weight)
    )
    gate_reasons = _selection_gate_reasons(
        selected,
        params,
        enforce_distinct_horse_limits=enforce_distinct_horse_limits,
    )

    if gate_reasons:
        return SingleRaceOptimizationResult(
            tickets=[],
            objective_score=float(objective_score),
            expected_profit_sum=expected_profit_sum,
            expected_profit_median=expected_profit_median,
            expected_profit_p10=expected_profit_p10,
            ticket_count=ticket_count,
            concentration_share=concentration_share,
            estimated_or_hit_probability=or_hit,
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
        estimated_or_hit_probability=or_hit,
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


def distinct_horse_numbers(tickets: Sequence[PredictionTicket]) -> set[int]:
    """採用チケット集合に含まれる異馬番の集合."""
    horses: set[int] = set()
    for ticket in tickets:
        horses.update(_ticket_horse_numbers(ticket))
    return horses


def _empty_result() -> SingleRaceOptimizationResult:
    return SingleRaceOptimizationResult(
        tickets=[],
        objective_score=0.0,
        expected_profit_sum=0.0,
        expected_profit_median=0.0,
        expected_profit_p10=0.0,
        ticket_count=0,
        concentration_share=0.0,
        estimated_or_hit_probability=0.0,
        gate_passed=False,
        gate_reasons=("no_feasible_tickets",),
    )
