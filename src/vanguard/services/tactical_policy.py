"""戦術プリセット用 TacticalPolicy: ② 賭け金束 + ③ 券種・目的関数.

PRO の conservative / diversify / aggressive のみ対象。標準は週次 MILP、gamble は PLAY 専用。
Vol.III §07 採用券種マトリクスを機械可読化し、リクエストスコープの PortfolioParams にのみ反映する。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, TypedDict

from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES, PortfolioParams
from vanguard.models.prediction import BetType, ProRaceTactic

TacticalObjectiveMode = Literal["min_drawdown", "max_hit_frequency", "max_expected_profit"]
BetTypeAdoptionLevel = Literal["primary", "adopt", "auxiliary", "excluded"]

_ADOPTION_WEIGHT: dict[BetTypeAdoptionLevel, float] = {
    "primary": 1.0,
    "adopt": 0.55,
    "auxiliary": 0.2,
    "excluded": 0.0,
}

# webui-guide.md §9.4.5.2a / Vol.III §07 -- 2026-05-28 正本
_TACTIC_BET_MATRIX: dict[str, dict[BetType, BetTypeAdoptionLevel]] = {
    "conservative": {
        "win": "excluded",
        "show": "primary",
        "wide": "adopt",
        "frame_quinella": "auxiliary",
        "quinella": "auxiliary",
        "exacta": "excluded",
        "trio": "excluded",
        "trifecta": "excluded",
    },
    "diversify": {
        "win": "excluded",
        "show": "auxiliary",
        "wide": "primary",
        "frame_quinella": "auxiliary",
        "quinella": "adopt",
        "exacta": "excluded",
        "trio": "adopt",
        "trifecta": "excluded",
    },
    "aggressive": {
        "win": "primary",
        "show": "excluded",
        "wide": "excluded",
        "frame_quinella": "excluded",
        "quinella": "auxiliary",
        "exacta": "adopt",
        "trio": "auxiliary",
        "trifecta": "auxiliary",
    },
}

_OBJECTIVE_BY_MODE: dict[TacticalObjectiveMode, dict[str, float]] = {
    "min_drawdown": {
        "single_race_objective_profit_sum_weight": 0.85,
        "single_race_objective_or_hit_weight": 0.2,
        "single_race_objective_ticket_count_weight": 0.0,
        "single_race_objective_concentration_penalty_weight": 0.4,
        "single_race_objective_profit_p10_weight": 0.15,
    },
    "max_hit_frequency": {
        "single_race_objective_profit_sum_weight": 0.65,
        "single_race_objective_or_hit_weight": 0.5,
        "single_race_objective_ticket_count_weight": 0.2,
        "single_race_objective_concentration_penalty_weight": 0.12,
        "single_race_objective_profit_p10_weight": 0.0,
    },
    "max_expected_profit": {
        "single_race_objective_profit_sum_weight": 1.0,
        "single_race_objective_or_hit_weight": 0.0,
        "single_race_objective_ticket_count_weight": 0.0,
        "single_race_objective_concentration_penalty_weight": 0.05,
        "single_race_objective_profit_p10_weight": 0.1,
    },
}

_TACTIC_OBJECTIVE_MODE: dict[str, TacticalObjectiveMode] = {
    "conservative": "min_drawdown",
    "diversify": "max_hit_frequency",
    "aggressive": "max_expected_profit",
}

# excluded bet types: large ev_threshold add for ERI gate
_EXCLUDED_EV_THRESHOLD_ADD = 5.0
_AUXILIARY_EV_THRESHOLD_ADD = 0.02

# T-30 §5A.5: 三連系は研究枠のみ — standard BT でも本番資金への混入を禁止する
_STANDARD_BT_DOCTRINE_EXCLUDED: frozenset[BetType] = frozenset({"trifecta", "trio"})
# Satellite: 馬連・馬単は強い優位が確認された場合のみ (Core より厳しい ERI 加算)
_SATELLITE_BET_TYPES: frozenset[BetType] = frozenset({"quinella", "exacta"})
_SATELLITE_EV_THRESHOLD_ADD = 0.20

# T-30 §5A.5 Core / Satellite / Research — standard BT 専用 (本番 API は触らない)
_STANDARD_BT_DOCTRINE_ADOPTION: dict[BetType, BetTypeAdoptionLevel] = {
    "show": "primary",
    "wide": "adopt",
    "win": "adopt",
    "frame_quinella": "auxiliary",
    "quinella": "auxiliary",
    "exacta": "auxiliary",
    "trio": "excluded",
    "trifecta": "excluded",
}


class TacticalPolicyView(TypedDict):
    """監査・テスト用の平坦化ビュー."""

    objective_mode: TacticalObjectiveMode
    bet_type_weights: dict[str, float]
    ev_threshold_add: dict[str, float]


@dataclass(frozen=True)
class TacticalPolicy:
    """戦術1件分の ③ 層 + 目的関数。② は TacticProfile / TacticDelta が担当."""

    tactic: ProRaceTactic
    objective_mode: TacticalObjectiveMode
    adoption_by_bet_type: dict[BetType, BetTypeAdoptionLevel]

    def normalized_bet_type_weights(self) -> dict[BetType, float]:
        raw = {bt: _ADOPTION_WEIGHT[self.adoption_by_bet_type[bt]] for bt in ALL_BET_TYPES}
        total = sum(raw.values())
        if total <= 0:
            return {bt: (1.0 if bt == "show" else 0.0) for bt in ALL_BET_TYPES}
        return {bt: raw[bt] / total for bt in ALL_BET_TYPES}

    def ev_threshold_add_by_bet_type(self) -> dict[BetType, float]:
        out: dict[BetType, float] = {}
        for bt in ALL_BET_TYPES:
            level = self.adoption_by_bet_type[bt]
            if level == "excluded":
                out[bt] = _EXCLUDED_EV_THRESHOLD_ADD
            elif level == "auxiliary":
                out[bt] = _AUXILIARY_EV_THRESHOLD_ADD
            else:
                out[bt] = 0.0
        return out

    def objective_param_updates(self) -> dict[str, float]:
        return dict(_OBJECTIVE_BY_MODE[self.objective_mode])

    def to_view(self) -> TacticalPolicyView:
        return TacticalPolicyView(
            objective_mode=self.objective_mode,
            bet_type_weights={k: v for k, v in self.normalized_bet_type_weights().items()},
            ev_threshold_add={k: v for k, v in self.ev_threshold_add_by_bet_type().items()},
        )


def get_tactical_policy(pro_race_tactic: ProRaceTactic) -> TacticalPolicy | None:
    """戦術3種のみ TacticalPolicy を返す。standard / gamble は None."""
    if pro_race_tactic in ("standard", "gamble"):
        return None
    matrix = _TACTIC_BET_MATRIX.get(pro_race_tactic)
    mode = _TACTIC_OBJECTIVE_MODE.get(pro_race_tactic)
    if matrix is None or mode is None:
        return None
    return TacticalPolicy(
        tactic=pro_race_tactic,
        objective_mode=mode,
        adoption_by_bet_type=dict(matrix),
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


def _portfolio_ev_threshold_fields(base: PortfolioParams, policy: TacticalPolicy) -> dict[str, float]:
    adds = policy.ev_threshold_add_by_bet_type()
    return _portfolio_ev_threshold_fields_from_adds(base, adds)


def _portfolio_ev_threshold_fields_from_adds(
    base: PortfolioParams,
    adds: Mapping[BetType, float],
) -> dict[str, float]:
    return {
        "ev_threshold_win": base.ev_threshold_win + adds.get("win", 0.0),
        "ev_threshold_show": base.ev_threshold_show + adds.get("show", 0.0),
        "ev_threshold_wide": base.ev_threshold_wide + adds.get("wide", 0.0),
        "ev_threshold_frame_quinella": base.ev_threshold_frame_quinella + adds.get("frame_quinella", 0.0),
        "ev_threshold_quinella": base.ev_threshold_quinella + adds.get("quinella", 0.0),
        "ev_threshold_exacta": base.ev_threshold_exacta + adds.get("exacta", 0.0),
        "ev_threshold_trio": base.ev_threshold_trio + adds.get("trio", 0.0),
        "ev_threshold_trifecta": base.ev_threshold_trifecta + adds.get("trifecta", 0.0),
    }


def _standard_bt_doctrine_ev_threshold_adds() -> dict[BetType, float]:
    adds = {bt: 0.0 for bt in ALL_BET_TYPES}
    for bet_type in _STANDARD_BT_DOCTRINE_EXCLUDED:
        adds[bet_type] = _EXCLUDED_EV_THRESHOLD_ADD
    adds["frame_quinella"] = _AUXILIARY_EV_THRESHOLD_ADD
    for bet_type in _SATELLITE_BET_TYPES:
        adds[bet_type] = _SATELLITE_EV_THRESHOLD_ADD
    return adds


def _standard_bt_doctrine_normalized_weights() -> dict[BetType, float]:
    raw = {bt: _ADOPTION_WEIGHT[_STANDARD_BT_DOCTRINE_ADOPTION[bt]] for bt in ALL_BET_TYPES}
    for bet_type in _STANDARD_BT_DOCTRINE_EXCLUDED:
        raw[bet_type] = 0.0
    total = sum(raw.values())
    if total <= 0:
        return {bt: (1.0 if bt == "show" else 0.0) for bt in ALL_BET_TYPES}
    return {bt: raw[bt] / total for bt in ALL_BET_TYPES}


def apply_standard_bt_doctrine_policy(*, params: PortfolioParams) -> PortfolioParams:
    """standard preset の BT 用: T-30 §5A.5 Core/Satellite/Research + min_drawdown 目的関数.

    - Core (複勝・ワイド・単勝): 券種重み優先
    - Satellite (馬連・馬単・枠連): ERI 加算で強い優位のみ通過
    - Research (三連系): excluded 相当で本番資金から除外
    - 単レース MILP 目的: min_drawdown (分散・集中度ペナルティ)

    本番 API の ``standard`` は U0 積極正本。legacy BT (``standard_psych_profile=off|v2``) のみ適用する。
    """
    adds = _standard_bt_doctrine_ev_threshold_adds()
    weights = _standard_bt_doctrine_normalized_weights()
    update: dict[str, float | int | bool] = {
        **_portfolio_weight_fields(weights),
        **_portfolio_ev_threshold_fields_from_adds(params, adds),
        **_OBJECTIVE_BY_MODE["min_drawdown"],
    }
    return params.model_copy(update=update)


def apply_standard_bt_doctrine_exclusions(*, params: PortfolioParams) -> PortfolioParams:
    """後方互換エイリアス。``apply_standard_bt_doctrine_policy`` を呼ぶ."""
    return apply_standard_bt_doctrine_policy(params=params)


def apply_tactical_policy_to_portfolio_params(
    *,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> PortfolioParams:
    """② 適用済み params に ③ 券種重み・EV 加算・単レース目的関数をマージする.

    v2 有効時は ``tactic_profile.apply_tactic_profile_to_portfolio_params`` に委譲する。
    """
    from vanguard.services.tactic_profile import (
        apply_tactic_profile_to_portfolio_params,
        get_tactic_profile,
    )

    if get_tactic_profile(pro_race_tactic) is not None:
        return apply_tactic_profile_to_portfolio_params(params=params, pro_race_tactic=pro_race_tactic)

    policy = get_tactical_policy(pro_race_tactic)
    if policy is None:
        return params
    weights = policy.normalized_bet_type_weights()
    update: dict[str, float | int | bool] = {
        **_portfolio_weight_fields(weights),
        **_portfolio_ev_threshold_fields(params, policy),
        **policy.objective_param_updates(),
    }
    return params.model_copy(update=update)
