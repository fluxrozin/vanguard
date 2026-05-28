"""pro_summary 判定ロジックのユニットテスト."""

from __future__ import annotations

from typing import cast

from vanguard.analysis.performance_dashboard_builder import (
    BaselineRow,
    _build_pro_summary,
    _resolve_model_verdict,
    _resolve_overall_verdict,
    _resolve_roi_verdict,
)
from vanguard.analysis.performance_dashboard_labels import PRODUCTION_OPS_LABEL


def test_resolve_roi_verdict_thresholds() -> None:
    assert _resolve_roi_verdict(roi=1.05, n_bets=100) == "above_high"
    assert _resolve_roi_verdict(roi=0.90, n_bets=100) == "normal"
    assert _resolve_roi_verdict(roi=0.80, n_bets=100) == "below_low"
    assert _resolve_roi_verdict(roi=0.90, n_bets=10) == "insufficient_data"


def test_resolve_model_verdict_compares_popularity_baseline() -> None:
    baseline_rows = cast(
        list[BaselineRow],
        [
            {
                "key": "model_rank1",
                "label": "モデル1位",
                "win_rate": 0.35,
                "top3_contains_winner_rate": 0.6,
                "n_races": 100,
            },
            {
                "key": "popularity_rank1",
                "label": "人気1位",
                "win_rate": 0.30,
                "top3_contains_winner_rate": 0.55,
                "n_races": 100,
            },
        ],
    )
    assert _resolve_model_verdict(baseline_rows=baseline_rows) == "above_high"


def test_build_pro_summary_excludes_raw_numbers() -> None:
    summary = _build_pro_summary(
        production_preset={
            "key": "production",
            "label": PRODUCTION_OPS_LABEL,
            "available": True,
            "roi": 0.82,
            "hit_rate": 0.12,
            "max_drawdown": -0.2,
            "monthly_positive_rate": 0.25,
            "n_bets": 200,
            "n_races": 80,
            "total_bet": 100000,
            "total_return": 82000,
            "total_profit": -18000,
        },
        baseline_rows=cast(
            list[BaselineRow],
            [
                {
                    "key": "model_rank1",
                    "label": "モデル1位",
                    "win_rate": 0.31,
                    "top3_contains_winner_rate": 0.58,
                    "n_races": 80,
                },
                {
                    "key": "popularity_rank1",
                    "label": "人気1位",
                    "win_rate": 0.29,
                    "top3_contains_winner_rate": 0.56,
                    "n_races": 80,
                },
            ],
        ),
    )
    assert summary["available"] is True
    assert summary["roi_verdict"] == "below_low"
    assert summary["overall_verdict"] == "caution"
    assert "0.82" not in summary["recommendation_comment"]
    assert "roi" not in summary


def test_build_pro_summary_includes_strong_condition_label() -> None:
    summary = _build_pro_summary(
        production_preset={
            "key": "production",
            "label": PRODUCTION_OPS_LABEL,
            "available": True,
            "roi": 0.95,
            "hit_rate": 0.15,
            "max_drawdown": -0.1,
            "monthly_positive_rate": 0.5,
            "n_bets": 200,
            "n_races": 80,
            "total_bet": 100000,
            "total_return": 95000,
            "total_profit": -5000,
        },
        baseline_rows=cast(list[BaselineRow], []),
        strong_condition_label=f"オッズ帯「5.0〜10」で{PRODUCTION_OPS_LABEL}が好調",
    )
    assert summary["strong_condition_label"] == f"オッズ帯「5.0〜10」で{PRODUCTION_OPS_LABEL}が好調"


def test_resolve_overall_verdict_review_when_model_lags() -> None:
    verdict = _resolve_overall_verdict(
        roi_verdict="normal",
        model_verdict="below_low",
        drawdown_verdict="normal",
    )
    assert verdict == "review"
