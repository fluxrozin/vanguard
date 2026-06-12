"""MILP (Mixed-Integer Linear Programming) による馬券選抜 (Phase C).

PuLP + CBC ソルバで、ERI 最大化 + 予算制約の厳密最適化を行う。
貪欲法のフォールバックも内包する。

L2c 系: 券別最小購入 (円) は `PortfolioParams.milp_min_spend_jpy_by_bet_type` 。
候補行がある券種かつ 0 < floor <= type_cap のときのみ下限制約を掛ける。
- **hard**: 合計購入円 >= floor
- **soft**: 合計購入円 + slack >= floor 、目的から `milp_min_spend_soft_penalty_per_yen * slack` を減算
- `milp_min_spend_mode` が hard かつ最適化不可のとき、
  `milp_on_hard_infeasible_try_soft` が真なら **1 度だけ** soft で再解する

**運用 (2026-04-26)**: ソルバは CBC。時間上限 `milp_cbc_time_limit_sec` 。失敗・非最適は貪欲へ
フォールバック。L2 ゲートの `roi_slippage_3pct` は `portfolio_metrics` 側 (本モジュール外)。

単体レース用 MILP (`single_race_optimizer` 等) とは目的・制約が異なる。週次 P2-7.1
試行手順は `docs/analysis/evidence/step5_shadow_milp_audit_20260416.md` を正本とする。

目的関数は ``maximize Σ bet_amount x ev_adj`` (期待利益最大化) でありリスク中立である。
Kelly 最大化 (期待対数資産) とは異なるが、``kelly_max_bet_per_ticket`` 等のハードキャップと
2 段階 (MILP 選抜 → Kelly サイジング) で実運用リスクを抑える設計とする。
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import structlog

from vanguard.analysis.bet_type_spec import apply_bet_type_spec_race_stake_profile
from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES as _MILP_BET_TYPE_ORDER

if TYPE_CHECKING:
    import pandas as pd
    import pulp

    from vanguard.analysis.portfolio_simulator import BetType, PortfolioParams
    from vanguard.models.prediction import PredictionTicket

logger = structlog.get_logger()

_MinpFloor = Literal["hard", "soft"]
_BET_UNIT_JPY = 100


def _floor_bet_amounts_jra_unit(amounts):
    """100 円単位に切り捨てる (JRA 最小購入単位)."""
    return (amounts.astype(int) // _BET_UNIT_JPY * _BET_UNIT_JPY).clip(lower=0)


def _apply_milp_post_guardrails(result: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    """MILP 解後: guardrail 乗数を bet_amount に適用する (M-13)."""
    if result.empty or params.guardrail_multiplier >= 1.0:
        return result
    out = result.copy()
    scaled = (out["bet_amount"].astype(float) * params.guardrail_multiplier).astype(int).clip(lower=0)
    out["bet_amount"] = _floor_bet_amounts_jra_unit(scaled)
    return out[out["bet_amount"] > 0].copy()


def _cbc_time_limit_sec(params: PortfolioParams) -> int:
    t = float(params.milp_cbc_time_limit_sec)
    return int(max(1, min(30, round(t))))


def _any_milp_floor_configured(params: PortfolioParams) -> bool:
    return any(int(v) > 0 for v in params.milp_min_spend_jpy_by_bet_type.values())


def _apply_bet_type_spec_to_milp_result(result: pd.DataFrame, params: PortfolioParams) -> pd.DataFrame:
    """MILP 解の bet_amount に BetTypeSpec (+ 案 C 予算中立化) を適用する."""
    return apply_bet_type_spec_race_stake_profile(
        result,
        kelly_max_bet_per_ticket=params.kelly_max_bet_per_ticket,
        max_bet_per_race=params.max_bet_per_race,
    )


def select_tickets_milp(
    candidates: pd.DataFrame,
    params: PortfolioParams,
) -> pd.DataFrame:
    """MILP でシミュレータ候補 DataFrame から最適チケットを選抜する.

    candidates は _build_single_candidates / _build_wide_candidates の出力を
    concat したもので、bet_type, ev_adj, p_hit, odds_adj, bet_amount 列を含む。

    PuLP が利用不能またはソルバ失敗時は貪欲法にフォールバックする。
    """
    if candidates.empty:
        return candidates
    if params.staking_mode == "halt":
        return candidates.iloc[0:0].copy()

    try:
        mode: _MinpFloor = params.milp_min_spend_mode
        result = _solve_milp_dataframe(candidates, params, min_floor_mode=mode)
        if result is not None:
            return _apply_milp_post_guardrails(result, params)
        if mode == "hard" and params.milp_on_hard_infeasible_try_soft and _any_milp_floor_configured(params):
            logger.info("MILP 最適化が不可、ソフト下限で再試行")
            result = _solve_milp_dataframe(candidates, params, min_floor_mode="soft")
            if result is not None:
                return _apply_milp_post_guardrails(result, params)
    except Exception:
        logger.warning("MILP ソルバが失敗、貪欲法にフォールバック", exc_info=True)

    from vanguard.analysis.portfolio_simulator import _select_tickets

    return _select_tickets(candidates, params)


def select_tickets_milp_api(
    candidates: list[PredictionTicket],
    *,
    params: PortfolioParams,
    total_budget_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> list[PredictionTicket]:
    """MILP で API 向け PredictionTicket リストから最適チケットを選抜する.

    PuLP が利用不能またはソルバ失敗時は貪欲法にフォールバックする。
    """
    if not candidates:
        return []

    try:
        mode: _MinpFloor = params.milp_min_spend_mode
        result = _solve_milp_tickets(
            candidates,
            params=params,
            total_budget_override=total_budget_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
            min_floor_mode=mode,
        )
        if result is not None:
            return result
        if mode == "hard" and params.milp_on_hard_infeasible_try_soft and _any_milp_floor_configured(params):
            logger.info("MILP (API) 最適化が不可、ソフト下限で再試行")
            result = _solve_milp_tickets(
                candidates,
                params=params,
                total_budget_override=total_budget_override,
                max_tickets_by_type_override=max_tickets_by_type_override,
                min_floor_mode="soft",
            )
            if result is not None:
                return result
    except Exception:
        logger.warning("MILP ソルバが失敗、貪欲法にフォールバック", exc_info=True)

    from vanguard.services.prediction_service import _select_tickets_with_risk_control

    return _select_tickets_with_risk_control(
        candidates,
        params=params,
        total_budget_override=total_budget_override,
        max_tickets_by_type_override=max_tickets_by_type_override,
    )


def _solve_milp_dataframe(
    candidates: pd.DataFrame,
    params: PortfolioParams,
    *,
    min_floor_mode: _MinpFloor,
) -> pd.DataFrame | None:
    """DataFrame ベースの MILP ソルバ (シミュレータ用)."""
    import pulp

    n = len(candidates)
    if n == 0:
        return candidates.iloc[0:0].copy()

    from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights

    weights = normalize_portfolio_weights(params)
    idx = list(range(n))
    ev_vals = candidates["ev_adj"].tolist()

    prob = pulp.LpProblem("ticket_selection", pulp.LpMaximize)

    x = [prob.add_variable(f"x_{i}", cat="Binary") for i in idx]
    y = [prob.add_variable(f"y_{i}", lowBound=0, cat="Integer") for i in idx]

    obj = pulp.lpSum(y[i] * ev_vals[i] for i in idx)
    use_soft = min_floor_mode == "soft"
    penalty = float(params.milp_min_spend_soft_penalty_per_yen)
    bet_types_col = candidates["bet_type"].tolist()
    min_spend = params.milp_min_spend_jpy_by_bet_type
    slacks: list[pulp.LpVariable] = []

    for bt in _MILP_BET_TYPE_ORDER:
        bt_indices = [i for i in idx if bet_types_col[i] == bt]
        if not bt_indices:
            continue
        w = weights.get(bt, 0.0)
        type_cap = int(params.max_bet_per_race * w)
        prob += pulp.lpSum(x[i] for i in bt_indices) <= params.max_tickets_per_race_per_type
        prob += pulp.lpSum(y[i] * 100 for i in bt_indices) <= type_cap
        floor_yen = int(min_spend.get(bt, 0))
        if floor_yen > 0 and type_cap > 0 and floor_yen <= type_cap:
            line = pulp.lpSum(y[i] * 100 for i in bt_indices)
            if use_soft and penalty > 0.0:
                sbt = prob.add_variable(f"smin_{bt}", lowBound=0, cat="Continuous")
                slacks.append(sbt)
                prob += line + sbt >= floor_yen
            else:
                prob += line >= floor_yen
    if use_soft and slacks and penalty > 0.0:
        obj += -penalty * pulp.lpSum(s for s in slacks)

    prob += obj
    prob += pulp.lpSum(y[i] * 100 for i in idx) <= params.max_bet_per_race

    type_cap_by_idx: list[int] = []
    for i in idx:
        bt = bet_types_col[i]
        w = weights.get(bt, 0.0)
        type_cap_by_idx.append(int(params.max_bet_per_race * w))

    for i in idx:
        prob += y[i] >= x[i]
        per_ticket_cap = type_cap_by_idx[i]
        if params.kelly_max_bet_per_ticket > 0:
            per_ticket_cap = min(per_ticket_cap, int(params.kelly_max_bet_per_ticket))
        prob += y[i] * 100 <= per_ticket_cap * x[i]

    tlim = _cbc_time_limit_sec(params)
    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=tlim))
    if status != pulp.constants.LpStatusOptimal:
        logger.warning("MILP 最適解なし", status=pulp.LpStatus[status])
        return None

    selected_indices = [i for i in idx if pulp.value(x[i]) is not None and pulp.value(x[i]) >= 0.5]
    if not selected_indices:
        return candidates.iloc[0:0].copy()

    result = candidates.iloc[selected_indices].copy()
    result["bet_amount"] = [round(float(pulp.value(y[i]) or 0.0) * 100.0) for i in selected_indices]
    result = result[result["bet_amount"] > 0]
    result = _apply_bet_type_spec_to_milp_result(result, params)
    if not result.empty:
        logger.info("MILP 最適化完了", n_selected=len(result), total_bet=int(result["bet_amount"].sum()))
    return result


def _solve_milp_tickets(
    candidates: list[PredictionTicket],
    *,
    params: PortfolioParams,
    total_budget_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
    min_floor_mode: _MinpFloor = "hard",
) -> list[PredictionTicket] | None:
    """PredictionTicket リストベースの MILP ソルバ (API 用)."""
    import pulp

    from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights

    n = len(candidates)
    if n == 0:
        return []

    budget = params.max_bet_per_race if total_budget_override is None else total_budget_override
    max_per_type_base = params.max_tickets_per_race_per_type
    weights = normalize_portfolio_weights(params)
    idx = list(range(n))
    use_soft = min_floor_mode == "soft"
    penalty = float(params.milp_min_spend_soft_penalty_per_yen)
    min_spend = params.milp_min_spend_jpy_by_bet_type
    slacks: list[pulp.LpVariable] = []

    prob = pulp.LpProblem("api_ticket_selection", pulp.LpMaximize)

    x = [prob.add_variable(f"x_{i}", cat="Binary") for i in idx]
    obj = pulp.lpSum(
        x[i] * candidates[i].recommended_bet_unit * (candidates[i].expected_return_index - 1.0) for i in idx
    )

    for bt in _MILP_BET_TYPE_ORDER:
        bt_indices = [i for i in idx if candidates[i].bet_type == bt]
        if not bt_indices:
            continue
        max_tickets = max_per_type_base
        if max_tickets_by_type_override:
            max_tickets = min(max_tickets, max_tickets_by_type_override.get(bt, max_tickets))
        w = weights.get(bt, 0.0)
        type_cap = int(budget * w)
        prob += pulp.lpSum(x[i] for i in bt_indices) <= max_tickets
        line = pulp.lpSum(x[i] * candidates[i].recommended_bet_unit for i in bt_indices)
        prob += line <= type_cap
        floor_yen = int(min_spend.get(bt, 0))
        if floor_yen > 0 and type_cap > 0 and floor_yen <= type_cap:
            if use_soft and penalty > 0.0:
                sbt = prob.add_variable(f"api_smin_{bt}", lowBound=0, cat="Continuous")
                slacks.append(sbt)
                prob += line + sbt >= floor_yen
            else:
                prob += line >= floor_yen
    if use_soft and slacks and penalty > 0.0:
        obj += -penalty * pulp.lpSum(s for s in slacks)
    prob += obj

    prob += pulp.lpSum(x[i] * candidates[i].recommended_bet_unit for i in idx) <= budget

    tlim = _cbc_time_limit_sec(params)
    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=tlim))
    if status != pulp.constants.LpStatusOptimal:
        logger.warning("MILP (API) 最適解なし", status=pulp.LpStatus[status])
        return None

    selected = [candidates[i] for i in idx if pulp.value(x[i]) is not None and pulp.value(x[i]) >= 0.5]
    logger.info("MILP (API) 最適化完了", n_selected=len(selected))
    return selected
