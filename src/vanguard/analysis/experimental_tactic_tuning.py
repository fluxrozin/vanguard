"""戦術プリセット (保守・積極) の実験用チューニングパラメータ."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, fields, replace
from typing import Literal

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import BetType, ProRaceTactic
from vanguard.services.tactic_profile import (
    TacticDelta,
    apply_tactic_delta,
    extract_standard_surface,
    get_tactic_delta,
)

TacticTuneTarget = Literal["conservative", "aggressive"]
OptunaSearchPhase = Literal["wide", "narrow"]

_EXCLUDED_EV_ADD = 5.0
_AGGRESSIVE_EV_SHIFT_BET_TYPES: frozenset[BetType] = frozenset({"win", "show", "wide", "quinella", "exacta", "trio"})


@dataclass(frozen=True)
class TacticTuningParams:
    """戦術 Delta の上書き (Optuna / grid の正本)."""

    tactic: TacticTuneTarget
    min_eri_add: float | None = None
    min_tickets_gate: int | None = None
    ticket_slot_jpy: int | None = None
    max_tickets_ceiling: int | None = None
    gate_max_concentration: float | None = None
    min_total_expected_profit_jpy: int | None = None
    objective_ticket_count_weight: float | None = None
    objective_profit_sum_weight: float | None = None
    objective_concentration_penalty_weight: float | None = None
    # 積極: 主戦券種の EV 加算を下げる (負値で参戦しやすくする)
    ev_primary_adopt_shift: float | None = None
    # 券種別 EV 加算 (保守・積極)
    show_ev_threshold_add: float | None = None
    wide_ev_threshold_add: float | None = None
    frame_quinella_ev_threshold_add: float | None = None
    min_distinct_horses: int | None = None
    show_bet_weight: float | None = None
    wide_bet_weight: float | None = None

    @staticmethod
    def aggressive_defaults() -> TacticTuningParams:
        delta = get_tactic_delta("aggressive")
        assert delta is not None
        return TacticTuningParams(
            tactic="aggressive",
            min_eri_add=delta.min_eri_add,
            min_distinct_horses=delta.min_distinct_horses,
            min_tickets_gate=delta.min_tickets_gate,
            ticket_slot_jpy=delta.ticket_slot_jpy,
            max_tickets_ceiling=delta.max_tickets_ceiling,
            gate_max_concentration=delta.gate_max_concentration,
            min_total_expected_profit_jpy=delta.min_total_expected_profit_jpy,
            objective_ticket_count_weight=delta.objective_weights.ticket_count_weight,
            objective_profit_sum_weight=delta.objective_weights.profit_sum_weight,
            objective_concentration_penalty_weight=delta.objective_weights.concentration_penalty_weight,
            ev_primary_adopt_shift=0.0,
            show_ev_threshold_add=delta.ev_threshold_add["show"],
            wide_ev_threshold_add=delta.ev_threshold_add["wide"],
            show_bet_weight=delta.bet_type_weights["show"],
            wide_bet_weight=delta.bet_type_weights["wide"],
        )

    @staticmethod
    def conservative_defaults() -> TacticTuningParams:
        delta = get_tactic_delta("conservative")
        assert delta is not None
        return TacticTuningParams(
            tactic="conservative",
            min_eri_add=delta.min_eri_add,
            min_tickets_gate=delta.min_tickets_gate,
            ticket_slot_jpy=delta.ticket_slot_jpy,
            max_tickets_ceiling=delta.max_tickets_ceiling,
            gate_max_concentration=delta.gate_max_concentration,
            min_total_expected_profit_jpy=delta.min_total_expected_profit_jpy,
            objective_ticket_count_weight=delta.objective_weights.ticket_count_weight,
            objective_profit_sum_weight=delta.objective_weights.profit_sum_weight,
            objective_concentration_penalty_weight=delta.objective_weights.concentration_penalty_weight,
            show_ev_threshold_add=delta.ev_threshold_add["show"],
            wide_ev_threshold_add=delta.ev_threshold_add["wide"],
            frame_quinella_ev_threshold_add=delta.ev_threshold_add["frame_quinella"],
        )


def _apply_ev_shift_for_aggressive(
    ev_add: dict[BetType, float],
    shift: float,
) -> dict[BetType, float]:
    out = dict(ev_add)
    for bt in _AGGRESSIVE_EV_SHIFT_BET_TYPES:
        if out[bt] >= _EXCLUDED_EV_ADD:
            continue
        out[bt] = max(0.0, out[bt] + shift)
    return out


def merge_tactic_delta_with_tuning(
    base: TacticDelta,
    tuning: TacticTuningParams,
) -> TacticDelta:
    """正本 Delta にチューニング上書きを合成する."""
    ev_add = dict(base.ev_threshold_add)
    if tuning.tactic == "aggressive":
        if tuning.ev_primary_adopt_shift is not None:
            ev_add = _apply_ev_shift_for_aggressive(ev_add, tuning.ev_primary_adopt_shift)
        if tuning.show_ev_threshold_add is not None:
            ev_add["show"] = tuning.show_ev_threshold_add
        if tuning.wide_ev_threshold_add is not None:
            ev_add["wide"] = tuning.wide_ev_threshold_add
    if tuning.tactic == "conservative":
        if tuning.show_ev_threshold_add is not None:
            ev_add["show"] = tuning.show_ev_threshold_add
        if tuning.wide_ev_threshold_add is not None:
            ev_add["wide"] = tuning.wide_ev_threshold_add
        if tuning.frame_quinella_ev_threshold_add is not None:
            ev_add["frame_quinella"] = tuning.frame_quinella_ev_threshold_add

    ow = base.objective_weights
    if tuning.objective_ticket_count_weight is not None:
        ow = replace(ow, ticket_count_weight=tuning.objective_ticket_count_weight)
    if tuning.objective_profit_sum_weight is not None:
        ow = replace(ow, profit_sum_weight=tuning.objective_profit_sum_weight)
    if tuning.objective_concentration_penalty_weight is not None:
        ow = replace(ow, concentration_penalty_weight=tuning.objective_concentration_penalty_weight)

    weights = dict(base.bet_type_weights)
    if tuning.tactic == "aggressive":
        if tuning.show_bet_weight is not None:
            weights["show"] = tuning.show_bet_weight
        if tuning.wide_bet_weight is not None:
            weights["wide"] = tuning.wide_bet_weight

    return replace(
        base,
        min_eri_add=tuning.min_eri_add if tuning.min_eri_add is not None else base.min_eri_add,
        min_distinct_horses=(
            tuning.min_distinct_horses if tuning.min_distinct_horses is not None else base.min_distinct_horses
        ),
        min_tickets_gate=tuning.min_tickets_gate if tuning.min_tickets_gate is not None else base.min_tickets_gate,
        ticket_slot_jpy=tuning.ticket_slot_jpy if tuning.ticket_slot_jpy is not None else base.ticket_slot_jpy,
        max_tickets_ceiling=(
            tuning.max_tickets_ceiling if tuning.max_tickets_ceiling is not None else base.max_tickets_ceiling
        ),
        gate_max_concentration=(
            tuning.gate_max_concentration if tuning.gate_max_concentration is not None else base.gate_max_concentration
        ),
        min_total_expected_profit_jpy=(
            tuning.min_total_expected_profit_jpy
            if tuning.min_total_expected_profit_jpy is not None
            else base.min_total_expected_profit_jpy
        ),
        bet_type_weights=weights,
        ev_threshold_add=ev_add,
        objective_weights=ow,
    )


def portfolio_params_for_tactic_tuning(
    base: PortfolioParams,
    *,
    tactic: TacticTuneTarget,
    tuning: TacticTuningParams,
) -> PortfolioParams:
    """チューニング済み戦術を PortfolioParams に写す."""
    delta = get_tactic_delta(tactic)
    if delta is None:
        return base
    merged = merge_tactic_delta_with_tuning(delta, tuning)
    standard = extract_standard_surface(base)
    params = apply_tactic_delta(standard=standard, delta=merged)
    selector_mode: Literal["greedy", "milp"] = "greedy"
    if merged.selector_mode == "milp":
        selector_mode = "milp"
    return params.model_copy(update={"single_race_selector_mode": selector_mode})


def make_apply_tactic_tuning_resolver(
    tactic: TacticTuneTarget,
    tuning: TacticTuningParams,
) -> Callable[[PortfolioParams], PortfolioParams]:
    """preset_experiment_pipeline 用の resolve_params ファクトリ."""

    def _resolve(base: PortfolioParams) -> PortfolioParams:
        return portfolio_params_for_tactic_tuning(base, tactic=tactic, tuning=tuning)

    return _resolve


def tactic_tuning_from_dict(raw: dict[str, object]) -> TacticTuningParams:
    """artifact JSON の tuning 辞書を TacticTuningParams に復元する."""
    tactic_raw = raw.get("tactic", "aggressive")
    if tactic_raw == "conservative":
        base = TacticTuningParams.conservative_defaults()
    else:
        base = TacticTuningParams.aggressive_defaults()
    field_names = {f.name for f in fields(base)}
    kwargs = {k: v for k, v in raw.items() if k in field_names}
    return replace(base, **kwargs)


def pro_race_tactic_for_tune(tactic: TacticTuneTarget) -> ProRaceTactic:
    return tactic
