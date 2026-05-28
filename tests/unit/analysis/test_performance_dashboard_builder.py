"""performance_dashboard_builder のユニットテスト."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from vanguard.analysis.performance_dashboard_builder import build_performance_dashboard


def _write_portfolio_bets(path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "race_id",
        "race_date",
        "horse_number",
        "bet_type",
        "bet_amount",
        "payout",
        "profit",
        "is_hit",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_predictions(path: Path, rows: list[dict[str, str | int | float]]) -> None:
    fieldnames = ["race_id", "horse_number", "pred_rank", "odds_rank", "target_win"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_build_performance_dashboard_aggregates_forward_ops(tmp_path: Path) -> None:
    """CG1 週の portfolio / predictions から集約 JSON を生成する."""
    base = tmp_path / "mvp_weekly"
    base.mkdir()

    portfolio_path = base / "2026w01_portfolio_bets.csv"
    predictions_path = base / "2026w01_predictions_meta_week.csv"
    _write_portfolio_bets(
        portfolio_path,
        [
            {
                "race_id": "r1",
                "race_date": "2026-01-04",
                "horse_number": "1",
                "bet_type": "win",
                "bet_amount": "1000",
                "payout": "2000",
                "profit": "1000",
                "is_hit": "1",
            },
            {
                "race_id": "r2",
                "race_date": "2026-01-05",
                "horse_number": "2",
                "bet_type": "win",
                "bet_amount": "1000",
                "payout": "0",
                "profit": "-1000",
                "is_hit": "0",
            },
        ],
    )
    _write_predictions(
        predictions_path,
        [
            {"race_id": "r1", "horse_number": 1, "pred_rank": 1, "odds_rank": 2, "target_win": 1},
            {"race_id": "r1", "horse_number": 2, "pred_rank": 2, "odds_rank": 1, "target_win": 0},
            {"race_id": "r2", "horse_number": 1, "pred_rank": 1, "odds_rank": 1, "target_win": 0},
            {"race_id": "r2", "horse_number": 2, "pred_rank": 2, "odds_rank": 2, "target_win": 1},
        ],
    )

    progress = {
        "entries": [
            {
                "week_label": "2026w01",
                "count_for_cg1": True,
                "traceability": {
                    "data_range": {
                        "predictions_path": str(predictions_path),
                    }
                },
                "realized_pnl_decomposition": {
                    "portfolio_bets_path": str(portfolio_path),
                },
            }
        ]
    }
    (base / "progress.json").write_text(json.dumps(progress), encoding="utf-8")

    output_path = tmp_path / "performance_dashboard.json"
    document = build_performance_dashboard(mvp_weekly_base=base, output_path=output_path)

    assert output_path.exists()
    assert document["data_kind"] == "forward_ops"
    assert document["validation_period"]["n_bets"] == 2
    assert document["validation_period"]["n_races"] == 2
    production = document["presets"][0]
    assert production["key"] == "production"
    assert production["available"] is True
    assert production["roi"] == pytest.approx(1.0)
    assert document["metrics_by_bet_type"]["win"]["n_bets"] == 2
    assert document["rank_by_model"]["available"] is True
    assert document["baseline_comparison"]["available"] is True
    pro_summary = document["pro_summary"]
    assert pro_summary["available"] is True
    assert pro_summary["overall_verdict"] in {
        "continue",
        "caution",
        "review",
        "insufficient_data",
    }
    assert isinstance(pro_summary["recommendation_comment"], str)
