"""券種別予算 cap (w_* x B_exec) の共有計算."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING

from vanguard.models.prediction import BetType

if TYPE_CHECKING:
    from vanguard.analysis.portfolio_simulator import PortfolioParams


def portfolio_bet_type_weights(params: PortfolioParams) -> dict[BetType, float]:
    """PortfolioParams の w_* を券種辞書として返す."""
    return {
        "win": max(float(params.w_win), 0.0),
        "show": max(float(params.w_show), 0.0),
        "wide": max(float(params.w_wide), 0.0),
        "frame_quinella": max(float(params.w_frame_quinella), 0.0),
        "quinella": max(float(params.w_quinella), 0.0),
        "exacta": max(float(params.w_exacta), 0.0),
        "trio": max(float(params.w_trio), 0.0),
        "trifecta": max(float(params.w_trifecta), 0.0),
    }


def normalize_portfolio_weights(params: PortfolioParams) -> dict[BetType, float]:
    """PortfolioParams の w_* を合計 1 に正規化して返す (MILP / シミュレータ / API 共通)."""
    raw = portfolio_bet_type_weights(params)
    total = sum(raw.values())
    if total <= 0:
        return {bet_type: (1.0 if bet_type == "win" else 0.0) for bet_type in raw}
    return {bet_type: weight / total for bet_type, weight in raw.items()}


def _all_bet_types() -> tuple[BetType, ...]:
    from vanguard.analysis.portfolio_simulator import ALL_BET_TYPES

    return ALL_BET_TYPES


def compute_effective_bet_type_caps(
    budget_exec: int,
    weights: Mapping[BetType, float],
    *,
    uniform_share: float | None,
) -> dict[BetType, int]:
    """design §2.6: effective_cap[bt] = min(floor(B*w), floor(B*uniform_share))."""
    all_bet_types = _all_bet_types()
    if budget_exec <= 0:
        return dict.fromkeys(all_bet_types, 0)

    uniform_ceiling: int | None = None
    if uniform_share is not None:
        clamped = min(max(float(uniform_share), 0.0), 1.0)
        uniform_ceiling = max(0, int(budget_exec * clamped))

    caps: dict[BetType, int] = {}
    for bet_type in all_bet_types:
        weight = max(float(weights.get(bet_type, 0.0)), 0.0)
        type_cap = max(0, int(budget_exec * weight))
        if uniform_ceiling is not None:
            caps[bet_type] = min(type_cap, uniform_ceiling) if type_cap > 0 else 0
        else:
            caps[bet_type] = type_cap
    return caps


def compute_effective_bet_type_caps_from_params(
    *,
    params: PortfolioParams,
    budget_exec: int,
) -> dict[BetType, int]:
    """params の w_* と max_share_per_bet_type から effective cap を求める."""
    uniform = min(max(float(params.single_race_max_share_per_bet_type), 0.0), 1.0)
    return compute_effective_bet_type_caps(
        budget_exec,
        portfolio_bet_type_weights(params),
        uniform_share=uniform,
    )


def per_bet_type_cap_for_ticket(bet_type: BetType, caps: Mapping[BetType, int]) -> int:
    """貪欲 / MILP 共通の券種 cap 参照."""
    return max(0, int(caps.get(bet_type, 0)))
