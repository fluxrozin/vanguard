"""Doctrine Integration 週次監視ブロック (Plan §5.13)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import TypedDict

import pandas as pd

from vanguard.analysis.auto_halt import AutoHaltHistory, auto_halt_check
from vanguard.analysis.portfolio_simulator import PortfolioParams, compute_zone_share


class SignedKlDistribution(TypedDict):
    cell_a_plus_count: int
    cell_a_minus_skip_count: int
    cell_b_plus_buy_count: int
    cell_b_minus_fade_count: int
    cell_c_plus_dream_count: int
    cell_c_minus_spurious_count: int


class DoctrineAlignmentBlock(TypedDict):
    available: bool
    reason: str
    zone_share: dict[str, float]
    zone_share_within_anchor: bool
    signed_kl_distribution: SignedKlDistribution
    school_classification: str
    hit_rate: float
    avg_payout_multiplier: float
    auto_halt_status: str
    auto_halt_triggered: list[str]
    doctrine_penalty_alpha: float
    loss_week_labels: dict[str, int]


def _empty_signed_kl_distribution() -> SignedKlDistribution:
    return {
        "cell_a_plus_count": 0,
        "cell_a_minus_skip_count": 0,
        "cell_b_plus_buy_count": 0,
        "cell_b_minus_fade_count": 0,
        "cell_c_plus_dream_count": 0,
        "cell_c_minus_spurious_count": 0,
    }


def classify_school(*, hit_rate: float, avg_payout_multiplier: float) -> str:
    """Plan §5.13.2 の派閥判定 (監視のみ)."""
    if hit_rate >= 0.40 and avg_payout_multiplier < 3.0:
        return "favorite_backer"
    if hit_rate < 0.10 and avg_payout_multiplier > 20.0:
        return "longshot_gambler"
    if 0.20 <= hit_rate <= 0.35 and 4.0 <= avg_payout_multiplier <= 25.0:
        return "mid-tier hunter"
    return "unclassified"


def zone_share_within_anchor(
    zone_share: dict[str, float],
    *,
    params: PortfolioParams | None = None,
) -> bool:
    """Zone share が PortfolioParams の anchor 範囲内か."""
    ref = params or PortfolioParams()
    for label in ("A", "B", "C"):
        share = zone_share.get(label, 0.0)
        lo = ref.zone_share_min.get(label, 0.0)
        hi = ref.zone_share_max.get(label, 1.0)
        if share < lo or share > hi:
            return False
    return True


def _load_portfolio_bets_rows(portfolio_bets_path: Path) -> list[dict[str, str]]:
    if not portfolio_bets_path.exists():
        return []
    rows: list[dict[str, str]] = []
    with portfolio_bets_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})
    return rows


def _compute_hit_rate_and_payout(rows: list[dict[str, str]]) -> tuple[float, float]:
    if not rows:
        return 0.0, 0.0
    hits = 0
    payout_multipliers: list[float] = []
    for row in rows:
        bet_amount = float(row.get("bet_amount", 0.0) or 0.0)
        profit = float(row.get("profit", 0.0) or 0.0)
        is_hit = int(float(row.get("is_hit", 0) or 0))
        if is_hit == 1:
            hits += 1
        if profit > 0.0 and bet_amount > 0.0:
            payout_multipliers.append((bet_amount + profit) / bet_amount)
    hit_rate = hits / len(rows)
    avg_payout = sum(payout_multipliers) / len(payout_multipliers) if payout_multipliers else 0.0
    return hit_rate, avg_payout


def _build_auto_halt_history(rows: list[dict[str, str]], *, weekly_roi: float) -> AutoHaltHistory:
    bet_wins: list[bool] = []
    bet_rois: list[float] = []
    equity_curve: list[float] = [1.0]
    cumulative = 1.0
    for row in rows:
        bet_amount = float(row.get("bet_amount", 0.0) or 0.0)
        profit = float(row.get("profit", 0.0) or 0.0)
        if bet_amount <= 0.0:
            continue
        bet_wins.append(profit > 0.0)
        bet_rois.append(max(0.0, (bet_amount + profit) / bet_amount))
        cumulative += profit / max(bet_amount, 1.0)
        equity_curve.append(cumulative)
    return AutoHaltHistory(
        bet_wins=bet_wins,
        bet_rois=bet_rois,
        weekly_roi=weekly_roi,
        equity_curve=equity_curve,
    )


def _compute_loss_week_labels(rows: list[dict[str, str]]) -> dict[str, int]:
    total_profit = sum(float(row.get("profit", 0.0) or 0.0) for row in rows)
    if total_profit >= 0.0:
        return {}
    return {"SYSTEM_LOSS": 1}


def build_doctrine_alignment_block(
    *,
    portfolio_bets_path: Path,
    weekly_roi: float,
    doctrine_penalty_alpha: float = 0.0,
    params: PortfolioParams | None = None,
) -> DoctrineAlignmentBlock:
    """portfolio_bets.csv から doctrine_alignment ブロックを構築する."""
    rows = _load_portfolio_bets_rows(portfolio_bets_path)
    if not rows:
        return {
            "available": False,
            "reason": "portfolio_bets_not_found",
            "zone_share": {"A": 0.0, "B": 0.0, "C": 0.0},
            "zone_share_within_anchor": True,
            "signed_kl_distribution": _empty_signed_kl_distribution(),
            "school_classification": "unclassified",
            "hit_rate": 0.0,
            "avg_payout_multiplier": 0.0,
            "auto_halt_status": "active",
            "auto_halt_triggered": [],
            "doctrine_penalty_alpha": doctrine_penalty_alpha,
            "loss_week_labels": {},
        }

    tickets = pd.DataFrame(rows)
    for col in ("bet_amount", "profit", "is_hit", "popularity"):
        if col in tickets.columns:
            tickets[col] = pd.to_numeric(tickets[col], errors="coerce")

    zone_share = compute_zone_share(tickets) if "zone" in tickets.columns else {"A": 0.0, "B": 0.0, "C": 0.0}
    hit_rate, avg_payout = _compute_hit_rate_and_payout(rows)
    halt_history = _build_auto_halt_history(rows, weekly_roi=weekly_roi)
    halt_result = auto_halt_check(halt_history)

    return {
        "available": True,
        "reason": "ok" if "zone" in tickets.columns else "zone_column_missing",
        "zone_share": zone_share,
        "zone_share_within_anchor": zone_share_within_anchor(zone_share, params=params),
        "signed_kl_distribution": _empty_signed_kl_distribution(),
        "school_classification": classify_school(hit_rate=hit_rate, avg_payout_multiplier=avg_payout),
        "hit_rate": hit_rate,
        "avg_payout_multiplier": avg_payout,
        "auto_halt_status": halt_result.status,
        "auto_halt_triggered": list(halt_result.triggered),
        "doctrine_penalty_alpha": doctrine_penalty_alpha,
        "loss_week_labels": _compute_loss_week_labels(rows),
    }
