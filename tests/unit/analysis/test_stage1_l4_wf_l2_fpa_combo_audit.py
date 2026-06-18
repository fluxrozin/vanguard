"""L4-WF-L2-3 FPA combo 監査の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_l4_wf_l2_fpa_combo_audit import (
    build_l4_wf_l2_fpa_paths,
    format_l4_wf_l2_fpa_combo_command,
    select_l2_fpa_candidate_trial_numbers,
    summarize_l2_fpa_combo_results,
)


def test_format_l4_wf_l2_fpa_combo_command() -> None:
    cmd = format_l4_wf_l2_fpa_combo_command()
    assert "analysis:stage1-l4-wf-l2-fpa-combo-audit" in cmd


def test_build_l4_wf_l2_fpa_paths() -> None:
    paths = build_l4_wf_l2_fpa_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.l2_3_manifest_json.name == "stage1_l4_wf_l2_fpa_combo_manifest.json"
    assert paths.fpa_audit_json.name == "fpa018_l4_wf_l2_joint_combo_audit.json"


def test_select_l2_fpa_candidate_trial_numbers() -> None:
    payload = {
        "best_trial": {"number": 17},
        "trial_summaries": [
            {"trial": 17, "tier": "C", "score": 1.0},
            {"trial": 46, "tier": "B", "score": 0.5},
            {"trial": 3, "tier": "C", "score": 2.0},
        ],
    }
    selected = select_l2_fpa_candidate_trial_numbers(payload, max_optuna_candidates=3)
    assert selected[0] == 17
    assert 46 in selected
    assert len(selected) == 3


def test_summarize_l2_fpa_combo_results() -> None:
    variants = [
        {"variant_id": "fpa015_baseline", "tier_s_pass": False},
        {
            "variant_id": "l2_optuna_trial_17",
            "tier_s_pass": False,
            "adoption_tier": "C",
            "optuna_trial_number": 17,
        },
    ]
    summary = summarize_l2_fpa_combo_results(variants)
    assert summary["tier_s_pass_count"] == 0
    assert summary["stop_condition"] == "tier_b_maintain"
    assert summary["l2_optuna_best_reference"]["optuna_trial_number"] == 17


def test_l2_3_requires_l2_optuna_complete(tmp_path: Path) -> None:
    from vanguard.analysis.stage1_l4_wf_l2_fpa_combo_audit import run_l4_wf_l2_fpa_combo_pipeline

    work_root = tmp_path / "lane"
    work_root.mkdir()
    l2_manifest = work_root / "stage1_l4_wf_l2_joint_optuna_manifest.json"
    l2_manifest.write_text(json.dumps({"steps": {"joint_optuna": {"status": "pending"}}}) + "\n", encoding="utf-8")
    paths = build_l4_wf_l2_fpa_paths(work_root=work_root)
    with pytest.raises(ValueError, match="L4-WF-L2-2"):
        run_l4_wf_l2_fpa_combo_pipeline(paths=paths)
