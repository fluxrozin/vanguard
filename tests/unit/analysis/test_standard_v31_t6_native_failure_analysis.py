"""Phase H t6-native failure analysis のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
import pytest

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.standard_v31_t6_native_failure_analysis import (
    FailureAnalysisArtifact,
    build_g1_vs_g2_delta,
    classify_d6_failure,
    compute_odds_drift_analysis,
    render_failure_analysis_markdown,
)


def _sample_unified(*, d6_roi: float, standard_roi: float) -> dict[str, object]:
    preset = lambda key, roi: {  # noqa: E731
        "key": key,
        "roi": roi,
        "purchase_rate": 0.2,
        "total_profit": -100_000,
        "n_bets": 100,
    }
    return {
        "presets": [
            preset("standard", standard_roi),
            preset("candidate_standard_v3", 0.70),
            preset("v31_d3", 0.48),
            preset("v31_d6", d6_roi),
        ],
        "comparison": {"winner_by_roi": "standard", "by_bet_type": []},
        "by_window": {},
    }


def test_build_g1_vs_g2_delta_detects_d6_collapse() -> None:
    g1 = _sample_unified(d6_roi=0.87, standard_roi=0.75)
    g2 = _sample_unified(d6_roi=0.687, standard_roi=0.748)
    delta = build_g1_vs_g2_delta(g1_unified=g1, g2_unified=g2)
    assert delta["d6_delta_pct_points"] == pytest.approx(-18.3)
    assert delta["g2_winner_by_roi"] == "standard"


def test_compute_odds_drift_analysis_smoke(tmp_path: Path) -> None:
    csv = tmp_path / "oof_predictions_eval_2025H2.csv"
    df = pd.DataFrame(
        {
            "pre_race_odds_t6": [5.0, 12.0, 3.0],
            "settlement_odds": [4.5, 15.0, 3.2],
            "target_win": [1, 0, 0],
            "win_payout": [450, 0, 0],
        }
    )
    df.to_csv(csv, index=False)
    result = compute_odds_drift_analysis(window_to_path={"eval_2025H2": csv})
    assert result["available"] is True
    assert as_dict(result.get("ratio_stats")).get("n_rows") == 3
    assert len(as_list(result.get("band_migration_top"))) >= 1


def test_classify_d6_failure_selector_when_skipped_beats_purchased() -> None:
    classification = classify_d6_failure(
        g1_vs_g2={"d6_delta_pct_points": -18.0},
        model_layer={
            "g1_short": {"aggregate": {"win_auc": 0.71}},
            "g2_full": {"aggregate": {"win_auc": 0.70}},
        },
        g2_phase={
            "presets": {
                "v31_d6": {
                    "summary": {"roi_pct": 68.7},
                    "skip_metrics": {
                        "virtual_skipped_executable": {
                            "available": True,
                            "recovery_rate_pct": 95.0,
                            "n_bets": 500,
                        }
                    },
                    "ev_band_purchased": [],
                    "bet_type_from_unified": [
                        {"bet_type": "exacta", "recovery_rate_pct": 59.0, "share_of_bets": 0.22},
                        {"bet_type": "wide", "recovery_rate_pct": 70.0, "share_of_bets": 0.70},
                    ],
                }
            }
        },
        funnel_d6={"stages": []},
        odds_drift_g2={"ratio_stats": {"median": 1.0}, "band_migration_top": []},
    )
    assert classification["primary_cause"] in {"selector", "bet_type", "ev_calibration"}
    assert classification["recommended_branch"] in {"B", "C", "E"}


def test_render_failure_analysis_markdown_contains_sections() -> None:
    artifact: dict[str, object] = {
        "generated_at": "2026-06-03T00:00:00+00:00",
        "approach": "standard_v31_t6_native_failure_analysis",
        "approach_version": "v1",
        "purpose": "test",
        "prohibition": ["D6_t6 再設計"],
        "g1_unified_json": "artifacts/monitoring/g1.json",
        "g2_unified_json": "artifacts/monitoring/g2.json",
        "g1_vs_g2_delta": build_g1_vs_g2_delta(
            g1_unified=_sample_unified(d6_roi=0.87, standard_roi=0.75),
            g2_unified=_sample_unified(d6_roi=0.687, standard_roi=0.748),
        ),
        "model_layer": {"delta": {"win_auc": -0.01}, "g1_short": {"oof_ranking": {}}, "g2_full": {"oof_ranking": {}}},
        "phases": {"g2_full": {"presets": {}}},
        "odds_drift": {"g2_full": {"ratio_stats": {}, "band_migration_top": []}},
        "funnel_d6": {"g2_full_d6": {"stages": []}},
        "classification": {
            "primary_cause": "bet_type",
            "recommended_branch": "C",
            "verdict": "test verdict",
            "scores": {"bet_type": 2.0},
            "evidence": {"bet_type": ["馬単 ROI 低"]},
        },
        "next_step": {"action": "券種再設計"},
    }
    md = render_failure_analysis_markdown(cast(FailureAnalysisArtifact, artifact))
    assert "## 1. G1 vs G2 差分" in md
    assert "## 失敗要因分類" in md
