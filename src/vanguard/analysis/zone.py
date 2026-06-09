"""Zone Doctrine (rank_ratio) の純粋関数 (Vol.II §02 / Plan §5.2)."""

from __future__ import annotations

import math
from typing import Any, Literal, cast

import pandas as pd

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


def append_rank_ratio_zone_columns(
    frame: pd.DataFrame,
    *,
    popularity_col: str = "popularity",
    race_id_col: str = "race_id",
) -> pd.DataFrame:
    """DataFrame に rank_ratio / zone 列を付与する (Layer1 禁止 · Portfolio 観測用)."""
    if frame.empty or popularity_col not in frame.columns or race_id_col not in frame.columns:
        return frame
    out = frame.copy()
    n_horses_series = out.groupby(race_id_col, observed=True)[race_id_col].transform("count")
    rank_ratios: list[float] = []
    zones: list[ZoneLabel] = []
    for pop, n_horses in zip(out[popularity_col], n_horses_series, strict=True):
        ratio, zone = resolve_rank_ratio(pop, int(n_horses))
        rank_ratios.append(ratio)
        zones.append(zone)
    out["rank_ratio"] = rank_ratios
    out["zone"] = zones
    return out


def implied_probability(odds: float, others_odds: list[float] | None = None) -> float:
    """市場 implied probability。控除率は近似的に正規化で吸収する.

    others_odds が与えられた場合は同一レース内で合計 1.0 に正規化する。
    """
    if odds <= 0:
        raise ValueError("odds must be positive")
    raw = 1.0 / odds
    if not others_odds:
        return raw
    total = sum(1.0 / o for o in [odds, *others_odds] if o > 0)
    return raw / total if total > 0 else raw


def signed_kl(p_pred: float, p_implied: float, eps: float = 1e-6) -> float:
    """Vol.II §03 の signed KL.

    符号: p_pred > p_implied のとき正 (モデルが過小評価と判定).
    """
    p = max(min(p_pred, 1 - eps), eps)
    q = max(min(p_implied, 1 - eps), eps)
    return math.log(p / q) * abs(p - q)


def kl_zone_multiplier(
    zone: ZoneLabel,
    signed_kl_value: float,
    *,
    theta_high: float = 0.10,
    gamma: float = 2.0,
) -> float:
    """6 マスごとの EV 倍率関数 (Vol.II §03 / Plan §5.3.1)."""
    skl = signed_kl_value
    if zone == "A":
        return 1.00 if skl >= 0 else 0.00
    if zone == "B":
        if skl >= 0:
            ratio = min(skl / theta_high, 1.0)
            return 1.0 + 0.20 * ratio
        return 0.50
    if skl >= theta_high:
        ratio = min(skl / (theta_high * gamma), 1.0)
        return 1.30 + 0.20 * ratio
    return 0.00
