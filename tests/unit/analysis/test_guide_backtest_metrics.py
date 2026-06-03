"""guide_backtest_metrics のユニットテスト."""

from __future__ import annotations

from typing import cast

import pandas as pd

from vanguard.analysis.guide_backtest_metrics import (
    build_equity_curve_jpy,
    compute_advanced_risk_metrics,
    compute_rolling_roi_metrics,
    compute_sortino_ratio,
    render_equity_curve_svg,
    summarize_skip_reason_roi,
)


def test_compute_sortino_ratio_positive_mean() -> None:
    returns = pd.Series([0.1, 0.2, -0.05, 0.15])
    assert compute_sortino_ratio(returns) > 0.0


def test_summarize_skip_reason_roi_groups() -> None:
    df = pd.DataFrame(
        {
            "skip_reason": ["期待値不足", "期待値不足", "選抜未採用"],
            "bet_amount": [100, 100, 200],
            "payout": [0, 150, 0],
            "profit": [-100, 50, -200],
            "is_hit": [0, 1, 0],
        }
    )
    rows = summarize_skip_reason_roi(df)
    assert len(rows) == 2
    labels = {str(r["skip_reason"]) for r in rows}
    assert labels == {"期待値不足", "選抜未採用"}


def test_equity_curve_and_svg() -> None:
    tickets = pd.DataFrame(
        {
            "race_date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "race_id": ["r1", "r2"],
            "bet_amount": [1000, 1000],
            "profit": [500, -200],
        }
    )
    curve = build_equity_curve_jpy(tickets, initial_capital=100_000.0)
    assert curve["available"] is True
    points = curve["points"]
    assert isinstance(points, list)
    assert len(points) == 2
    svg = render_equity_curve_svg(cast("list[dict[str, object]]", points))
    assert "<svg" in svg
    assert "polyline" in svg


def test_advanced_risk_and_rolling() -> None:
    tickets = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2"],
            "race_date": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "bet_amount": [100, 100, 200],
            "profit": [50, -50, 100],
        }
    )
    risk = compute_advanced_risk_metrics(tickets, total_profit=100, max_drawdown_ratio=-0.1)
    assert risk["available"] is True
    assert isinstance(risk["sortino_ratio"], float)
    rolling = compute_rolling_roi_metrics(tickets)
    assert rolling["available"] is True
