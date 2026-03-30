"""MILP (Mixed-Integer Linear Programming) による馬券選抜 (Phase C).

PuLP + CBC ソルバで、ERI 最大化 + 予算制約の厳密最適化を行う。
貪欲法のフォールバックも内包する。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

if TYPE_CHECKING:
    import pandas as pd

    from vanguard.analysis.portfolio_simulator import BetType, PortfolioParams
    from vanguard.models.prediction import PredictionTicket

logger = structlog.get_logger()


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

    try:
        result = _solve_milp_dataframe(candidates, params)
        if result is not None:
            return result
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
        result = _solve_milp_tickets(
            candidates,
            params=params,
            total_budget_override=total_budget_override,
            max_tickets_by_type_override=max_tickets_by_type_override,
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
) -> pd.DataFrame | None:
    """DataFrame ベースの MILP ソルバ (シミュレータ用)."""
    import pulp

    n = len(candidates)
    if n == 0:
        return candidates.iloc[0:0].copy()

    from vanguard.analysis.portfolio_simulator import _normalize_weights

    weights = _normalize_weights(params)
    idx = list(range(n))
    ev_vals = candidates["ev_adj"].tolist()

    prob = pulp.LpProblem("ticket_selection", pulp.LpMaximize)

    x = [pulp.LpVariable(f"x_{i}", cat="Binary") for i in idx]
    y = [pulp.LpVariable(f"y_{i}", lowBound=0, cat="Integer") for i in idx]

    prob += pulp.lpSum(y[i] * ev_vals[i] for i in idx)

    prob += pulp.lpSum(y[i] * 100 for i in idx) <= params.max_bet_per_race

    bet_types_col = candidates["bet_type"].tolist()
    for bt in ("win", "show", "wide", "quinella", "exacta", "trio", "trifecta"):
        bt_indices = [i for i in idx if bet_types_col[i] == bt]
        if not bt_indices:
            continue
        w = weights.get(bt, 0.0)
        type_cap = int(params.max_bet_per_race * w)
        prob += pulp.lpSum(x[i] for i in bt_indices) <= params.max_tickets_per_race_per_type
        prob += pulp.lpSum(y[i] * 100 for i in bt_indices) <= type_cap

    for i in idx:
        prob += y[i] >= x[i]
        prob += y[i] * 100 <= params.max_bet_per_race * x[i]

    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=5))
    if status != pulp.constants.LpStatusOptimal:
        logger.warning("MILP 最適解なし", status=pulp.LpStatus[status])
        return None

    selected_indices = [i for i in idx if pulp.value(x[i]) is not None and pulp.value(x[i]) >= 0.5]
    if not selected_indices:
        return candidates.iloc[0:0].copy()

    result = candidates.iloc[selected_indices].copy()
    result["bet_amount"] = [round(float(pulp.value(y[i]) or 0.0) * 100.0) for i in selected_indices]
    result = result[result["bet_amount"] > 0]
    logger.info("MILP 最適化完了", n_selected=len(result), total_bet=int(result["bet_amount"].sum()))
    return result


def _solve_milp_tickets(
    candidates: list[PredictionTicket],
    *,
    params: PortfolioParams,
    total_budget_override: int | None = None,
    max_tickets_by_type_override: dict[BetType, int] | None = None,
) -> list[PredictionTicket] | None:
    """PredictionTicket リストベースの MILP ソルバ (API 用)."""
    import pulp

    from vanguard.services.prediction_service import _normalize_weights

    n = len(candidates)
    if n == 0:
        return []

    budget = params.max_bet_per_race if total_budget_override is None else total_budget_override
    max_per_type_base = params.max_tickets_per_race_per_type
    weights = _normalize_weights(params)
    idx = list(range(n))

    prob = pulp.LpProblem("api_ticket_selection", pulp.LpMaximize)

    x = [pulp.LpVariable(f"x_{i}", cat="Binary") for i in idx]

    prob += pulp.lpSum(x[i] * (candidates[i].expected_return_index - 1.0) for i in idx)

    prob += pulp.lpSum(x[i] * candidates[i].recommended_bet_unit for i in idx) <= budget

    for bt in ("win", "show", "wide", "quinella", "exacta", "trio", "trifecta"):
        bt_indices = [i for i in idx if candidates[i].bet_type == bt]
        if not bt_indices:
            continue
        max_tickets = max_per_type_base
        if max_tickets_by_type_override:
            max_tickets = min(max_tickets, max_tickets_by_type_override.get(bt, max_tickets))
        w = weights.get(bt, 0.0)
        type_cap = int(budget * w)
        prob += pulp.lpSum(x[i] for i in bt_indices) <= max_tickets
        prob += pulp.lpSum(x[i] * candidates[i].recommended_bet_unit for i in bt_indices) <= type_cap

    status = prob.solve(pulp.PULP_CBC_CMD(msg=0, timeLimit=5))
    if status != pulp.constants.LpStatusOptimal:
        logger.warning("MILP (API) 最適解なし", status=pulp.LpStatus[status])
        return None

    selected = [candidates[i] for i in idx if pulp.value(x[i]) is not None and pulp.value(x[i]) >= 0.5]
    logger.info("MILP (API) 最適化完了", n_selected=len(selected))
    return selected
