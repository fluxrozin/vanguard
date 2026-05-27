"""doctrine_alignment 週次ブロックの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.doctrine_alignment import (
    build_doctrine_alignment_block,
    classify_school,
    compute_hit_rate_context,
    compute_tactic_distinct_per_day_max,
    compute_tactic_switch_count,
    compute_tactic_switch_review_required,
    infer_dominant_pro_race_tactic,
    zone_share_within_anchor,
)


class TestClassifySchool:
    def test_mid_tier_hunter(self) -> None:
        assert classify_school(hit_rate=0.27, avg_payout_multiplier=5.4) == "mid-tier hunter"

    def test_favorite_backer(self) -> None:
        assert classify_school(hit_rate=0.45, avg_payout_multiplier=2.5) == "favorite_backer"


class TestZoneShareWithinAnchor:
    def test_within_default_anchor(self) -> None:
        share = {"A": 0.20, "B": 0.50, "C": 0.10}
        assert zone_share_within_anchor(share) is True

    def test_outside_default_anchor(self) -> None:
        share = {"A": 0.05, "B": 0.50, "C": 0.10}
        assert zone_share_within_anchor(share) is False


class TestHitRateContext:
    def test_normal_verdict(self) -> None:
        ctx = compute_hit_rate_context(0.23, "standard")
        assert ctx["verdict"] == "normal"
        assert ctx["tactic_baseline_key"] == "standard"

    def test_below_low_verdict(self) -> None:
        ctx = compute_hit_rate_context(0.10, "standard")
        assert ctx["verdict"] == "below_low"

    def test_above_high_verdict(self) -> None:
        ctx = compute_hit_rate_context(0.35, "standard")
        assert ctx["verdict"] == "above_high"

    def test_psychological_floor_two_week_breach(self) -> None:
        ctx = compute_hit_rate_context(0.12, "standard", previous_week_hit_rate=0.14)
        assert ctx["psychological_floor_breached"] is True

    def test_psychological_floor_single_week_not_breach(self) -> None:
        ctx = compute_hit_rate_context(0.12, "standard", previous_week_hit_rate=0.20)
        assert ctx["psychological_floor_breached"] is False


class TestTacticSwitchCount:
    def test_counts_race_to_race_switches(self) -> None:
        rows = [
            {
                "race_id": "r1",
                "race_date": "2026-06-01",
                "pro_race_tactic": "conservative",
                "bet_amount": "1000",
                "profit": "0",
                "is_hit": "0",
            },
            {
                "race_id": "r2",
                "race_date": "2026-06-01",
                "pro_race_tactic": "aggressive",
                "bet_amount": "1000",
                "profit": "0",
                "is_hit": "0",
            },
            {
                "race_id": "r3",
                "race_date": "2026-06-02",
                "pro_race_tactic": "aggressive",
                "bet_amount": "1000",
                "profit": "0",
                "is_hit": "0",
            },
        ]
        assert compute_tactic_switch_count(rows) == 1
        assert infer_dominant_pro_race_tactic(rows) == "aggressive"


class TestTacticSwitchReview:
    def test_review_required_when_three_tactics_same_day(self) -> None:
        rows = [
            {"race_id": "r1", "race_date": "2026-06-01", "pro_race_tactic": "conservative"},
            {"race_id": "r2", "race_date": "2026-06-01", "pro_race_tactic": "standard"},
            {"race_id": "r3", "race_date": "2026-06-01", "pro_race_tactic": "aggressive"},
        ]
        assert compute_tactic_distinct_per_day_max(rows) == 3
        assert compute_tactic_switch_review_required(rows) is True

    def test_review_not_required_for_two_tactics(self) -> None:
        rows = [
            {"race_id": "r1", "race_date": "2026-06-01", "pro_race_tactic": "conservative"},
            {"race_id": "r2", "race_date": "2026-06-01", "pro_race_tactic": "standard"},
        ]
        assert compute_tactic_switch_review_required(rows) is False


class TestBuildDoctrineAlignmentBlock:
    def test_from_portfolio_bets_csv(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "2026w20_portfolio_bets.csv"
        csv_path.write_text(
            "\n".join(
                [
                    "bet_amount,profit,is_hit,zone,popularity",
                    "1000,500,1,A,1",
                    "1000,-1000,0,B,5",
                    "1000,2000,1,C,10",
                ]
            ),
            encoding="utf-8",
        )
        block = build_doctrine_alignment_block(
            portfolio_bets_path=csv_path,
            weekly_roi=1.05,
            doctrine_penalty_alpha=0.0,
        )
        assert block["available"] is True
        assert block["zone_share"]["A"] == pytest.approx(1 / 3)
        assert block["auto_halt_status"] in {"active", "warn", "halt"}
        assert block["school_classification"] != ""
        assert block["hit_rate_context"]["verdict"] in {"normal", "above_high", "below_low"}
        assert block["tactic_switch_count"] == 0
