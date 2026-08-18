"""weekly_gap_layer_shadow_diag のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.cal_live_1_wp3_live_resimulation import confidence_gap, summarize_gaps
from vanguard.analysis.weekly_gap_layer_shadow_diag import _aggregate


def test_confidence_gap_top1_minus_top2() -> None:
    assert abs(float(confidence_gap({1: 0.4, 2: 0.25, 3: 0.1}) or 0.0) - 0.15) < 1e-9


def test_aggregate_empty_rows() -> None:
    summary = _aggregate([], production_gap_threshold=0.1)
    assert summary["n_races_ok"] == 0
    assert summary["summary_by_variant"]["eval_lomo_platt"]["n_races"] == 0


def test_aggregate_eval_improve_rate() -> None:
    rows = [
        {
            "status": "ok",
            "eval_gap_gt_wf": True,
            "gaps_by_variant": {
                "weekly_csv_pred_proba": 0.05,
                "raw_normalized": 0.04,
                "wf_default": 0.05,
                "eval_lomo_platt": 0.12,
            },
            "threshold_pass": {
                "eval_lomo_platt": {"0.10": True, "0.07": True, "0.05": True},
                "wf_default": {"0.10": False, "0.07": False, "0.05": True},
                "raw_normalized": {"0.10": False, "0.07": False, "0.05": False},
                "weekly_csv_pred_proba": {"0.10": False, "0.07": False, "0.05": True},
            },
        }
    ]
    summary = _aggregate(rows, production_gap_threshold=0.1)
    assert summary["eval_lomo_gap_improved_vs_wf_rate"] == 1.0
    eval_stats = summary["summary_by_variant"]["eval_lomo_platt"]
    assert eval_stats["gap_p50"] == 0.12
    assert abs(float(eval_stats["min_confidence_gap_fire_rate"]) - 0.0) < 1e-9


def test_summarize_gaps_fire_rate() -> None:
    stats = summarize_gaps([0.02, 0.12], threshold=0.1)
    assert stats.n_races == 2
    assert abs(stats.min_confidence_gap_fire_rate - 0.5) < 1e-9
