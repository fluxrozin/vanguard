"""doctrine_alignment 週次ブロックの単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.doctrine_alignment import (
    build_doctrine_alignment_block,
    classify_school,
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
