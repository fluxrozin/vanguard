"""PRO 戦術プリセット: StandardRuntimeProfile + TacticDelta 正本.

v2: ``TacticProfile`` 絶対定数 + 写像 (design v2 §3).
v3 O1-a: 標準正本 + ``TacticDelta`` 解決 (design v3 §5).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, TypedDict

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.models.prediction import BetType, ProRaceTactic

_BET_UNIT_JPY = 100
_EXCLUDED_EV_THRESHOLD_ADD = 5.0
_AUXILIARY_EV_THRESHOLD_ADD = 0.05
# 保守: 複勝・ワイドは母数が多く EV 閾値 0 だと参戦過多になるため、券種別に厳格化する
_CONSERVATIVE_SHOW_EV_THRESHOLD_ADD = 0.04
_CONSERVATIVE_WIDE_EV_THRESHOLD_ADD = 0.06
_CONSERVATIVE_FRAME_QUINELLA_EV_THRESHOLD_ADD = 0.14
_CONSERVATIVE_MIN_ERI_ADD = 0.15
_CONSERVATIVE_MIN_TOTAL_EXPECTED_PROFIT_JPY = 45
# Phase T U1 保守 v1: 低オッズワイド除外 (adopt_with_warning · 2026-06-10)
_CONSERVATIVE_MIN_ODDS_WIDE_V1 = 3.0
# Phase T U2 分散 v1: compound min_odds_wide=2.5 + wide_ev_add=+0.10 (unseal_with_monitoring · 2026-06-10)
_DIVERSIFY_MIN_ODDS_WIDE_V1 = 2.5
_DIVERSIFY_WIDE_EV_THRESHOLD_ADD_V1 = 0.10
# Phase T U4 標準: ワイド券種を MILP から除外 (adopted · 2026-06-11)
_U4_STANDARD_WIDE_WEIGHT = 0.0
# Phase T U4 守備 def_s2_wide_exclude (adopted · 2026-06-11)
_DEFENSIVE_MIN_ODDS_WIDE_V1 = 4.0
_DEFENSIVE_MIN_ERI_V1 = 1.06

TacticObjectiveMode = Literal["min_drawdown", "max_hit_frequency", "max_expected_profit", "max_participation"]
TacticSelectorMode = Literal["greedy_marginal", "milp"]
TacticStakeScalingMode = Literal["none", "moderate"]
TacticProfileVersion = Literal["v2", "v3"]

ProTacticKey = Literal["conservative", "diversify", "aggressive", "gamble"]

PRO_TACTIC_KEYS: tuple[ProTacticKey, ...] = ("conservative", "diversify", "aggressive", "gamble")

# Phase T U4: UI/API 正本キー focus は実行時 gamble_v1 へ解決する (legacy: gamble)
PRO_RACE_TACTIC_LEGACY_ALIASES: frozenset[str] = frozenset({"gamble"})

# Phase Q4: 見送り逆転等の理由で本番参戦を停止していた戦術 (BT 参照用プロファイルは維持)
# Phase T U2 (2026-06-10): diversify は compound v1 採用・監視付き封印解除済み
Q4_SEALED_TACTICS: frozenset[ProTacticKey] = frozenset()

# Phase T U4 (2026-06-11): 本線外。BT 参照用プロファイルは維持し UI/API 選択のみ拒否
U4_OFFLINE_PRO_TACTICS: frozenset[ProTacticKey] = frozenset({"conservative", "diversify", "aggressive"})


def is_tactic_sealed_for_q4(tactic: ProTacticKey) -> bool:
    """Phase Q4 で封印・再設計待ちと判定した戦術か."""
    return tactic in Q4_SEALED_TACTICS


def is_tactic_offline_for_u4(tactic: ProTacticKey) -> bool:
    """Phase T U4 本線外 (UI/API 選択不可) の戦術か."""
    return tactic in U4_OFFLINE_PRO_TACTICS


class SealedProRaceTacticError(ValueError):
    """Q4 封印戦術が指定された."""


def get_q4_sealed_pro_race_tactics_for_ui() -> tuple[str, ...]:
    """UI 選択キーとして封印中の PRO 戦術を返す (focus は gamble 封印の表示正本)."""
    ui_keys: list[str] = []
    for tactic in sorted(Q4_SEALED_TACTICS):
        if tactic == "gamble":
            ui_keys.append("focus")
        else:
            ui_keys.append(tactic)
    return tuple(ui_keys)


def assert_pro_race_tactic_not_sealed(pro_race_tactic: ProRaceTactic | None) -> None:
    """封印戦術・U4 本線外戦術の選択を拒否する (live / dry-run 共通)."""
    if pro_race_tactic is None or pro_race_tactic == "standard":
        return
    canonical = resolve_pro_race_tactic_canonical(pro_race_tactic)
    if canonical is not None and canonical in PRO_TACTIC_KEYS:
        if is_tactic_sealed_for_q4(canonical):
            msg = f"戦術 {pro_race_tactic} は Q4 封印のため選択不可"
            raise SealedProRaceTacticError(msg)
        if is_tactic_offline_for_u4(canonical):
            msg = f"戦術 {pro_race_tactic} は U4 本線外のため選択不可"
            raise SealedProRaceTacticError(msg)


# Delta が触ってはならない PortfolioParams フィールド (design §5.2 · 不変 4 要素根幹)
_FORBIDDEN_DELTA_PORTFOLIO_FIELDS: frozenset[str] = frozenset(
    {
        "kelly_fraction",
        "kelly_bankroll",
        "kelly_max_bet_per_ticket",
        "staking_mode",
        "decision_score_threshold",
        "decision_model_path",
        "no_bet",
        "grade_special",
    }
)

StandardRuntimeProfile = PortfolioParams


@dataclass(frozen=True)
class ObjectiveWeights:
    """単レース複合目的の重み (design §3.4)."""

    profit_sum_weight: float
    or_hit_weight: float
    ticket_count_weight: float
    concentration_penalty_weight: float
    profit_p10_weight: float


@dataclass(frozen=True)
class TacticDelta:
    """戦術 1 件分の差分束 (design v3 §5.2). O1-a では v2 プロファイルと同型."""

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


@dataclass(frozen=True)
class TacticProfile:
    """PRO 戦術 1 件分の正本束 (design §5.2 · v2 互換)."""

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
    return resolve_max_tickets_from_delta(
        delta=_tactic_delta_from_profile(profile),
        b_disp=b_disp,
    )


def resolve_max_tickets_from_delta(*, delta: TacticDelta, b_disp: int) -> int:
    """design §3.6 (Delta 版)."""
    if b_disp <= 0 or delta.ticket_slot_jpy <= 0:
        return max(delta.min_tickets_gate, 1)
    derived = b_disp // delta.ticket_slot_jpy
    return max(delta.min_tickets_gate, min(derived, delta.max_tickets_ceiling))


def resolve_per_ticket_cap_jpy(*, profile: TacticProfile, b_disp: int) -> int:
    """1 点 cap = floor(B_disp * max_single_ticket_ratio)。"""
    return resolve_per_ticket_cap_jpy_from_delta(
        delta=_tactic_delta_from_profile(profile),
        b_disp=b_disp,
    )


def resolve_per_ticket_cap_jpy_from_delta(*, delta: TacticDelta, b_disp: int) -> int:
    """1 点 cap (Delta 版)."""
    if b_disp <= 0:
        return 0
    return max(0, int(b_disp * delta.max_single_ticket_ratio))


def extract_standard_surface(base: PortfolioParams) -> StandardRuntimeProfile:
    """user ``B_0`` overlay 後の標準 single_race 正本 (design v3 §5.1)."""
    b_0 = max(base.max_bet_per_race, 0)
    if b_0 <= 0:
        return base
    return base.model_copy(update={"single_race_max_bet_per_race": b_0})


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


def conservative_wide_odds_v1_overrides() -> dict[str, float | bool]:
    """保守プリセット v1: 3.0倍未満ワイドを候補から除外する."""
    return {
        "min_odds_wide": _CONSERVATIVE_MIN_ODDS_WIDE_V1,
        "wide_min_odds_exclude_enabled": True,
    }


def apply_conservative_wide_odds_v1(params: PortfolioParams) -> PortfolioParams:
    """保守戦術に Phase T U1 採用のワイド最低オッズ除外を適用する."""
    return params.model_copy(update=conservative_wide_odds_v1_overrides())


def diversified_compound_v1_overrides() -> dict[str, float | bool]:
    """分散プリセット v1: 2.5倍未満ワイド除外."""
    return {
        "min_odds_wide": _DIVERSIFY_MIN_ODDS_WIDE_V1,
        "wide_min_odds_exclude_enabled": True,
    }


def apply_diversified_compound_v1(params: PortfolioParams) -> PortfolioParams:
    """分散戦術に Phase T U2 採用の compound (min_odds_wide + wide EV 厳格化) を適用する."""
    updated = params.model_copy(update=diversified_compound_v1_overrides())
    return updated.model_copy(
        update={"ev_threshold_wide": updated.ev_threshold_wide + _DIVERSIFY_WIDE_EV_THRESHOLD_ADD_V1},
    )


def standard_wide_exclude_u4_overrides() -> dict[str, float]:
    """標準プリセット U4: ワイド券種を MILP 配分から除外する."""
    return {"w_wide": _U4_STANDARD_WIDE_WEIGHT}


def apply_standard_wide_exclude_u4(params: PortfolioParams) -> PortfolioParams:
    """標準戦術に Phase T U4 採用のワイド除外を適用する."""
    return params.model_copy(update=standard_wide_exclude_u4_overrides())


# 標準: 的中体験と EV のバランス (保守 or_hit 0.15 / 分散 0.56 の中間帯)
_STANDARD_PSYCH_V1_OR_HIT_WEIGHT = 0.20
_STANDARD_PSYCH_V1_TICKET_COUNT_WEIGHT = 0.12
_STANDARD_PSYCH_V1_MIN_DISTINCT_HORSES = 2
_STANDARD_PSYCH_V1_MAX_TICKETS_FLOOR = 8
_STANDARD_PSYCH_V1_GATE_MIN_TICKETS = 2

# PSY-V1 参戦重視案: 購入率 10% 超 · ROI ~150% を目標に緩和 (本番未適用 · shadow BT のみ)
_STANDARD_PSYCH_V2_OR_HIT_WEIGHT = 0.10
_STANDARD_PSYCH_V2_TICKET_COUNT_WEIGHT = 0.22
_STANDARD_PSYCH_V2_MIN_DISTINCT_HORSES = 2
_STANDARD_PSYCH_V2_MAX_TICKETS_FLOOR = 10
_STANDARD_PSYCH_V2_GATE_MIN_TICKETS = 1

StandardPsychProfile = Literal["off", "v1", "v2"]


def standard_psych_v1_overrides(*, params: PortfolioParams) -> dict[str, float | int | str]:
    """標準 psych v1: OR 的中限界 · 多点化 · 馬分散 (greedy 専用)."""
    return {
        "single_race_objective_or_hit_weight": _STANDARD_PSYCH_V1_OR_HIT_WEIGHT,
        "single_race_objective_ticket_count_weight": _STANDARD_PSYCH_V1_TICKET_COUNT_WEIGHT,
        "single_race_min_distinct_horses": max(
            int(params.single_race_min_distinct_horses),
            _STANDARD_PSYCH_V1_MIN_DISTINCT_HORSES,
        ),
        "single_race_max_tickets_total": max(
            int(params.single_race_max_tickets_total),
            _STANDARD_PSYCH_V1_MAX_TICKETS_FLOOR,
        ),
        "single_race_gate_min_ticket_count": max(
            int(params.single_race_gate_min_ticket_count),
            _STANDARD_PSYCH_V1_GATE_MIN_TICKETS,
        ),
        "single_race_selector_mode": "greedy",
    }


def standard_psych_v2_participation_overrides(*, params: PortfolioParams) -> dict[str, float | int | str]:
    """標準 psych v2: 参戦率優先 · ROI 150% 前後許容 (PSY-V1 レーン shadow のみ)."""
    return {
        "single_race_objective_or_hit_weight": _STANDARD_PSYCH_V2_OR_HIT_WEIGHT,
        "single_race_objective_ticket_count_weight": _STANDARD_PSYCH_V2_TICKET_COUNT_WEIGHT,
        "single_race_min_distinct_horses": max(
            int(params.single_race_min_distinct_horses),
            _STANDARD_PSYCH_V2_MIN_DISTINCT_HORSES,
        ),
        "single_race_max_tickets_total": max(
            int(params.single_race_max_tickets_total),
            _STANDARD_PSYCH_V2_MAX_TICKETS_FLOOR,
        ),
        "single_race_gate_min_ticket_count": _STANDARD_PSYCH_V2_GATE_MIN_TICKETS,
        "single_race_selector_mode": "greedy",
    }


def apply_standard_psych_v1(params: PortfolioParams) -> PortfolioParams:
    """標準に psych v1 オーバーレイを適用する."""
    return params.model_copy(update=standard_psych_v1_overrides(params=params))


def apply_standard_psych_v2_participation(params: PortfolioParams) -> PortfolioParams:
    """標準に psych v2 (参戦重視) オーバーレイを適用する."""
    return params.model_copy(update=standard_psych_v2_participation_overrides(params=params))


def apply_standard_psych_profile(params: PortfolioParams, profile: StandardPsychProfile) -> PortfolioParams:
    """標準 psych プロファイルを適用する (off は無変更)."""
    if profile == "off":
        return params
    if profile == "v1":
        return apply_standard_psych_v1(params)
    return apply_standard_psych_v2_participation(params)


STANDARD_PRODUCTION_PRESET_VERSION = "steady_trial_v1"
LEGACY_STANDARD_AGGRESSIVE_U0_PRESET_VERSION = "standard_aggressive_u0_v1"


def apply_standard_production_preset(params: PortfolioParams) -> PortfolioParams:
    """旧標準 PRO 正本: Phase T U0 積極プロファイル (COMP-P2 固定 baseline · 本番未使用)."""
    return apply_tactic_delta(
        standard=extract_standard_surface(params),
        delta=TACTIC_DELTAS["aggressive"],
    )


def resolve_standard_pro_race_params(base: PortfolioParams) -> PortfolioParams:
    """標準: 堅実正本 (PG-8 参戦 + psych v1) · B_0 を single_race 上限へ."""
    from vanguard.services.standard_preset_runtime import resolve_steady_style_standard_params

    return resolve_steady_style_standard_params(base, standard_psych_profile="v1", force_milp=False)


def defensive_s2_wide_exclude_overrides(*, base_eri: float) -> dict[str, float | bool]:
    """守備 def_s2_wide_exclude: 4.0倍未満ワイド除外 + ERI 厳格化."""
    return {
        "min_odds_wide": _DEFENSIVE_MIN_ODDS_WIDE_V1,
        "wide_min_odds_exclude_enabled": True,
        "single_race_min_expected_return_index": max(base_eri, _DEFENSIVE_MIN_ERI_V1),
    }


def apply_defensive_s2_u4(params: PortfolioParams) -> PortfolioParams:
    """守備戦術に Phase T U4 採用の def_s2_wide_exclude を適用する."""
    base_eri = float(params.single_race_min_expected_return_index)
    return params.model_copy(update=defensive_s2_wide_exclude_overrides(base_eri=base_eri))


def resolve_defensive_base_params(base: PortfolioParams) -> PortfolioParams:
    """守備 BT 正本: 標準 doctrine 面. U4 ワイド全除外は含めない."""
    from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

    standard = extract_standard_surface(base)
    pro_cap = max(base.max_bet_per_race, 0)
    if pro_cap > 0:
        standard = standard.model_copy(update={"single_race_max_bet_per_race": pro_cap})
    return apply_standard_bt_doctrine_policy(params=standard)


def _conservative_ev_threshold_add() -> dict[BetType, float]:
    """保守専用: 複勝・ワイドの参戦しきい値を標準より厳しくする."""
    return {
        "win": _EXCLUDED_EV_THRESHOLD_ADD,
        "show": _CONSERVATIVE_SHOW_EV_THRESHOLD_ADD,
        "wide": _CONSERVATIVE_WIDE_EV_THRESHOLD_ADD,
        "frame_quinella": _CONSERVATIVE_FRAME_QUINELLA_EV_THRESHOLD_ADD,
        "quinella": _EXCLUDED_EV_THRESHOLD_ADD,
        "exacta": _EXCLUDED_EV_THRESHOLD_ADD,
        "trio": _EXCLUDED_EV_THRESHOLD_ADD,
        "trifecta": _EXCLUDED_EV_THRESHOLD_ADD,
    }


def _tactic_delta_from_profile(profile: TacticProfile) -> TacticDelta:
    return TacticDelta(
        tactic=profile.tactic,
        objective_mode=profile.objective_mode,
        budget_ratio=profile.budget_ratio,
        ticket_slot_jpy=profile.ticket_slot_jpy,
        max_tickets_ceiling=profile.max_tickets_ceiling,
        max_tickets_per_bet_type_ceiling=profile.max_tickets_per_bet_type_ceiling,
        min_tickets_gate=profile.min_tickets_gate,
        min_distinct_horses=profile.min_distinct_horses,
        max_distinct_horses=profile.max_distinct_horses,
        max_share_per_bet_type=profile.max_share_per_bet_type,
        max_share_per_horse=profile.max_share_per_horse,
        max_single_ticket_ratio=profile.max_single_ticket_ratio,
        min_eri_add=profile.min_eri_add,
        gate_max_concentration=profile.gate_max_concentration,
        stake_scaling_mode=profile.stake_scaling_mode,
        cover_pass_enabled=profile.cover_pass_enabled,
        selector_mode=profile.selector_mode,
        bet_type_weights=dict(profile.bet_type_weights),
        ev_threshold_add=dict(profile.ev_threshold_add),
        objective_weights=profile.objective_weights,
        min_total_expected_profit_jpy=profile.min_total_expected_profit_jpy,
    )


_CONSERVATIVE = TacticProfile(
    tactic="conservative",
    objective_mode="min_drawdown",
    budget_ratio=0.38,
    ticket_slot_jpy=570,
    max_tickets_ceiling=5,
    max_tickets_per_bet_type_ceiling=2,
    min_tickets_gate=1,
    min_distinct_horses=1,
    max_distinct_horses=2,
    max_share_per_bet_type=0.35,
    max_share_per_horse=0.42,
    max_single_ticket_ratio=0.32,
    min_eri_add=_CONSERVATIVE_MIN_ERI_ADD,
    gate_max_concentration=0.70,
    stake_scaling_mode="moderate",
    cover_pass_enabled=False,
    selector_mode="greedy_marginal",
    bet_type_weights={
        "win": 0.00,
        "show": 0.72,
        "wide": 0.18,
        "frame_quinella": 0.05,
        "quinella": 0.05,
        "exacta": 0.00,
        "trio": 0.00,
        "trifecta": 0.00,
    },
    ev_threshold_add=_conservative_ev_threshold_add(),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=0.95,
        or_hit_weight=0.15,
        ticket_count_weight=0.00,
        concentration_penalty_weight=0.70,
        profit_p10_weight=0.35,
    ),
    min_total_expected_profit_jpy=_CONSERVATIVE_MIN_TOTAL_EXPECTED_PROFIT_JPY,
)

_DIVERSIFY = TacticProfile(
    tactic="diversify",
    objective_mode="max_hit_frequency",
    budget_ratio=1.00,
    ticket_slot_jpy=100,
    max_tickets_ceiling=38,
    max_tickets_per_bet_type_ceiling=12,
    min_tickets_gate=2,
    min_distinct_horses=3,
    max_distinct_horses=7,
    max_share_per_bet_type=0.35,
    max_share_per_horse=0.25,
    max_single_ticket_ratio=0.10,
    min_eri_add=0.01,
    gate_max_concentration=0.52,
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
        profit_sum_weight=0.48,
        or_hit_weight=0.56,
        ticket_count_weight=0.46,
        concentration_penalty_weight=0.52,
        profit_p10_weight=0.00,
    ),
)

_AGGRESSIVE_V2_GAMBLE = TacticProfile(
    tactic="gamble",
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
        "trifecta": 0.00,
    },
    ev_threshold_add=_ev_add_from_levels(
        primary=frozenset({"win"}),
        adopt=frozenset({"exacta"}),
        auxiliary=frozenset({"quinella", "trio"}),
    ),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=1.00,
        or_hit_weight=0.00,
        ticket_count_weight=0.00,
        concentration_penalty_weight=0.08,
        profit_p10_weight=0.10,
    ),
)

_GAMBLE = _AGGRESSIVE_V2_GAMBLE

_AGGRESSIVE = TacticProfile(
    tactic="aggressive",
    objective_mode="max_participation",
    budget_ratio=1.00,
    ticket_slot_jpy=260,
    max_tickets_ceiling=24,
    max_tickets_per_bet_type_ceiling=8,
    min_tickets_gate=1,
    min_distinct_horses=1,
    max_distinct_horses=6,
    max_share_per_bet_type=0.50,
    max_share_per_horse=0.55,
    max_single_ticket_ratio=0.32,
    min_eri_add=-0.06,
    gate_max_concentration=0.82,
    stake_scaling_mode="none",
    cover_pass_enabled=False,
    selector_mode="greedy_marginal",
    bet_type_weights={
        "win": 0.28,
        "show": 0.22,
        "wide": 0.18,
        "frame_quinella": 0.00,
        "quinella": 0.18,
        "exacta": 0.08,
        "trio": 0.06,
        "trifecta": 0.00,
    },
    ev_threshold_add=_ev_add_from_levels(
        primary=frozenset({"win", "show", "wide"}),
        adopt=frozenset({"quinella", "exacta"}),
        auxiliary=frozenset({"trio"}),
    ),
    objective_weights=ObjectiveWeights(
        profit_sum_weight=0.35,
        or_hit_weight=0.15,
        ticket_count_weight=0.48,
        concentration_penalty_weight=0.12,
        profit_p10_weight=0.05,
    ),
    min_total_expected_profit_jpy=0,
)

TACTIC_PROFILES: dict[ProTacticKey, TacticProfile] = {
    "conservative": _CONSERVATIVE,
    "diversify": _DIVERSIFY,
    "aggressive": _AGGRESSIVE,
    "gamble": _GAMBLE,
}

TACTIC_DELTAS: dict[ProTacticKey, TacticDelta] = {
    key: _tactic_delta_from_profile(profile) for key, profile in TACTIC_PROFILES.items()
}


def resolve_pro_race_tactic_canonical(pro_race_tactic: ProRaceTactic | None) -> ProRaceTactic | None:
    """API/UI 正本キー (focus) を実行キーへ解決する。gamble は legacy alias として gamble へ。"""
    if pro_race_tactic is None:
        return None
    if pro_race_tactic == "focus":
        return "gamble"
    return pro_race_tactic


def get_tactic_delta(pro_race_tactic: ProRaceTactic) -> TacticDelta | None:
    """PRO 四戦術の TacticDelta を返す。standard は None."""
    execution_tactic = resolve_pro_race_tactic_canonical(pro_race_tactic)
    if execution_tactic is not None and execution_tactic in PRO_TACTIC_KEYS:
        return TACTIC_DELTAS[execution_tactic]
    return None


def get_tactic_profile(pro_race_tactic: ProRaceTactic) -> TacticProfile | None:
    """PRO 四戦術の TacticProfile を返す。standard は None."""
    execution_tactic = resolve_pro_race_tactic_canonical(pro_race_tactic)
    if execution_tactic is not None and execution_tactic in PRO_TACTIC_KEYS:
        return TACTIC_PROFILES[execution_tactic]
    return None


def is_pro_tactic_profile_key(pro_race_tactic: ProRaceTactic | None) -> bool:
    """v3 Delta 正本の PRO 四戦術かどうか (standard / legacy preset 以外)."""
    execution_tactic = resolve_pro_race_tactic_canonical(pro_race_tactic)
    return execution_tactic is not None and execution_tactic in PRO_TACTIC_KEYS


def resolve_legacy_pro_race_tactic(
    pro_race_tactic: ProRaceTactic | None,
    *,
    legacy_v2_aggressive_snapshot: bool,
) -> ProRaceTactic | None:
    """v2 保存 snapshot の ``aggressive`` を ``gamble`` (勝負) へ解決する (design §3.3)."""
    if legacy_v2_aggressive_snapshot and pro_race_tactic == "aggressive":
        return "gamble"
    return pro_race_tactic


def resolve_pro_race_tactic_for_execution(
    pro_race_tactic: ProRaceTactic | None,
    *,
    tactic_profile_version: TacticProfileVersion | None = None,
) -> ProRaceTactic | None:
    """実行解決: focus→gamble · v2 snapshot の aggressive は gamble、v3 API の aggressive は新積極."""
    canonical = resolve_pro_race_tactic_canonical(pro_race_tactic)
    if canonical != pro_race_tactic:
        return canonical
    if pro_race_tactic != "aggressive":
        return pro_race_tactic
    if tactic_profile_version == "v2":
        return "gamble"
    return "aggressive"


def build_tactic_profile_snapshot(*, profile: TacticProfile, b_0: int) -> TacticProfileSnapshot:
    """監査用スナップショットを組み立てる."""
    b_disp = resolve_budget(b_0=b_0, budget_ratio=profile.budget_ratio)
    return TacticProfileSnapshot(
        tactic_profile_version="v3",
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


def _portfolio_ev_threshold_fields(standard: PortfolioParams, adds: dict[BetType, float]) -> dict[str, float]:
    return {
        "ev_threshold_win": standard.ev_threshold_win + adds["win"],
        "ev_threshold_show": standard.ev_threshold_show + adds["show"],
        "ev_threshold_wide": standard.ev_threshold_wide + adds["wide"],
        "ev_threshold_frame_quinella": standard.ev_threshold_frame_quinella + adds["frame_quinella"],
        "ev_threshold_quinella": standard.ev_threshold_quinella + adds["quinella"],
        "ev_threshold_exacta": standard.ev_threshold_exacta + adds["exacta"],
        "ev_threshold_trio": standard.ev_threshold_trio + adds["trio"],
        "ev_threshold_trifecta": standard.ev_threshold_trifecta + adds["trifecta"],
    }


def apply_tactic_delta(*, standard: StandardRuntimeProfile, delta: TacticDelta) -> PortfolioParams:
    """Standard + Delta を PortfolioParams に materialize する (design v3 §5.1)."""
    b_0 = max(standard.max_bet_per_race, 0)
    b_disp = resolve_budget(b_0=b_0, budget_ratio=delta.budget_ratio)
    max_tickets = resolve_max_tickets_from_delta(delta=delta, b_disp=b_disp)
    weights = delta.bet_type_weights
    ow = delta.objective_weights
    base_eri = max(0.0, float(standard.single_race_min_expected_return_index))

    min_profit = delta.min_total_expected_profit_jpy
    if min_profit > 0:
        min_profit = max(min_profit, int(standard.single_race_min_total_expected_profit_jpy))

    update: dict[str, float | int | bool | str] = {
        "single_race_max_bet_per_race": b_disp if b_disp > 0 else _BET_UNIT_JPY,
        "single_race_max_tickets_total": max_tickets,
        "single_race_max_tickets_per_bet_type": min(
            delta.max_tickets_per_bet_type_ceiling,
            max_tickets,
        ),
        "single_race_min_expected_return_index": round(base_eri + delta.min_eri_add, 3),
        "single_race_max_share_per_bet_type": delta.max_share_per_bet_type,
        "single_race_max_share_per_horse": delta.max_share_per_horse,
        "single_race_min_total_expected_profit_jpy": min_profit,
        "single_race_gate_min_ticket_count": delta.min_tickets_gate,
        "single_race_gate_max_concentration_share": delta.gate_max_concentration,
        "single_race_min_distinct_horses": delta.min_distinct_horses,
        "single_race_max_distinct_horses": delta.max_distinct_horses,
        "single_race_stake_scaling_mode": delta.stake_scaling_mode,
        "single_race_cover_pass_enabled": delta.cover_pass_enabled,
        "single_race_cover_pass_extra_budget_jpy": 0,
        "single_race_selector_mode": _selector_mode_to_portfolio(delta.selector_mode),
        "single_race_objective_profit_sum_weight": ow.profit_sum_weight,
        "single_race_objective_or_hit_weight": ow.or_hit_weight,
        "single_race_objective_ticket_count_weight": ow.ticket_count_weight,
        "single_race_objective_concentration_penalty_weight": ow.concentration_penalty_weight,
        "single_race_objective_profit_p10_weight": ow.profit_p10_weight,
        **_portfolio_weight_fields(weights),
        **_portfolio_ev_threshold_fields(standard, delta.ev_threshold_add),
    }
    return standard.model_copy(update=update)


def resolve_tactic_portfolio_params(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic | None,
) -> PortfolioParams:
    """標準 / 戦術 Delta 解決の統一入口 (design v3 §5.1)."""
    if pro_race_tactic is None:
        return params
    delta = get_tactic_delta(pro_race_tactic)
    if delta is None:
        return params
    standard = extract_standard_surface(params)
    resolved = apply_tactic_delta(standard=standard, delta=delta)
    if pro_race_tactic == "conservative":
        resolved = apply_conservative_wide_odds_v1(resolved)
    elif pro_race_tactic == "diversify":
        resolved = apply_diversified_compound_v1(resolved)
    return resolved


def resolve_tactic_portfolio_params_for_snapshot(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic | None,
    tactic_profile_version: TacticProfileVersion | None,
) -> PortfolioParams:
    """保存 snapshot 再生時の Delta 解決 (v2 aggressive → gamble)."""
    execution_tactic = resolve_pro_race_tactic_for_execution(
        pro_race_tactic,
        tactic_profile_version=tactic_profile_version,
    )
    return resolve_tactic_portfolio_params(params=params, pro_race_tactic=execution_tactic)


def apply_tactic_profile_to_portfolio_params(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> PortfolioParams:
    """TacticProfile / TacticDelta を PortfolioParams に写す (design §2.4 · v3 §5)."""
    return resolve_tactic_portfolio_params(params=params, pro_race_tactic=pro_race_tactic)


def tactic_delta_forbidden_portfolio_fields_unchanged(
    *,
    standard: PortfolioParams,
    resolved: PortfolioParams,
) -> bool:
    """Delta 適用後も禁止フィールドが standard と同一であることを検証する."""
    return all(getattr(standard, field) == getattr(resolved, field) for field in _FORBIDDEN_DELTA_PORTFOLIO_FIELDS)
