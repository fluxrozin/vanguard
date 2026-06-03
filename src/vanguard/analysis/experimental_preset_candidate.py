"""標準プリセット置換候補 (実験用).

本番採用前に ``preset_experiment_pipeline`` で 4 戦術と並べて OOF/BT 比較する。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Literal

from vanguard.analysis.portfolio_simulator import PortfolioParams

CandidatePresetKey = Literal["candidate_standard_v1", "candidate_standard_v2", "candidate_standard_v3"]

# 設計目標 (検証用): レース 3,000 円・6〜10 点・予算消化を意識
CANDIDATE_RACE_BUDGET_JPY = 3000
CANDIDATE_TARGET_TICKETS_MIN = 6
CANDIDATE_TARGET_TICKETS_MAX = 10
CANDIDATE_BUDGET_UTIL_TARGET = 0.85

# v2: 戦術 v2 と同型の B_disp // slot (design §3.6)
CANDIDATE_V2_SLOT_JPY = 400
CANDIDATE_V2_MAX_TICKETS_CEILING = 15
CANDIDATE_V2_MIN_TICKETS_GATE = 2
CANDIDATE_V2_PAIR_TOPK = 9

KellyMaxMode = Literal["slot", "budget_div_target", "fixed"]


@dataclass(frozen=True)
class CandidateTuningParams:
    """候補 v2/v3 の上書きパラメータ (Optuna / grid の正本)."""

    race_budget_jpy: int = CANDIDATE_RACE_BUDGET_JPY
    ticket_slot_jpy: int = CANDIDATE_V2_SLOT_JPY
    max_tickets_ceiling: int = CANDIDATE_V2_MAX_TICKETS_CEILING
    min_tickets_gate: int = CANDIDATE_V2_MIN_TICKETS_GATE
    max_tickets_per_bet_type_cap: int = 5
    max_share_per_bet_type: float = 0.38
    max_share_per_horse: float = 0.42
    min_distinct_horses: int = 3
    max_distinct_horses: int = 7
    gate_max_concentration_share: float = 0.55
    pair_topk: int = CANDIDATE_V2_PAIR_TOPK
    trifecta_topk: int = 7
    objective_profit_sum_weight: float = 0.40
    objective_or_hit_weight: float = 500.0
    objective_ticket_count_weight: float = 0.42
    objective_concentration_penalty_weight: float = 0.32
    objective_profit_p10_weight: float = 0.05
    kelly_max_mode: KellyMaxMode = "slot"
    kelly_max_bet_per_ticket: int | None = None
    kelly_fraction: float | None = None
    kelly_bankroll: int | None = None
    target_tickets_for_kelly: int = 8
    budget_util_target: float = 0.0
    scale_stakes_to_util_target: bool = False
    ev_threshold_shift: float = 0.0
    min_total_expected_profit_jpy: float = 0.0

    @staticmethod
    def v2_defaults() -> CandidateTuningParams:
        return CandidateTuningParams()

    @staticmethod
    def v3_defaults() -> CandidateTuningParams:
        """v3 初期値(仮): 3 トラック B — gate4 + 期待利益 800 + or_hit 480, util 0.82."""
        return CandidateTuningParams(
            ticket_slot_jpy=340,
            min_tickets_gate=4,
            max_share_per_bet_type=0.38,
            max_share_per_horse=0.42,
            min_total_expected_profit_jpy=800.0,
            objective_or_hit_weight=480.0,
            objective_ticket_count_weight=0.42,
            objective_concentration_penalty_weight=0.24,
            kelly_max_mode="budget_div_target",
            target_tickets_for_kelly=8,
            kelly_fraction=0.2,
            budget_util_target=0.82,
            scale_stakes_to_util_target=True,
        )

    @staticmethod
    def v3_or_hit_track_best() -> CandidateTuningParams:
        """3 トラック格子 or_hit 軸の最良 (ROI≥1): gate=5, or_hit=260, util=0.82."""
        return replace(
            CandidateTuningParams.v3_defaults(),
            min_tickets_gate=5,
            min_total_expected_profit_jpy=0.0,
            objective_or_hit_weight=260.0,
            budget_util_target=0.82,
        )

    @staticmethod
    def v3_gate4_strict_track_best() -> CandidateTuningParams:
        """3 トラック格子 gate4+利益フロアの購入最大化 (ROI≥1): v3_defaults と同一."""
        return CandidateTuningParams.v3_defaults()

    @staticmethod
    def v3_ev_offset_track_best() -> CandidateTuningParams:
        """3 トラック格子 EV 緩和: shift=-0.03, util=0.82 (gate5 比較用)."""
        return replace(
            CandidateTuningParams.v3_defaults(),
            min_tickets_gate=5,
            min_total_expected_profit_jpy=0.0,
            objective_or_hit_weight=320.0,
            ev_threshold_shift=-0.03,
            budget_util_target=0.82,
        )


CANDIDATE_V3_TUNING = CandidateTuningParams.v3_defaults()


@dataclass(frozen=True)
class ExperimentalPresetCandidate:
    """実験パイプライン用の候補プリセット定義."""

    key: CandidatePresetKey
    label: str
    race_budget_jpy: int
    target_tickets_min: int
    target_tickets_max: int
    budget_util_target: float
    ticket_slot_jpy: int | None = None
    tuning: CandidateTuningParams | None = None


CANDIDATE_STANDARD_V1 = ExperimentalPresetCandidate(
    key="candidate_standard_v1",
    label="候補標準 v1",
    race_budget_jpy=CANDIDATE_RACE_BUDGET_JPY,
    target_tickets_min=CANDIDATE_TARGET_TICKETS_MIN,
    target_tickets_max=CANDIDATE_TARGET_TICKETS_MAX,
    budget_util_target=CANDIDATE_BUDGET_UTIL_TARGET,
)

CANDIDATE_STANDARD_V2 = ExperimentalPresetCandidate(
    key="candidate_standard_v2",
    label="候補標準 v2",
    race_budget_jpy=CANDIDATE_RACE_BUDGET_JPY,
    target_tickets_min=CANDIDATE_TARGET_TICKETS_MIN,
    target_tickets_max=CANDIDATE_TARGET_TICKETS_MAX,
    budget_util_target=CANDIDATE_BUDGET_UTIL_TARGET,
    ticket_slot_jpy=CANDIDATE_V2_SLOT_JPY,
    tuning=CandidateTuningParams.v2_defaults(),
)

CANDIDATE_STANDARD_V3 = ExperimentalPresetCandidate(
    key="candidate_standard_v3",
    label="候補標準 v3",
    race_budget_jpy=CANDIDATE_RACE_BUDGET_JPY,
    target_tickets_min=CANDIDATE_TARGET_TICKETS_MIN,
    target_tickets_max=CANDIDATE_TARGET_TICKETS_MAX,
    budget_util_target=CANDIDATE_BUDGET_UTIL_TARGET,
    ticket_slot_jpy=CANDIDATE_V3_TUNING.ticket_slot_jpy,
    tuning=CANDIDATE_V3_TUNING,
)


def resolve_candidate_max_tickets(
    budget_jpy: int,
    *,
    tuning: CandidateTuningParams | None = None,
    slot_jpy: int | None = None,
    ceiling: int | None = None,
    min_gate: int | None = None,
) -> int:
    """予算から点数上限を導出する (``resolve_max_tickets`` と同型)."""
    t = tuning or CandidateTuningParams.v2_defaults()
    slot = int(slot_jpy if slot_jpy is not None else t.ticket_slot_jpy)
    ceil_val = int(ceiling if ceiling is not None else t.max_tickets_ceiling)
    gate = int(min_gate if min_gate is not None else t.min_tickets_gate)
    b_disp = max(0, int(budget_jpy))
    if b_disp <= 0 or slot <= 0:
        return max(gate, 1)
    derived = b_disp // slot
    return max(gate, min(derived, ceil_val))


def resolve_candidate_v2_max_tickets(
    budget_jpy: int,
    *,
    slot_jpy: int = CANDIDATE_V2_SLOT_JPY,
    ceiling: int = CANDIDATE_V2_MAX_TICKETS_CEILING,
    min_gate: int = CANDIDATE_V2_MIN_TICKETS_GATE,
) -> int:
    """後方互換: v2 既定 slot で上限を導出する."""
    return resolve_candidate_max_tickets(
        budget_jpy,
        tuning=CandidateTuningParams(
            ticket_slot_jpy=slot_jpy,
            max_tickets_ceiling=ceiling,
            min_tickets_gate=min_gate,
        ),
    )


def _resolve_kelly_max(*, budget_jpy: int, max_tickets: int, tuning: CandidateTuningParams) -> int:
    if tuning.kelly_max_bet_per_ticket is not None:
        return max(100, int(tuning.kelly_max_bet_per_ticket))
    if tuning.kelly_max_mode == "fixed":
        return max(100, int(tuning.ticket_slot_jpy))
    if tuning.kelly_max_mode == "budget_div_target":
        target = max(1, int(tuning.target_tickets_for_kelly))
        return max(100, int(budget_jpy) // target)
    return max(100, int(tuning.ticket_slot_jpy))


def _candidate_tuning_update(
    *,
    budget_jpy: int,
    max_tickets: int,
    tuning: CandidateTuningParams,
) -> dict[str, int | float | bool | str]:
    kelly_cap = _resolve_kelly_max(budget_jpy=budget_jpy, max_tickets=max_tickets, tuning=tuning)
    per_type = min(max(1, tuning.max_tickets_per_bet_type_cap), max_tickets)
    return {
        "max_bet_per_race": budget_jpy,
        "single_race_max_bet_per_race": budget_jpy,
        "single_race_max_tickets_total": max_tickets,
        "single_race_max_tickets_per_bet_type": per_type,
        "single_race_max_share_per_bet_type": tuning.max_share_per_bet_type,
        "single_race_max_share_per_horse": tuning.max_share_per_horse,
        "single_race_min_total_expected_profit_jpy": tuning.min_total_expected_profit_jpy,
        "single_race_gate_min_ticket_count": tuning.min_tickets_gate,
        "single_race_gate_max_concentration_share": tuning.gate_max_concentration_share,
        "single_race_min_distinct_horses": tuning.min_distinct_horses,
        "single_race_max_distinct_horses": tuning.max_distinct_horses,
        "single_race_cover_pass_enabled": False,
        "single_race_selector_mode": "greedy",
        "single_race_objective_profit_sum_weight": tuning.objective_profit_sum_weight,
        "single_race_objective_or_hit_weight": tuning.objective_or_hit_weight,
        "single_race_objective_ticket_count_weight": tuning.objective_ticket_count_weight,
        "single_race_objective_concentration_penalty_weight": tuning.objective_concentration_penalty_weight,
        "single_race_objective_profit_p10_weight": tuning.objective_profit_p10_weight,
        "kelly_max_bet_per_ticket": kelly_cap,
        "wide_pair_topk": tuning.pair_topk,
        "quinella_pair_topk": tuning.pair_topk,
        "frame_quinella_pair_topk": tuning.pair_topk,
        "trio_topk": tuning.pair_topk,
        "trifecta_topk": tuning.trifecta_topk,
    }


def apply_ev_threshold_shift(params: PortfolioParams, shift: float) -> PortfolioParams:
    """全券種の EV 閾値オフセットを一括加算する (負値で緩和)."""
    if abs(shift) < 1e-12:
        return params
    return params.model_copy(
        update={
            "ev_threshold_win": params.ev_threshold_win + shift,
            "ev_threshold_show": params.ev_threshold_show + shift,
            "ev_threshold_wide": params.ev_threshold_wide + shift,
            "ev_threshold_frame_quinella": params.ev_threshold_frame_quinella + shift,
            "ev_threshold_quinella": params.ev_threshold_quinella + shift,
            "ev_threshold_exacta": params.ev_threshold_exacta + shift,
            "ev_threshold_trio": params.ev_threshold_trio + shift,
            "ev_threshold_trifecta": params.ev_threshold_trifecta + shift,
        }
    )


def apply_candidate_tuning(
    params: PortfolioParams,
    tuning: CandidateTuningParams,
    *,
    default_budget_jpy: int | None = None,
    selector_mode: Literal["greedy", "milp"] | None = None,
) -> PortfolioParams:
    """チューニング正本を週次 TOML にマージする."""
    budget = max(100, int(default_budget_jpy if default_budget_jpy is not None else tuning.race_budget_jpy))
    max_tickets = resolve_candidate_max_tickets(budget, tuning=tuning)
    update = _candidate_tuning_update(budget_jpy=budget, max_tickets=max_tickets, tuning=tuning)
    if selector_mode is not None:
        update["single_race_selector_mode"] = selector_mode
    if tuning.kelly_fraction is not None:
        update["kelly_fraction"] = tuning.kelly_fraction
    if tuning.kelly_bankroll is not None:
        update["kelly_bankroll"] = tuning.kelly_bankroll
    merged = params.model_copy(update=update)
    return apply_ev_threshold_shift(merged, tuning.ev_threshold_shift)


def sync_candidate_from_budget(
    params: PortfolioParams,
    tuning: CandidateTuningParams,
) -> PortfolioParams:
    """表示予算変更後に slot 由来の上限・Kelly を再計算する."""
    budget = max(int(params.single_race_max_bet_per_race), 100)
    max_tickets = resolve_candidate_max_tickets(budget, tuning=tuning)
    kelly_cap = _resolve_kelly_max(budget_jpy=budget, max_tickets=max_tickets, tuning=tuning)
    per_type = min(max(1, tuning.max_tickets_per_bet_type_cap), max_tickets)
    return params.model_copy(
        update={
            "single_race_max_tickets_total": max_tickets,
            "single_race_max_tickets_per_bet_type": per_type,
            "kelly_max_bet_per_ticket": kelly_cap,
        }
    )


def sync_candidate_v2_from_budget(params: PortfolioParams) -> PortfolioParams:
    """後方互換: v2 既定チューニングで再計算する."""
    return sync_candidate_from_budget(params, CandidateTuningParams.v2_defaults())


def make_apply_candidate_resolver(
    tuning: CandidateTuningParams,
    *,
    selector_mode: Literal["greedy", "milp"] | None = None,
) -> Callable[[PortfolioParams], PortfolioParams]:
    """パイプライン用: 固定チューニングを閉じ込めた resolver."""

    def _resolve(base: PortfolioParams) -> PortfolioParams:
        return apply_candidate_tuning(base, tuning, selector_mode=selector_mode)

    return _resolve


def apply_candidate_standard_v1(params: PortfolioParams) -> PortfolioParams:
    """週次 TOML を基準に多点・満額寄りの候補 v1 (固定上限 10・固定予算 3,000)."""
    budget = CANDIDATE_STANDARD_V1.race_budget_jpy
    kelly_cap = max(100, budget // CANDIDATE_STANDARD_V1.target_tickets_max)
    tuning = CandidateTuningParams.v2_defaults()
    update = _candidate_tuning_update(
        budget_jpy=budget,
        max_tickets=CANDIDATE_STANDARD_V1.target_tickets_max,
        tuning=tuning,
    )
    update["kelly_max_bet_per_ticket"] = kelly_cap
    return params.model_copy(update=update)


def apply_candidate_standard_v2(
    params: PortfolioParams,
    *,
    default_budget_jpy: int = CANDIDATE_RACE_BUDGET_JPY,
) -> PortfolioParams:
    """候補 v2: 正本予算は ``default_budget_jpy`` (既定 3,000)。点数は slot から導出."""
    tuning = CandidateTuningParams.v2_defaults()
    return apply_candidate_tuning(params, tuning, default_budget_jpy=default_budget_jpy)


def apply_candidate_standard_v3(
    params: PortfolioParams,
    *,
    tuning: CandidateTuningParams | None = None,
    default_budget_jpy: int = CANDIDATE_RACE_BUDGET_JPY,
) -> PortfolioParams:
    """候補 v3: ``CANDIDATE_V3_TUNING`` または引数のチューニングを適用する."""
    resolved = tuning or CANDIDATE_V3_TUNING
    return apply_candidate_tuning(params, resolved, default_budget_jpy=default_budget_jpy)
