"""Phase T U4 プリセットヘルパーのユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_u4_preset_helpers import exclude_wide_tickets, wide_ticket_summary
from vanguard.analysis.phase_t_u4_standard_wide_exclude_ab import evaluate_wide_exclude_ab


def test_exclude_wide_tickets_removes_wide_rows() -> None:
    """ワイド券種行のみ除外される."""
    purchased = pd.DataFrame(
        [
            {"bet_type": "win", "profit": 100},
            {"bet_type": "wide", "profit": -50},
        ]
    )
    filtered = exclude_wide_tickets(purchased)
    assert len(filtered) == 1
    assert str(filtered.iloc[0]["bet_type"]) == "win"


def test_wide_ticket_summary_counts_profit() -> None:
    """ワイド損益サマリが集計される."""
    purchased = pd.DataFrame(
        [
            {"bet_type": "wide", "profit": -100, "is_hit": 0},
            {"bet_type": "wide", "profit": -50, "is_hit": 0},
        ]
    )
    summary = wide_ticket_summary(purchased)
    assert summary["n_bets"] == 2
    assert summary["total_profit_jpy"] == -150


def test_evaluate_wide_exclude_ab_adopts_when_wide_loses() -> None:
    """ワイドが損失かつ除外で改善する場合は採用される."""
    decision = evaluate_wide_exclude_ab(
        baseline_metrics={"roi_pct": 100.0, "total_profit_jpy": 1000},
        variant_metrics={"roi_pct": 101.0, "total_profit_jpy": 1100},
        wide_summary={"n_bets": 3, "total_profit_jpy": -100, "hit_count": 0},
    )
    assert decision["adopt_wide_exclude"] is True
