"""PRO 戦術プリセット v2: TacticProfile 正本と PortfolioParams 写像.

design v2 §3 / §2.4 に従い、保守・分散・積極 3 戦術の数値・券種・目的を 1 箇所に集約する。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Literal, TypedDict

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.models.prediction import BetType, ProRaceTactic

_BET_UNIT_JPY = 100
_EXCLUDED_EV_THRESHOLD_ADD = 5.0
_AUXILIARY_EV_THRESHOLD_ADD = 0.05

TacticObjectiveMode = Literal["min_drawdown", "max_hit_frequency", "max_expected_profit"]
TacticSelectorMode = Literal["greedy_marginal", "milp"]
TacticStakeScalingMode = Literal["none", "moderate"]
TacticProfileVersion = Literal["v2"]

ProTacticKey = Literal["conservative", "diversify", "aggressive"]


def is_tactic_profile_v2_enabled() -> bool:
    """``VANGUARD_TACTIC_PROFILE_V2=1`` のとき v2 写像を有効化する."""
    raw = os.getenv("VANGUARD_TACTIC_PROFILE_V2")
    if raw is not None and raw.strip() != "":
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    from vanguard.config import settings_api

    return settings_api.tactic_profile_v2


@dataclass(frozen=True)
class ObjectiveWeights:
    """単レース複合目的の重み (design §3.4)."""

    profit_sum_weight: float
    or_hit_weight: float
    ticket_count_weight: float
    concentration_penalty_weight: float
    profit_p10_weight: float


@dataclass(frozen=True)
class TacticProfile:
    """PRO 戦術 1 件分の正本束 (design §5.2)."""

    tactic: ProTacticKey
    objective_mode: TacticObjectiveMode
    budget_ratio: float
    ticket_slot_jpy: int
    max_tickets_ceiling: int
    max_tickets_per_bet_type_ceiling: int
    min_tickets_gate: int
    min_distinct_horses: int
    max_distinct_horses: int
    max_share_per_bet_type: float
    max_share_per_horse: float
    max_single_ticket_ratio: float
    min_eri_add: float
    gate_max_concentration: float
    stake_scaling_mode: TacticStakeScalingMode
    cover_pass_enabled: bool
    selector_mode: TacticSelectorMode
    bet_type_weights: dict[BetType, float]
    ev_threshold_add: dict[BetType, float]
    objective_weights: ObjectiveWeights
    min_total_expected_profit_jpy: int = 0


class TacticProfileSnapshot(TypedDict):
    """監査ログ用の平坦化ビュー (design §5.5)."""

    tactic_profile_version: TacticProfileVersion
    tactic: ProTacticKey
    objective_mode: TacticObjectiveMode
    budget_ratio: float
    b_0: int
    b_disp: int
    max_tickets: int
    max_single_ticket_ratio: float
    stake_scaling_mode: TacticStakeScalingMode
    selector_mode: TacticSelectorMode
    cover_pass_enabled: bool
    min_distinct_horses: int
    max_distinct_horses: int
    bet_type_weights: dict[str, float]


def resolve_budget(*, b_0: int, budget_ratio: float) -> int:
    """B_disp = floor(B_0 * budget_ratio)。"""
    return max(0, int(b_0 * budget_ratio))


def resolve_max_tickets(*, profile: TacticProfile, b_disp: int) -> int:
    """design §3.6: clamp(floor(B_disp / slot), min_tickets_gate, max_tickets_ceiling)."""
    if b_disp <= 0 or profile.ticket_slot_jpy <= 0:
        return max(profile.min_tickets_gate, 1)
    derived = b_disp // profile.ticket_slot_jpy
    return max(profile.min_tickets_gate, min(derived, profile.max_tickets_ceiling))


def resolve_per_ticket_cap_jpy(*, profile: TacticProfile, b_disp: int) -> int:
    """1 点 cap = floor(B_disp * max_single_ticket_ratio)。"""
    if b_disp <= 0:
        return 0
    return max(0, int(b_disp * profile.max_single_ticket_ratio))


def _selector_mode_to_portfolio(mode: TacticSelectorMode) -> Literal["greedy", "milp"]:
    if mode == "milp":
        return "milp"
    return "greedy"


def _ev_add_from_levels(
    *,
    primary: frozenset[BetType],
    adopt: frozenset[BetType],
    auxiliary: frozenset[BetType],
) -> dict[BetType, float]:
    out: dict[BetType, float] = {}
    for bt in ALL_BET_TYPES:
        if bt in primary or bt in adopt:
            out[bt] = 0.0
        elif bt in auxiliary:
            out[bt] = _AUXILIARY_EV_THRESHOLD_ADD
        else:
            out[bt] = _EXCLUDED_EV_THRESHOLD_ADD
    return out


_CONSERVATIVE = TacticProfile(
    tactic="conservative",
    objective_mode="min_drawdown",
    budget_ratio=0.60,
    ticket_slot_jpy=500,
    max_tickets_ceiling=10,
    max_tickets_per_bet_type_ceiling=5,
    min_tickets_gate=1,
    min_distinct_horses=1,
    max_distinct_horses=3,
    max_share_per_bet_type=0.45,
    max_share_per_horse=0.55,
    max_single_ticket_ratio=0.42,
    min_eri_add=0.05,
    gate_max_concentration=0.70,
    stake_scaling_mode="moderate",
    cover_pass_enabled=False,
    selector_mode="greedy_marginal",
    bet_type_weights={
        "win": 0.00,
        "show": 0.48,
        "wide": 0.26,
        "frame_quinella": 0.09,
        "quinella": 0.09,
        "exacta": 0.00,
        "trio": 0.00,
        "trifecta": 0.00,
    },
    ev_threshold_add=_ev_add_from_levels(
        primary=frozenset({"show"}),
        adopt=frozenset({"wide"}),
        auxiliary=frozenset({"frame_quinella", "quinella"}),
    ),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=0.85,
        or_hit_weight=0.25,
        ticket_count_weight=0.00,
        concentration_penalty_weight=0.50,
        profit_p10_weight=0.20,
    ),
    min_total_expected_profit_jpy=0,
)

_DIVERSIFY = TacticProfile(
    tactic="diversify",
    objective_mode="max_hit_frequency",
    budget_ratio=1.00,
    ticket_slot_jpy=200,
    max_tickets_ceiling=30,
    max_tickets_per_bet_type_ceiling=10,
    min_tickets_gate=2,
    min_distinct_horses=3,
    max_distinct_horses=6,
    max_share_per_bet_type=0.35,
    max_share_per_horse=0.40,
    max_single_ticket_ratio=0.25,
    min_eri_add=0.0,
    gate_max_concentration=0.50,
    stake_scaling_mode="none",
    cover_pass_enabled=False,
    selector_mode="greedy_marginal",
    bet_type_weights={
        "win": 0.00,
        "show": 0.09,
        "wide": 0.39,
        "frame_quinella": 0.09,
        "quinella": 0.22,
        "exacta": 0.00,
        "trio": 0.22,
        "trifecta": 0.00,
    },
    ev_threshold_add=_ev_add_from_levels(
        primary=frozenset({"wide"}),
        adopt=frozenset({"quinella", "trio", "show"}),
        auxiliary=frozenset({"frame_quinella"}),
    ),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=0.55,
        or_hit_weight=0.55,
        ticket_count_weight=0.35,
        concentration_penalty_weight=0.35,
        profit_p10_weight=0.00,
    ),
)

_AGGRESSIVE = TacticProfile(
    tactic="aggressive",
    objective_mode="max_expected_profit",
    budget_ratio=1.00,
    ticket_slot_jpy=333,
    max_tickets_ceiling=18,
    max_tickets_per_bet_type_ceiling=6,
    min_tickets_gate=1,
    min_distinct_horses=1,
    max_distinct_horses=4,
    max_share_per_bet_type=0.70,
    max_share_per_horse=0.75,
    max_single_ticket_ratio=0.50,
    min_eri_add=-0.02,
    gate_max_concentration=0.85,
    stake_scaling_mode="moderate",
    cover_pass_enabled=False,
    selector_mode="milp",
    bet_type_weights={
        "win": 0.45,
        "show": 0.00,
        "wide": 0.00,
        "frame_quinella": 0.00,
        "quinella": 0.09,
        "exacta": 0.32,
        "trio": 0.09,
        "trifecta": 0.05,
    },
    ev_threshold_add=_ev_add_from_levels(
        primary=frozenset({"win"}),
        adopt=frozenset({"exacta"}),
        auxiliary=frozenset({"quinella", "trio", "trifecta"}),
    ),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=1.00,
        or_hit_weight=0.00,
        ticket_count_weight=0.00,
        concentration_penalty_weight=0.08,
        profit_p10_weight=0.10,
    ),
)

TACTIC_PROFILES: dict[ProTacticKey, TacticProfile] = {
    "conservative": _CONSERVATIVE,
    "diversify": _DIVERSIFY,
    "aggressive": _AGGRESSIVE,
}


def get_tactic_profile(pro_race_tactic: ProRaceTactic) -> TacticProfile | None:
    """戦術 3 種のみ TacticProfile を返す。standard / gamble は None."""
    if pro_race_tactic == "conservative":
        return TACTIC_PROFILES["conservative"]
    if pro_race_tactic == "diversify":
        return TACTIC_PROFILES["diversify"]
    if pro_race_tactic == "aggressive":
        return TACTIC_PROFILES["aggressive"]
    return None


def build_tactic_profile_snapshot(*, profile: TacticProfile, b_0: int) -> TacticProfileSnapshot:
    """監査用スナップショットを組み立てる."""
    b_disp = resolve_budget(b_0=b_0, budget_ratio=profile.budget_ratio)
    return TacticProfileSnapshot(
        tactic_profile_version="v2",
        tactic=profile.tactic,
        objective_mode=profile.objective_mode,
        budget_ratio=profile.budget_ratio,
        b_0=b_0,
        b_disp=b_disp,
        max_tickets=resolve_max_tickets(profile=profile, b_disp=b_disp),
        max_single_ticket_ratio=profile.max_single_ticket_ratio,
        stake_scaling_mode=profile.stake_scaling_mode,
        selector_mode=profile.selector_mode,
        cover_pass_enabled=profile.cover_pass_enabled,
        min_distinct_horses=profile.min_distinct_horses,
        max_distinct_horses=profile.max_distinct_horses,
        bet_type_weights={k: v for k, v in profile.bet_type_weights.items()},
    )


def _portfolio_weight_fields(weights: dict[BetType, float]) -> dict[str, float]:
    return {
        "w_win": weights["win"],
        "w_show": weights["show"],
        "w_wide": weights["wide"],
        "w_frame_quinella": weights["frame_quinella"],
        "w_quinella": weights["quinella"],
        "w_exacta": weights["exacta"],
        "w_trio": weights["trio"],
        "w_trifecta": weights["trifecta"],
    }


def _portfolio_ev_threshold_fields(base: PortfolioParams, adds: dict[BetType, float]) -> dict[str, float]:
    return {
        "ev_threshold_win": base.ev_threshold_win + adds["win"],
        "ev_threshold_show": base.ev_threshold_show + adds["show"],
        "ev_threshold_wide": base.ev_threshold_wide + adds["wide"],
        "ev_threshold_frame_quinella": base.ev_threshold_frame_quinella + adds["frame_quinella"],
        "ev_threshold_quinella": base.ev_threshold_quinella + adds["quinella"],
        "ev_threshold_exacta": base.ev_threshold_exacta + adds["exacta"],
        "ev_threshold_trio": base.ev_threshold_trio + adds["trio"],
        "ev_threshold_trifecta": base.ev_threshold_trifecta + adds["trifecta"],
    }


def apply_tactic_profile_to_portfolio_params(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> PortfolioParams:
    """TacticProfile を PortfolioParams に写す (design §2.4)."""
    profile = get_tactic_profile(pro_race_tactic)
    if profile is None:
        return params

    b_0 = max(params.max_bet_per_race, 0)
    b_disp = resolve_budget(b_0=b_0, budget_ratio=profile.budget_ratio)
    max_tickets = resolve_max_tickets(profile=profile, b_disp=b_disp)
    weights = profile.bet_type_weights
    ow = profile.objective_weights
    base_eri = max(0.0, float(params.single_race_min_expected_return_index))

    min_profit = profile.min_total_expected_profit_jpy
    if min_profit > 0:
        min_profit = max(min_profit, int(params.single_race_min_total_expected_profit_jpy))

    update: dict[str, float | int | bool | str] = {
        "single_race_max_bet_per_race": b_disp if b_disp > 0 else _BET_UNIT_JPY,
        "single_race_max_tickets_total": max_tickets,
        "single_race_max_tickets_per_bet_type": min(
            profile.max_tickets_per_bet_type_ceiling,
            max_tickets,
        ),
        "single_race_min_expected_return_index": round(base_eri + profile.min_eri_add, 3),
        "single_race_max_share_per_bet_type": profile.max_share_per_bet_type,
        "single_race_max_share_per_horse": profile.max_share_per_horse,
        "single_race_min_total_expected_profit_jpy": min_profit,
        "single_race_gate_min_ticket_count": profile.min_tickets_gate,
        "single_race_gate_max_concentration_share": profile.gate_max_concentration,
        "single_race_min_distinct_horses": profile.min_distinct_horses,
        "single_race_max_distinct_horses": profile.max_distinct_horses,
        "single_race_stake_scaling_mode": profile.stake_scaling_mode,
        "single_race_cover_pass_enabled": profile.cover_pass_enabled,
        "single_race_cover_pass_extra_budget_jpy": 0,
        "single_race_selector_mode": _selector_mode_to_portfolio(profile.selector_mode),
        "single_race_objective_profit_sum_weight": ow.profit_sum_weight,
        "single_race_objective_or_hit_weight": ow.or_hit_weight,
        "single_race_objective_ticket_count_weight": ow.ticket_count_weight,
        "single_race_objective_concentration_penalty_weight": ow.concentration_penalty_weight,
        "single_race_objective_profit_p10_weight": ow.profit_p10_weight,
        **_portfolio_weight_fields(weights),
        **_portfolio_ev_threshold_fields(params, profile.ev_threshold_add),
    }
    return params.model_copy(update=update)
