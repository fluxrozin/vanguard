"""performance_dashboard_perf4 のユニットテスト."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import pytest

from vanguard.analysis.performance_dashboard_perf4 import (
    compute_conditional_slices,
    compute_forward_ops_charts,
    compute_model_metrics_from_oof,
    compute_risk_summary,
    resolve_strong_condition_label,
)


def _write_oof(path: Path, rows: list[dict[str, float | int]]) -> None:
    fieldnames = ["pred_proba", "target_win", "target_show", "odds", "popularity"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_compute_model_metrics_from_oof_two_windows(tmp_path: Path) -> None:
    path_2023 = tmp_path / "oof_predictions_2023_2024.csv"
    path_2024 = tmp_path / "oof_predictions_2024_2025.csv"
    base_rows = [
        {"pred_proba": 0.7, "target_win": 1, "target_show": 1, "odds": 3.0, "popularity": 1},
        {"pred_proba": 0.3, "target_win": 0, "target_show": 1, "odds": 8.0, "popularity": 3},
        {"pred_proba": 0.6, "target_win": 1, "target_show": 1, "odds": 4.0, "popularity": 2},
        {"pred_proba": 0.2, "target_win": 0, "target_show": 0, "odds": 15.0, "popularity": 5},
    ]
    _write_oof(path_2023, base_rows)
    _write_oof(path_2024, base_rows)

    result = compute_model_metrics_from_oof(oof_paths=(path_2023, path_2024))

    assert result["available"] is True
    assert len(result["windows"]) == 2
    assert result["aggregate"]["n_rows"] == 8
    assert result["aggregate"]["win_auc"] is not None
    assert isinstance(result["interpretation"], str)


def test_compute_model_metrics_missing_oof() -> None:
    result = compute_model_metrics_from_oof(oof_paths=(Path("missing_oof.csv"),))
    assert result["available"] is False
    assert result["reason"] == "oof_predictions_not_found"


def test_compute_conditional_slices_groups_by_dimension() -> None:
    tickets = pd.DataFrame(
        [
            {
                "bet_type": "win",
                "zone": "A",
                "odds_raw": 4.0,
                "bet_amount": 1000,
                "payout": 2000,
                "is_hit": 1,
            },
            {
                "bet_type": "win",
                "zone": "A",
                "odds_raw": 4.0,
                "bet_amount": 1000,
                "payout": 0,
                "is_hit": 0,
            },
            {
                "bet_type": "place",
                "zone": "B",
                "odds_raw": 12.0,
                "bet_amount": 1000,
                "payout": 1500,
                "is_hit": 1,
            },
        ]
    )
    result = compute_conditional_slices(tickets)
    assert result["available"] is True
    dimensions = {row["dimension"] for row in result["rows"]}
    assert "odds_band" in dimensions
    assert "zone" in dimensions
    assert "bet_type" in dimensions


def test_compute_conditional_slices_venue_distance() -> None:
    tickets = pd.DataFrame(
        [
            {
                "race_id": "2023051405010101",
                "bet_type": "win",
                "odds_raw": 4.0,
                "bet_amount": 1000,
                "payout": 2000,
                "is_hit": 1,
            },
            {
                "race_id": "2023051405010101",
                "bet_type": "win",
                "odds_raw": 4.0,
                "bet_amount": 1000,
                "payout": 0,
                "is_hit": 0,
            },
        ]
    )
    race_meta = pd.DataFrame(
        [{"race_id": "2023051405010101", "course_cd": "05", "distance": 1600}],
    )
    result = compute_conditional_slices(tickets, race_meta=race_meta)
    venue_rows = [row for row in result["rows"] if row["dimension"] == "venue_distance"]
    assert len(venue_rows) == 1
    assert venue_rows[0]["bucket"] == "東京 1600m"

    venue_only = [row for row in result["rows"] if row["dimension"] == "venue"]
    assert len(venue_only) == 1
    assert venue_only[0]["bucket"] == "東京"

    distance_band = [row for row in result["rows"] if row["dimension"] == "distance_band"]
    assert len(distance_band) == 1
    assert distance_band[0]["bucket"] == "1000m台"


def test_assign_distance_band_categories() -> None:
    from vanguard.analysis.performance_dashboard_perf4 import _assign_distance_band

    assert _assign_distance_band(1200) == "1000m台"
    assert _assign_distance_band(1999) == "1000m台"
    assert _assign_distance_band(2000) == "2000m台"
    assert _assign_distance_band(2999) == "2000m台"
    assert _assign_distance_band(3000) == "3000m以上"
    assert _assign_distance_band(3200) == "3000m以上"
    assert _assign_distance_band(999) == "不明"


def test_resolve_strong_condition_label_requires_sufficient_sample() -> None:
    rows = [
        {
            "dimension": "zone",
            "bucket": "A",
            "n_bets": 10,
            "roi": 1.2,
            "hit_rate": 0.4,
            "sufficient_sample": False,
        },
        {
            "dimension": "bet_type",
            "bucket": "win",
            "n_bets": 50,
            "roi": 1.05,
            "hit_rate": 0.2,
            "sufficient_sample": True,
        },
    ]
    label = resolve_strong_condition_label(rows)
    assert label is not None
    assert "券種" in label
    assert "1.05" not in label


def test_resolve_strong_condition_label_none_when_roi_low() -> None:
    rows = [
        {
            "dimension": "zone",
            "bucket": "A",
            "n_bets": 50,
            "roi": 0.80,
            "hit_rate": 0.1,
            "sufficient_sample": True,
        },
    ]
    assert resolve_strong_condition_label(rows) is None


def test_compute_risk_summary_losing_streak() -> None:
    tickets = pd.DataFrame(
        [
            {"race_date": pd.Timestamp("2026-01-01"), "profit": -100, "payout": 0},
            {"race_date": pd.Timestamp("2026-01-02"), "profit": -200, "payout": 0},
            {"race_date": pd.Timestamp("2026-01-03"), "profit": 500, "payout": 500},
            {"race_date": pd.Timestamp("2026-01-04"), "profit": -50, "payout": 0},
            {"race_date": pd.Timestamp("2026-01-05"), "profit": -50, "payout": 0},
        ]
    )
    result = compute_risk_summary(tickets)
    assert result["available"] is True
    assert result["max_losing_streak_days"] == 2


def test_compute_forward_ops_charts_series() -> None:
    tickets = pd.DataFrame(
        [
            {"race_date": pd.Timestamp("2026-01-01"), "profit": 100},
            {"race_date": pd.Timestamp("2026-01-02"), "profit": -50},
            {"race_date": pd.Timestamp("2026-02-01"), "profit": 200},
        ]
    )
    result = compute_forward_ops_charts(tickets)
    assert result["available"] is True
    assert len(result["cumulative_equity"]) == 3
    assert result["cumulative_equity"][-1]["cumulative_profit"] == pytest.approx(250)
    assert len(result["monthly_profit"]) == 2
