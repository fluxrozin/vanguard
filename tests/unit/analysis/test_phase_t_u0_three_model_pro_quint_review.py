"""Phase T U0 三モデル PRO 五束超長レビューの単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.phase_t_u0_three_model_pro_quint_review import (
    render_u0_three_model_pro_quint_review_markdown,
    save_u0_three_model_pro_quint_review,
)
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact


def _minimal_bt_artifact() -> BacktestReviewArtifact:
    presets = [
        {
            "key": pk,
            "roi": 1.1,
            "recovery_rate": 1.1,
            "net_profit_jpy": 1000,
            "purchase_rate": 0.1,
            "max_drawdown_ratio": -0.2,
            "sharpe": 1.0,
            "skipped_recovery_rate": 1.0,
            "capture_rate": 0.05,
            "win_auc": 0.85,
        }
        for pk in ("standard", "conservative", "diversified", "aggressive", "gamble")
    ]
    comparison = {
        "baseline_key": "standard",
        "best_roi_key": "gamble",
        "by_preset_key": {
            pk: {"roi": 1.1} for pk in ("standard", "conservative", "diversified", "aggressive", "gamble")
        },
    }
    return BacktestReviewArtifact(
        longterm={
            "oof_race_count_total": 100,
            "normalize_budget_jpy": 3000,
            "presets": presets,
            "comparison": comparison,
        },
        model_metrics={
            "horse_level": {
                "aggregate": {"win_auc": 0.85},
                "race_wise_auc": {},
                "calibration_ece": {"ece_pt": 1.2},
            },
            "oof_ranking": {},
        },
        preset_extended={},
        skip_metrics={},
        payout_concentration={},
        preset_guide_analysis={},
        guide_comparison_stats={},
        generated_at="2026-06-09T00:00:00+00:00",
    )


def test_render_u0_pro_quint_review_includes_cross_model_and_appendix(tmp_path: Path) -> None:
    bt = _minimal_bt_artifact()
    bt_path = tmp_path / "u0_bt_L1-1_full.json"
    bt_path.write_text(json.dumps(bt), encoding="utf-8")
    artifact: dict[str, object] = {
        "generated_at": "2026-06-09T00:00:00+00:00",
        "json_path": "artifacts/monitoring/test.json",
        "race_id_alignment_verified": True,
        "forbidden": ["odds_trajectory_features"],
        "evaluation_sets": {
            "full_202501_202602": {"race_count": 4013},
            "overlap_legacy_eval": {"race_count": 528},
        },
        "model_specs": [
            {
                "key": "L1-1",
                "label": "L1-1",
                "candidate_id": "c1",
                "feature_set_id": "core",
                "calibration": "v2c",
            }
        ],
        "decision": {
            "recommendation": "v2e_standard_research_only",
            "maintain_v2c_primary": False,
            "best_standard_model": "v2e_baseline",
            "best_conservative_model": "L1-1",
            "all_conservative_below_100pct": True,
            "next_phase": "conservative_preset_redesign",
            "narrative": ["テスト用ナラティブ"],
        },
        "bt_artifact_paths": {"L1-1_full_202501_202602": str(bt_path)},
    }
    md = render_u0_three_model_pro_quint_review_markdown(
        artifact,
        enriched_bt_by_model={"L1-1": bt},
    )
    assert "三モデル PRO 五束 BT 比較レビュー" in md
    assert "III. プリセット ROI マトリクス" in md
    assert "付録 A — L1-1" in md
    assert "比較サマリー" in md


def test_save_u0_pro_quint_review_writes_file(tmp_path: Path) -> None:
    bt = _minimal_bt_artifact()
    for key in ("L1-1", "v2c_baseline", "v2e_baseline"):
        path = tmp_path / f"u0_bt_{key}_full.json"
        path.write_text(json.dumps(bt), encoding="utf-8")
    artifact: dict[str, object] = {
        "generated_at": "2026-06-09T00:00:00+00:00",
        "json_path": "artifacts/monitoring/test.json",
        "race_id_alignment_verified": True,
        "forbidden": [],
        "evaluation_sets": {
            "full_202501_202602": {"race_count": 4013},
            "overlap_legacy_eval": {"race_count": 528},
        },
        "model_specs": [],
        "decision": {
            "recommendation": "test",
            "maintain_v2c_primary": False,
            "best_standard_model": "v2e_baseline",
            "best_conservative_model": "L1-1",
            "all_conservative_below_100pct": True,
            "next_phase": "conservative_preset_redesign",
            "narrative": [],
        },
        "bt_artifact_paths": {
            f"{key}_full_202501_202602": str(tmp_path / f"u0_bt_{key}_full.json")
            for key in ("L1-1", "v2c_baseline", "v2e_baseline")
        },
    }
    out = tmp_path / "review.md"
    save_u0_three_model_pro_quint_review(artifact, review_path=out)
    text = out.read_text(encoding="utf-8")
    assert out.is_file()
    assert len(text.splitlines()) > 200
    assert "付録 C — v2e baseline" in text
