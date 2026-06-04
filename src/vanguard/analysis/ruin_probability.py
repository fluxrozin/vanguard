"""破産確率のモンテカルロ推定 (週次監査・M-S4).

``RUIN_PROBABILITY_*_THRESHOLD`` と ``RuinRiskLevel`` の ``halt`` / ``warn`` は
週次 JSON・``auto_halt_precheck`` 用の**監視ラベル**である。本番の賭け停止や
``staking_mode`` 上書きには使わない (Doctrine I3 · ``operations-guide`` §4.2.2)。
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Literal, TypedDict

RuinRiskLevel = Literal["ok", "warn", "halt", "unknown"]

# 監視ラベル用閾値 (自動停止には接続しない)
RUIN_PROBABILITY_WARN_THRESHOLD: float = 0.05
RUIN_PROBABILITY_HALT_THRESHOLD: float = 0.10


class RuinMonteCarloResult(TypedDict):
    available: bool
    n_trials: int
    n_bets: int
    initial_bankroll_jpy: float
    ruin_bankroll_jpy: float
    ruin_probability: float
    seed: int


def per_bet_roi_from_stakes(*, bet_amounts: Sequence[float], profits: Sequence[float]) -> list[float]:
    """賭け金と損益から per-bet ROI を構築する (不的中は 0 未満にしない)."""
    rois: list[float] = []
    for amount, profit in zip(bet_amounts, profits, strict=True):
        if amount <= 0:
            continue
        rois.append(max(0.0, (amount + profit) / amount))
    return rois


def estimate_ruin_probability_monte_carlo(
    bet_rois: Sequence[float],
    *,
    initial_bankroll_jpy: float,
    unit_stake_jpy: float = 1000.0,
    ruin_bankroll_fraction: float = 0.25,
    n_trials: int = 10_000,
    seed: int = 42,
) -> RuinMonteCarloResult:
    """賭け順をシャッフルしたモンテカルロで破産確率を推定する.

    破産は ``bankroll <= initial * ruin_bankroll_fraction`` と定義する。
    各試行では ``unit_stake_jpy * (roi - 1)`` を順に累積する (簡易モデル)。
    """
    if initial_bankroll_jpy <= 0 or not bet_rois or n_trials <= 0:
        return RuinMonteCarloResult(
            available=False,
            n_trials=0,
            n_bets=len(bet_rois),
            initial_bankroll_jpy=initial_bankroll_jpy,
            ruin_bankroll_jpy=initial_bankroll_jpy * ruin_bankroll_fraction,
            ruin_probability=0.0,
            seed=seed,
        )

    ruin_level = initial_bankroll_jpy * ruin_bankroll_fraction
    rng = random.Random(seed)
    n = len(bet_rois)
    ruin_hits = 0
    for _ in range(n_trials):
        bankroll = initial_bankroll_jpy
        order = list(range(n))
        rng.shuffle(order)
        ruined = False
        for idx in order:
            bankroll += unit_stake_jpy * (bet_rois[idx] - 1.0)
            if bankroll <= ruin_level:
                ruin_hits += 1
                ruined = True
                break
        if not ruined and bankroll <= ruin_level:
            ruin_hits += 1

    return RuinMonteCarloResult(
        available=True,
        n_trials=n_trials,
        n_bets=n,
        initial_bankroll_jpy=initial_bankroll_jpy,
        ruin_bankroll_jpy=ruin_level,
        ruin_probability=ruin_hits / n_trials,
        seed=seed,
    )


def ruin_probability_from_bet_rows(
    rows: Sequence[dict[str, str]],
    *,
    initial_bankroll_jpy: float | None = None,
    n_trials: int = 10_000,
    seed: int = 42,
) -> float | None:
    """bet 行 dict から破産確率を推定する (週次パイプライン用)."""
    amounts: list[float] = []
    profits: list[float] = []
    for row in rows:
        amount = float(row.get("bet_amount", 0.0) or 0.0)
        if amount <= 0:
            continue
        amounts.append(amount)
        profits.append(float(row.get("profit", 0.0) or 0.0))
    if not amounts:
        return None
    bankroll = float(initial_bankroll_jpy if initial_bankroll_jpy is not None else 100_000.0)
    result = estimate_ruin_probability_monte_carlo(
        per_bet_roi_from_stakes(bet_amounts=amounts, profits=profits),
        initial_bankroll_jpy=bankroll,
        n_trials=n_trials,
        seed=seed,
    )
    return float(result["ruin_probability"]) if result["available"] else None


def classify_ruin_risk(ruin_probability: float | None) -> RuinRiskLevel:
    """破産確率推定値から監視レベルを返す (週次 JSON 用。自動停止は行わない)."""
    if ruin_probability is None:
        return "unknown"
    if ruin_probability >= RUIN_PROBABILITY_HALT_THRESHOLD:
        return "halt"
    if ruin_probability >= RUIN_PROBABILITY_WARN_THRESHOLD:
        return "warn"
    return "ok"
