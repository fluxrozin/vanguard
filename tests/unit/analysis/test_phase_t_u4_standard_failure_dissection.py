"""Phase T U4 標準失敗解剖のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.object_coercion import as_int
from vanguard.analysis.phase_t_u4_standard_failure_dissection import (
    analyze_failure_slice,
    build_failure_hypotheses,
    render_failure_dissection_markdown,
)


def _sample_tickets() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3", "r4"],
            "race_date": ["2025-10-05", "2025-11-10", "2026-01-15", "2026-02-20"],
            "bet_type": ["wide", "win", "wide", "win"],
            "bet_amount": [3000, 3000, 3000, 3000],
            "profit": [-3000, 6000, -3000, -3000],
            "payout": [0, 9000, 0, 0],
            "is_hit": [0, 1, 0, 0],
            "ev_band": ["1.00-1.10", "1.10-1.25", "1.00-1.10", "0.80-1.00"],
            "odds_band": ["3.0-5.0", "5.0-10.0", "3.0-5.0", "2.0-3.0"],
        }
    )


def test_analyze_failure_slice_q4_wide_loss() -> None:
    purchased = _sample_tickets()
    skipped = purchased.iloc[0:0].copy()
    slice_def = {
        "slice_id": "q_2025_q4",
        "label": "2025年Q4",
        "start": "2025-10-01",
        "end": "2025-12-31",
        "kind": "quarter",
    }
    result = analyze_failure_slice(purchased, skipped, slice_def, oof_race_count=100)
    summary = result["summary"]
    assert summary["n_bets"] == 2
    wide_rows = [r for r in result["by_bet_type"] if r["bet_type"] == "wide"]
    assert wide_rows
    assert as_int(wide_rows[0]["total_profit"]) < 0


def test_build_failure_hypotheses_and_markdown() -> None:
    purchased = _sample_tickets()
    skipped = purchased.iloc[0:0].copy()
    slices = [
        analyze_failure_slice(
            purchased,
            skipped,
            {
                "slice_id": "q_2025_q4",
                "label": "2025年Q4",
                "start": "2025-10-01",
                "end": "2025-12-31",
                "kind": "quarter",
            },
            oof_race_count=100,
        ),
        analyze_failure_slice(
            purchased,
            skipped,
            {
                "slice_id": "jan_feb_2026",
                "label": "2026年1〜2月",
                "start": "2026-01-01",
                "end": "2026-02-28",
                "kind": "month_pair",
            },
            oof_race_count=100,
        ),
    ]
    hypotheses = build_failure_hypotheses(slices)
    assert hypotheses
    md = render_failure_dissection_markdown(
        {
            "status": "dissection_complete",
            "generated_at": "2026-06-10T00:00:00+00:00",
            "design_window": {"start": "2025-01-01", "end": "2026-02-28", "race_count": "100"},
            "params_toml": "configs/test.toml",
            "slices": slices,
            "hypotheses": hypotheses,
        }
    )
    assert "標準プリセット失敗解剖" in md
    assert "券種別" in md
