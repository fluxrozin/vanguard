"""P1 Shadow Kelly 比較用の差分 JSON を生成する."""

from __future__ import annotations

from typing import TypedDict


class ShadowMetrics(TypedDict):
    roi_proxy_corrected: float
    max_drawdown: float
    n_bets: int


class StakingModeShadowDiff(TypedDict):
    prod: ShadowMetrics
    kelly_full: ShadowMetrics
    roi_proxy_diff_pct: float
    max_drawdown_diff: float
    n_bets_diff_pct: float


def build_staking_mode_shadow_diff(
    *,
    prod: ShadowMetrics,
    kelly_full: ShadowMetrics,
) -> StakingModeShadowDiff:
    """本番 fixed と Shadow ¼ Kelly の週次指標差分を返す."""
    prod_roi = prod["roi_proxy_corrected"]
    shadow_roi = kelly_full["roi_proxy_corrected"]
    roi_diff_pct = 0.0 if prod_roi == 0 else (shadow_roi - prod_roi) / prod_roi * 100.0

    prod_bets = prod["n_bets"]
    shadow_bets = kelly_full["n_bets"]
    bets_diff_pct = 0.0 if prod_bets == 0 else (shadow_bets - prod_bets) / prod_bets * 100.0

    return {
        "prod": prod,
        "kelly_full": kelly_full,
        "roi_proxy_diff_pct": roi_diff_pct,
        "max_drawdown_diff": kelly_full["max_drawdown"] - prod["max_drawdown"],
        "n_bets_diff_pct": bets_diff_pct,
    }
