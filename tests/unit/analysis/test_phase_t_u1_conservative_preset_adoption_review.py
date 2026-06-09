"""Phase T U1 採用候補レビューの単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import (
    ADOPTION_DECISION,
    PRIMARY_VARIANT_ID,
    monthly_breakdown,
    race_block_bootstrap_roi,
    stability_summary,
)


def test_adoption_decision_reflects_v1_adoption() -> None:
    """保守 v1 (min_odds_wide=3.0) が監視付き採用済みであること."""
    assert ADOPTION_DECISION["primary_candidate"] == "min_odds_wide_3_0"
    assert ADOPTION_DECISION["decision"] == "adopt_with_warning"
    assert ADOPTION_DECISION["status"] == "adopted_v1"
    assert ADOPTION_DECISION["code_applied_at"] == "2026-06-10"


def test_primary_variant_id_matches_3_0() -> None:
    assert PRIMARY_VARIANT_ID == "a_min_odds_wide_3_0"


def test_monthly_breakdown_aggregates_profit() -> None:
    tickets = pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3"],
            "race_date": ["2025-01-05", "2025-01-12", "2025-02-01"],
            "bet_amount": [100, 100, 100],
            "profit": [50, -30, 20],
            "is_hit": [1, 0, 1],
        }
    )
    rows = monthly_breakdown(tickets)
    assert len(rows) == 2
    jan = next(r for r in rows if r["month"] == "2025-01")
    assert jan["n_bets"] == 2
    assert jan["total_profit_jpy"] == 20


def test_race_block_bootstrap_roi_returns_ci() -> None:
    tickets = pd.DataFrame(
        {
            "race_id": [f"r{i}" for i in range(20)],
            "bet_amount": [100] * 20,
            "profit": [10 if i % 2 == 0 else -5 for i in range(20)],
        }
    )
    result = race_block_bootstrap_roi(tickets, n_bootstrap=500, random_seed=1)
    assert result["available"] is True
    assert result["ci_95_low"] is not None
    assert result["ci_95_high"] is not None


def test_stability_summary_flags_concentration() -> None:
    monthly: list[dict[str, object]] = [
        {"month": "2025-01", "total_profit_jpy": 900, "roi": 1.2},
        {"month": "2025-02", "total_profit_jpy": 100, "roi": 1.05},
    ]
    stab = stability_summary(monthly, total_profit=1000)
    assert stab["available"] is True
    assert stab["concentration_warning"] is True
