"""P12 週次透明化ブロックの単体テスト."""

from __future__ import annotations

from vanguard.analysis.doctrine_weekly_transparency import build_no_bet_breakdown, build_triage_breakdown


def test_no_bet_breakdown_counts_sources() -> None:
    rows = [
        {"decision": "NO_BET", "no_bet_reason": "win:min_race_ev", "grade_cd": "H"},
        {"decision": "NO_BET", "no_bet_reason": "quinella:allocation_zero", "grade_cd": "A"},
        {"decision": "BET", "no_bet_reason": "", "grade_cd": "A"},
        {
            "decision": "NO_BET",
            "no_bet_reason": "win:decision_score_below_threshold",
            "grade_cd": "L",
        },
    ]
    block = build_no_bet_breakdown(rows)
    assert block["total_races"] == 4
    assert block["total_no_bet"] == 3
    assert block["ev_insufficient_count"] == 1
    assert block["milp_infeasible_count"] == 1
    assert block["decision_score_below_count"] == 1


def test_triage_breakdown_scopes() -> None:
    rows = [
        {"decision": "BET", "grade_cd": "A", "n_horses": "14"},
        {"decision": "NO_BET", "grade_cd": "L", "n_horses": "16"},
        {"decision": "NO_BET", "grade_cd": "A", "n_horses": "14", "track_type": "2"},
    ]
    triage = build_triage_breakdown(rows)
    assert triage["engagement_zone_races"] == 1
    assert triage["monitoring_zone_races"] == 1
    assert triage["exclusion_zone_races"] == 1
