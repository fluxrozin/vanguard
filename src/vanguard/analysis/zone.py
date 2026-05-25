"""Zone Doctrine (rank_ratio) の純粋関数 (Vol.II §02 / Plan §5.2)."""

from __future__ import annotations

import math
from typing import Any, Literal, cast

ZoneLabel = Literal["A", "B", "C"]

ZONE_THRESHOLD_A: float = 0.25
ZONE_THRESHOLD_B: float = 0.60


def compute_rank_ratio(popularity: int, n_horses: int) -> float:
    """Vol.II §02 の rank_ratio を計算する.

    popularity は 1 始まり (1 が単勝最人気)。除外馬を除いた出走頭数で除す。

    Args:
        popularity: 人気順 (1 始まり).
        n_horses: 出走頭数.

    Returns:
        rank_ratio = popularity / n_horses.

    Raises:
        ValueError: 入力が範囲外の場合.
    """
    if n_horses <= 0:
        raise ValueError("n_horses must be positive")
    if popularity < 1 or popularity > n_horses:
        raise ValueError("popularity out of range")
    return popularity / n_horses


def zone_of(rank_ratio: float) -> ZoneLabel:
    """rank_ratio から Zone ラベルを返す."""
    if rank_ratio <= ZONE_THRESHOLD_A:
        return "A"
    if rank_ratio <= ZONE_THRESHOLD_B:
        return "B"
    return "C"


def resolve_rank_ratio(popularity: object, n_horses: int) -> tuple[float, ZoneLabel]:
    """候補行の popularity から rank_ratio / zone を返す (不正値はクランプ).

    Portfolio 観測専用。OOF や欠損 popularity で Optuna / 週次 replay が停止しないよう、
    `compute_rank_ratio` とは別に寛容な解決を行う。
    """
    if n_horses <= 0:
        return 1.0, "C"
    pop_int = n_horses
    try:
        pop_raw = float(cast(Any, popularity))
        if math.isfinite(pop_raw):
            pop_int = max(1, min(round(pop_raw), n_horses))
    except (TypeError, ValueError):
        pass
    ratio = pop_int / n_horses
    return ratio, zone_of(ratio)
