"""performance_dashboard_builder のユニットテスト."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from vanguard.analysis.performance_dashboard_builder import (
    build_performance_dashboard,
    is_canonical_cg1_week_label,
)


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
    assert len(document["presets"]) == 5
    preset_keys = {row["key"] for row in document["presets"]}
    assert preset_keys == {"standard", "conservative", "diversified", "aggressive", "gamble"}
    standard = next(row for row in document["presets"] if row["key"] == "standard")
    forward_ops = standard.get("forward_ops")
    assert isinstance(forward_ops, dict)
    assert forward_ops["key"] == "production"
    assert forward_ops["available"] is True
    assert forward_ops["roi"] == pytest.approx(1.0)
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
    assert "model_performance" in document
    assert "conditional_analysis" in document
    assert "risk_analysis" in document
    assert "forward_ops_charts" in document
    assert "interpretation" in document
    assert "strong_condition_label" in pro_summary


def test_is_canonical_cg1_week_label() -> None:
    assert is_canonical_cg1_week_label("2026w10") is True
    assert is_canonical_cg1_week_label("2026w11-fast-r3") is False


def test_build_performance_dashboard_skips_variant_week_labels(tmp_path: Path) -> None:
    """count_for_cg1 でも `-fast-r3` 等の variant 週は集計から除外する."""
    base = tmp_path / "mvp_weekly"
    base.mkdir()

    canonical_portfolio = base / "2026w01_portfolio_bets.csv"
    variant_portfolio = base / "2026w01-fast-r3_portfolio_bets.csv"
    canonical_predictions = base / "2026w01_predictions_meta_week.csv"
    variant_predictions = base / "2026w01-fast-r3_predictions_meta_week.csv"

    bet_row = {
        "race_id": "r1",
        "race_date": "2026-01-04",
        "horse_number": "1",
        "bet_type": "win",
        "bet_amount": "1000",
        "payout": "2000",
        "profit": "1000",
        "is_hit": "1",
    }
    _write_portfolio_bets(canonical_portfolio, [bet_row])
    _write_portfolio_bets(variant_portfolio, [bet_row])
    pred_rows: list[dict[str, str | int | float]] = [
        {"race_id": "r1", "horse_number": 1, "pred_rank": 1, "odds_rank": 1, "target_win": 1},
    ]
    _write_predictions(canonical_predictions, pred_rows)
    _write_predictions(variant_predictions, pred_rows)

    progress = {
        "entries": [
            {
                "week_label": "2026w01",
                "count_for_cg1": True,
                "traceability": {"data_range": {"predictions_path": str(canonical_predictions)}},
                "realized_pnl_decomposition": {"portfolio_bets_path": str(canonical_portfolio)},
            },
            {
                "week_label": "2026w01-fast-r3",
                "count_for_cg1": True,
                "traceability": {"data_range": {"predictions_path": str(variant_predictions)}},
                "realized_pnl_decomposition": {"portfolio_bets_path": str(variant_portfolio)},
            },
        ]
    }
    (base / "progress.json").write_text(json.dumps(progress), encoding="utf-8")

    output_path = tmp_path / "performance_dashboard.json"
    document = build_performance_dashboard(mvp_weekly_base=base, output_path=output_path)

    assert document["validation_period"]["week_labels"] == ["2026w01"]
    assert document["validation_period"]["n_bets"] == 1
    assert document["audit"]["skipped_variant_week_labels"] == ["2026w01-fast-r3"]
