"""stage1_deploy_q3_condition_analysis の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    _aggregate_purchased_slice,
    _filter_purchased_by_dates,
    analyze_quarter_condition_tables,
)


def _sample_purchased() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for date, ev, odds, bt, hit in [
        ("2025-07-10", "1.25以上", "5.0〜10", "win", 0),
        ("2025-08-15", "1.25以上", "5.0〜10", "win", 0),
        ("2025-04-01", "1.25以上", "10〜20", "win", 1),
    ]:
        rows.append(
            {
                "race_id": f"r_{date}",
                "race_date": date,
                "bet_amount": 100,
                "profit": 500 if hit else -100,
                "is_hit": hit,
                "ev_band": ev,
                "odds_band": odds,
                "bet_type": bt,
            }
        )
    return pd.DataFrame(rows)


class TestQ3ConditionAnalysis:
    """集計ヘルパのテスト."""

    def test_filter_by_dates(self) -> None:
        """Q3 フィルタが機能すること."""
        df = _sample_purchased()
        q3 = _filter_purchased_by_dates(df, start="2025-07-01", end="2025-09-30")
        assert len(q3) == 2

    def test_quarter_tables(self) -> None:
        """四半期テーブルが生成されること."""
        tables = analyze_quarter_condition_tables(_sample_purchased())
        assert len(tables) == 4
        q3 = next(t for t in tables if t["slice_id"] == "q_2025_q3")
        assert q3["summary"]["n_bets"] == 2

    def test_aggregate_roi(self) -> None:
        """回収率計算が正しいこと."""
        df = _sample_purchased().iloc[:1]
        summary = _aggregate_purchased_slice(df)
        assert summary["recovery_rate_pct"] == 0.0
