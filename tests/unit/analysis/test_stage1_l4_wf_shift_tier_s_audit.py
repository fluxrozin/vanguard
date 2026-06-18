"""stage1_l4_wf_shift_tier_s_audit の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_l4_tier_s_goals import TierGoalAssessment
from vanguard.analysis.stage1_l4_wf_shift_tier_s_audit import (
    build_l4_wf_shift_wf5_paths,
    summarize_wf5_tier_s_results,
    tier_s_hard_pass,
)


def test_tier_s_hard_pass() -> None:
    passed: TierGoalAssessment = {
        "g_roi": True,
        "g_year": True,
        "g_pr": True,
        "g_corr": True,
        "adoption_tier": "S",
    }
    failed: TierGoalAssessment = {
        "g_roi": True,
        "g_year": False,
        "g_pr": True,
        "g_corr": True,
        "adoption_tier": "B",
    }
    assert tier_s_hard_pass(passed) is True
    assert tier_s_hard_pass(failed) is False


def test_summarize_wf5_tier_s_results() -> None:
    variants = [
        {"variant_id": "fpa015_baseline", "tier_s_pass": False, "adoption_tier": "—"},
        {
            "variant_id": "focus69_gate7d21_hybrid",
            "tier_s_pass": True,
            "adoption_tier": "S",
            "tier_s_assessment": {"g_year": True},
        },
    ]
    summary = summarize_wf5_tier_s_results(variants)
    assert summary["tier_s_pass_count"] == 1
    assert summary["stop_condition"] == "l4_wf_6_candidate"
    assert summary["fpa016_hybrid_reference"]["tier_s_pass"] is True


def test_build_l4_wf_shift_wf5_paths() -> None:
    paths = build_l4_wf_shift_wf5_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.wf5_manifest_json.name == "stage1_l4_wf_shift_wf5_manifest.json"


def test_wf5_requires_wf4(tmp_path: Path) -> None:
    from vanguard.analysis.stage1_l4_wf_shift_tier_s_audit import run_l4_wf_wf5_pipeline

    work_root = tmp_path / "lane"
    work_root.mkdir()
    wf4_manifest = work_root / "stage1_l4_wf_shift_wf4_manifest.json"
    wf4_manifest.write_text(json.dumps({"steps": {"fpa_audit": {"status": "pending"}}}) + "\n", encoding="utf-8")
    paths = build_l4_wf_shift_wf5_paths(work_root=work_root)
    with pytest.raises(ValueError, match="L4-WF-4"):
        run_l4_wf_wf5_pipeline(paths=paths)
