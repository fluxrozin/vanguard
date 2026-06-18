"""stage1_l4_wf_shift_fpa_audit の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import (
    build_l4_wf_shift_wf4_paths,
    evaluate_l4_wf_adoption_criteria,
)


def test_build_l4_wf_shift_wf4_paths() -> None:
    paths = build_l4_wf_shift_wf4_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.audit_oof_csv.name == "oof_deploy_calibrated_l4_wf_for_audit.csv"
    assert paths.wf4_manifest_json.name == "stage1_l4_wf_shift_wf4_manifest.json"


def test_evaluate_l4_wf_adoption_criteria_pass() -> None:
    metrics = {
        "standard": {
            "year_2025_recovery_rate_pct": 90.0,
            "year_2026_ytd_recovery_rate_pct": 100.0,
            "overall_recovery_rate_pct": 102.0,
        },
        "focus": {
            "year_2025_recovery_rate_pct": 90.0,
            "year_2026_ytd_recovery_rate_pct": 102.0,
            "overall_recovery_rate_pct": 105.0,
        },
        "defensive": {
            "year_2025_recovery_rate_pct": 80.0,
            "year_2026_ytd_recovery_rate_pct": 78.0,
            "overall_recovery_rate_pct": 79.0,
        },
    }
    baseline: dict[PresetKey, dict[str, float | None]] = {
        "standard": {"overall": 100.0, "year_2025": 100.0, "year_2026_ytd": 95.0},
        "focus": {"overall": 100.0, "year_2025": 99.0, "year_2026_ytd": 101.0},
        "defensive": {"overall": 75.0, "year_2025": 78.0, "year_2026_ytd": 74.0},
    }
    result = evaluate_l4_wf_adoption_criteria(metrics, fpa015_baseline=baseline)
    assert result["pass"] is True


def test_evaluate_l4_wf_adoption_criteria_fails_2025() -> None:
    metrics = {
        "focus": {
            "year_2025_recovery_rate_pct": 80.0,
            "year_2026_ytd_recovery_rate_pct": 102.0,
            "overall_recovery_rate_pct": 105.0,
        },
    }
    baseline: dict[PresetKey, dict[str, float | None]] = {
        "focus": {"overall": 100.0, "year_2025": 99.0, "year_2026_ytd": 101.0},
    }
    result = evaluate_l4_wf_adoption_criteria(metrics, fpa015_baseline=baseline)
    assert result["pass"] is False
    gate = result["gate_2025_non_inferior_vs_phase0"]
    assert gate["pass"] is False


def test_wf4_requires_wf3(tmp_path: Path) -> None:
    from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import run_l4_wf_wf4_pipeline

    work_root = tmp_path / "lane"
    work_root.mkdir()
    wf3_manifest = work_root / "stage1_l4_wf_shift_wf3_manifest.json"
    wf3_manifest.write_text(
        json.dumps({"steps": {"calibrated_oof": {"status": "pending"}}}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    paths = build_l4_wf_shift_wf4_paths(work_root=work_root)
    with pytest.raises(ValueError, match="L4-WF-3"):
        run_l4_wf_wf4_pipeline(paths=paths)
