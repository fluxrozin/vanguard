"""Doctrine Integration 週次監視ブロック (Plan §5.13)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import TypedDict

import pandas as pd

from vanguard.analysis.auto_halt import auto_halt_check, build_auto_halt_history_from_bet_rows
from vanguard.analysis.portfolio_simulator import PortfolioParams, compute_zone_share


class SignedKlDistribution(TypedDict):
    cell_a_plus_count: int
    cell_a_minus_skip_count: int
    cell_b_plus_buy_count: int
    cell_b_minus_fade_count: int
    cell_c_plus_dream_count: int
    cell_c_minus_spurious_count: int


class ExpectedHitRateRange(TypedDict):
    low: float
    high: float


class TacticHitRateBaseline(TypedDict):
    expected_range: ExpectedHitRateRange
    backtest_mean: float


class HitRateContext(TypedDict):
    current: float
    expected_range: ExpectedHitRateRange
    backtest_mean: float
    verdict: str
    tactic_baseline_key: str
    psychological_floor: float
    psychological_floor_breached: bool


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
    hit_rate_context: HitRateContext
    tactic_switch_count: int
    tactic_switch_review_required: bool
    tactic_distinct_per_day_max: int


PSYCHOLOGICAL_HIT_RATE_FLOOR = 0.15

# walk-forward Q1/Q3 初期値. 正本: docs/spec/methodology-and-metrics.md §3.5
DEFAULT_TACTIC_HIT_RATE_BASELINES: dict[str, TacticHitRateBaseline] = {
    "standard": {
        "expected_range": {"low": 0.18, "high": 0.28},
        "backtest_mean": 0.23,
    },
    "conservative": {
        "expected_range": {"low": 0.22, "high": 0.32},
        "backtest_mean": 0.27,
    },
    "diversify": {
        "expected_range": {"low": 0.16, "high": 0.26},
        "backtest_mean": 0.21,
    },
    "aggressive": {
        "expected_range": {"low": 0.12, "high": 0.22},
        "backtest_mean": 0.17,
    },
}


def compute_signed_kl_distribution(
    tickets: pd.DataFrame,
    *,
    theta_high: float = 0.10,
) -> SignedKlDistribution:
    """ticket 行の zone / signed_kl から 6 マス集計を返す (Plan §5.3)."""
    empty = _empty_signed_kl_distribution()
    if tickets.empty or "zone" not in tickets.columns or "signed_kl" not in tickets.columns:
        return empty
    work = tickets.copy()
    work["zone"] = work["zone"].astype(str)
    work["signed_kl"] = pd.to_numeric(work["signed_kl"], errors="coerce").fillna(0.0)
    a_plus = a_minus = b_plus = b_minus = c_plus = c_minus = 0
    for zone in ("A", "B", "C"):
        zdf = work[work["zone"] == zone]
        if zdf.empty:
            continue
        for skl in zdf["signed_kl"]:
            skl_f = float(skl)
            if zone == "A":
                if skl_f >= 0:
                    a_plus += 1
                else:
                    a_minus += 1
            elif zone == "B":
                if skl_f >= 0:
                    b_plus += 1
                else:
                    b_minus += 1
            elif skl_f >= theta_high:
                c_plus += 1
            else:
                c_minus += 1
    return {
        "cell_a_plus_count": a_plus,
        "cell_a_minus_skip_count": a_minus,
        "cell_b_plus_buy_count": b_plus,
        "cell_b_minus_fade_count": b_minus,
        "cell_c_plus_dream_count": c_plus,
        "cell_c_minus_spurious_count": c_minus,
    }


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


def _compute_loss_week_labels(rows: list[dict[str, str]]) -> dict[str, int]:
    total_profit = sum(float(row.get("profit", 0.0) or 0.0) for row in rows)
    if total_profit >= 0.0:
        return {}
    return {"SYSTEM_LOSS": 1}


def _normalize_pro_race_tactic(raw: str) -> str:
    tactic = raw.strip().lower()
    if tactic in {"", "null", "none"}:
        return "standard"
    if tactic == "gamble":
        return "focus"
    return tactic


def infer_dominant_pro_race_tactic(rows: list[dict[str, str]]) -> str:
    """週内の pro_race_tactic 最頻値を返す。列欠落時は standard."""
    if not rows or "pro_race_tactic" not in rows[0]:
        return "standard"
    race_tactics: dict[tuple[str, str], str] = {}
    for row in rows:
        race_id = row.get("race_id", "").strip()
        if not race_id:
            continue
        race_date = row.get("race_date", "").strip()
        race_tactics[(race_date, race_id)] = _normalize_pro_race_tactic(row.get("pro_race_tactic", ""))
    if not race_tactics:
        return "standard"
    counts: dict[str, int] = {}
    for tactic in race_tactics.values():
        counts[tactic] = counts.get(tactic, 0) + 1
    return max(counts, key=lambda key: counts[key])


def compute_tactic_switch_count(rows: list[dict[str, str]]) -> int:
    """レース順の pro_race_tactic 切替回数. Plan §10 #21-C 監視."""
    if not rows or "pro_race_tactic" not in rows[0]:
        return 0
    race_tactics: dict[tuple[str, str], str] = {}
    for row in rows:
        race_id = row.get("race_id", "").strip()
        if not race_id:
            continue
        race_date = row.get("race_date", "").strip()
        race_tactics[(race_date, race_id)] = _normalize_pro_race_tactic(row.get("pro_race_tactic", ""))
    ordered = sorted(race_tactics.items(), key=lambda item: (item[0][0], item[0][1]))
    if len(ordered) <= 1:
        return 0
    switches = 0
    prev_tactic = ordered[0][1]
    for _, tactic in ordered[1:]:
        if tactic != prev_tactic:
            switches += 1
        prev_tactic = tactic
    return switches


def compute_tactic_distinct_per_day_max(rows: list[dict[str, str]]) -> int:
    """同一日の distinct pro_race_tactic 数の最大値 (Plan §10 #21 案 C)."""
    if not rows or "pro_race_tactic" not in rows[0]:
        return 0
    by_date: dict[str, set[str]] = {}
    for row in rows:
        race_id = row.get("race_id", "").strip()
        if not race_id:
            continue
        race_date = row.get("race_date", "").strip()
        tactic = _normalize_pro_race_tactic(row.get("pro_race_tactic", ""))
        by_date.setdefault(race_date, set()).add(tactic)
    if not by_date:
        return 0
    return max(len(tactics) for tactics in by_date.values())


def compute_tactic_switch_review_required(
    rows: list[dict[str, str]],
    *,
    min_distinct_per_day: int = 3,
) -> bool:
    """同一日に ``min_distinct_per_day`` 種以上の tactic があれば四半期合議レビュー対象."""
    return compute_tactic_distinct_per_day_max(rows) >= min_distinct_per_day


def compute_hit_rate_context(
    hit_rate: float,
    tactic_key: str,
    baseline_table: dict[str, TacticHitRateBaseline] | None = None,
    *,
    psychological_floor: float = PSYCHOLOGICAL_HIT_RATE_FLOOR,
    previous_week_hit_rate: float | None = None,
) -> HitRateContext:
    """Plan §5.13.4: 的中率を戦術別期待レンジと併記する. 監視のみ・配分自動変更なし."""
    table = baseline_table or DEFAULT_TACTIC_HIT_RATE_BASELINES
    baseline_key = tactic_key if tactic_key in table else "standard"
    baseline = table[baseline_key]
    low = baseline["expected_range"]["low"]
    high = baseline["expected_range"]["high"]
    if hit_rate > high:
        verdict = "above_high"
    elif hit_rate < low:
        verdict = "below_low"
    else:
        verdict = "normal"
    below_floor_this_week = hit_rate < psychological_floor
    below_floor_prev = previous_week_hit_rate is not None and previous_week_hit_rate < psychological_floor
    return {
        "current": hit_rate,
        "expected_range": {"low": low, "high": high},
        "backtest_mean": baseline["backtest_mean"],
        "verdict": verdict,
        "tactic_baseline_key": baseline_key,
        "psychological_floor": psychological_floor,
        "psychological_floor_breached": below_floor_this_week and below_floor_prev,
    }


def _empty_doctrine_alignment_block(
    *,
    reason: str,
    doctrine_penalty_alpha: float,
) -> DoctrineAlignmentBlock:
    hit_rate_context = compute_hit_rate_context(0.0, "standard")
    return {
        "available": False,
        "reason": reason,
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
        "hit_rate_context": hit_rate_context,
        "tactic_switch_count": 0,
        "tactic_switch_review_required": False,
        "tactic_distinct_per_day_max": 0,
    }


def build_doctrine_alignment_block(
    *,
    portfolio_bets_path: Path,
    weekly_roi: float,
    doctrine_penalty_alpha: float = 0.0,
    params: PortfolioParams | None = None,
    portfolio_bets_rows: list[dict[str, str]] | None = None,
    previous_week_hit_rate: float | None = None,
) -> DoctrineAlignmentBlock:
    """portfolio_bets.csv から doctrine_alignment ブロックを構築する."""
    rows = _load_portfolio_bets_rows(portfolio_bets_path) if portfolio_bets_rows is None else portfolio_bets_rows
    if not rows:
        return _empty_doctrine_alignment_block(
            reason="portfolio_bets_not_found",
            doctrine_penalty_alpha=doctrine_penalty_alpha,
        )

    tickets = pd.DataFrame(rows)
    for col in ("bet_amount", "profit", "is_hit", "popularity"):
        if col in tickets.columns:
            tickets[col] = pd.to_numeric(tickets[col], errors="coerce")

    zone_share = compute_zone_share(tickets) if "zone" in tickets.columns else {"A": 0.0, "B": 0.0, "C": 0.0}
    skl_dist = (
        compute_signed_kl_distribution(tickets, theta_high=(params.kl_theta_high if params else 0.10))
        if params is not None
        else compute_signed_kl_distribution(tickets)
    )
    hit_rate, avg_payout = _compute_hit_rate_and_payout(rows)
    halt_history = build_auto_halt_history_from_bet_rows(rows, weekly_roi=weekly_roi)
    halt_result = auto_halt_check(halt_history)
    dominant_tactic = infer_dominant_pro_race_tactic(rows)
    hit_rate_context = compute_hit_rate_context(
        hit_rate,
        dominant_tactic,
        previous_week_hit_rate=previous_week_hit_rate,
    )

    return {
        "available": True,
        "reason": "ok" if "zone" in tickets.columns else "zone_column_missing",
        "zone_share": zone_share,
        "zone_share_within_anchor": zone_share_within_anchor(zone_share, params=params),
        "signed_kl_distribution": skl_dist,
        "school_classification": classify_school(hit_rate=hit_rate, avg_payout_multiplier=avg_payout),
        "hit_rate": hit_rate,
        "avg_payout_multiplier": avg_payout,
        "auto_halt_status": halt_result.status,
        "auto_halt_triggered": list(halt_result.triggered),
        "doctrine_penalty_alpha": doctrine_penalty_alpha,
        "loss_week_labels": _compute_loss_week_labels(rows),
        "hit_rate_context": hit_rate_context,
        "tactic_switch_count": compute_tactic_switch_count(rows),
        "tactic_switch_review_required": compute_tactic_switch_review_required(rows),
        "tactic_distinct_per_day_max": compute_tactic_distinct_per_day_max(rows),
    }
