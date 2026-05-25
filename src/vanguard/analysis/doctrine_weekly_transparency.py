"""P12 NO_BET 透明化・三段トリアージ集計 (Plan §5.12)."""

from __future__ import annotations

from typing import TypedDict

from vanguard.analysis.race_type import classify_race_type


class NoBetBreakdown(TypedDict):
    ev_insufficient_count: int
    milp_infeasible_count: int
    decision_score_below_count: int
    race_type_skip_count: int
    total_no_bet: int
    total_races: int
    no_bet_rate: float


class TriageBreakdown(TypedDict):
    engagement_zone_races: int
    monitoring_zone_races: int
    exclusion_zone_races: int


_EV_REASONS = frozenset(
    {
        "min_race_ev",
        "min_confidence_gap",
        "insufficient_runners",
        "skip_if_odds_drop_gt",
        "skip_if_volatility_gt",
        "skip_if_feature_missing_rate_gt",
    }
)
_MILP_REASONS = frozenset(
    {
        "allocation_zero",
        "no_candidate",
        "pair_unavailable",
        "max_bet_per_day",
        "grade_special_max_bet_per_day",
    }
)


def _parse_no_bet_reason_codes(raw_reason: str) -> list[str]:
    codes: list[str] = []
    for token in raw_reason.split("|"):
        part = token.strip()
        if not part:
            continue
        if ":" in part:
            _, reason_code = part.split(":", 1)
            codes.append(reason_code.strip())
        else:
            codes.append(part)
    return codes


def _triage_scope_from_row(row: dict[str, str]) -> str:
    meta: dict[str, object] = {
        "track_type": int(row.get("track_type", "1") or "1"),
        "jra_track": row.get("jra_track", "true"),
        "grade_cd": row.get("grade_cd", ""),
        "n_horses": int(row.get("n_horses", "14") or "14"),
    }
    race_type = classify_race_type(meta)
    if race_type == "SKIP":
        return "exclusion"
    if race_type == "CONDITIONAL":
        return "monitoring"
    return "engagement"


def build_no_bet_breakdown(rows: list[dict[str, str]]) -> NoBetBreakdown:
    """race_decision 行から NO_BET 三発火源内訳を構築する."""
    total = len(rows)
    ev_count = milp_count = decision_count = race_type_count = 0
    no_bet_total = 0
    for row in rows:
        if row.get("decision", "").strip().upper() != "NO_BET":
            continue
        no_bet_total += 1
        codes = _parse_no_bet_reason_codes(row.get("no_bet_reason", ""))
        if "race_type_skip" in codes:
            race_type_count += 1
        if "decision_score_below_threshold" in codes:
            decision_count += 1
        if any(c in _EV_REASONS for c in codes):
            ev_count += 1
        if any(c in _MILP_REASONS for c in codes):
            milp_count += 1
    rate = float(no_bet_total / total) if total > 0 else 0.0
    return {
        "ev_insufficient_count": ev_count,
        "milp_infeasible_count": milp_count,
        "decision_score_below_count": decision_count,
        "race_type_skip_count": race_type_count,
        "total_no_bet": no_bet_total,
        "total_races": total,
        "no_bet_rate": rate,
    }


def build_triage_breakdown(rows: list[dict[str, str]]) -> TriageBreakdown:
    """race_decision 行から三段スコープ件数を構築する."""
    engagement = monitoring = exclusion = 0
    for row in rows:
        scope = _triage_scope_from_row(row)
        if scope == "exclusion":
            exclusion += 1
        elif scope == "monitoring":
            monitoring += 1
        else:
            engagement += 1
    return {
        "engagement_zone_races": engagement,
        "monitoring_zone_races": monitoring,
        "exclusion_zone_races": exclusion,
    }
