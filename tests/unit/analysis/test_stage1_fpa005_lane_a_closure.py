"""stage1_fpa005_lane_a_closure / stage1_patb4_phase2_adoption のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock

from pytest_mock import MockerFixture

from vanguard.analysis.stage1_fpa005_lane_a_closure import (
    build_lane_a_resolutions,
    export_lane_a_closure,
    lane_a_resolution_to_dict,
)
from vanguard.analysis.stage1_patb4_phase2_adoption import (
    build_patb4_adoption_verdict,
    evaluate_phase2_done_criteria,
    scan_pg7_roi_ceiling,
)


def test_scan_pg7_roi_ceiling_from_fixture(tmp_path: Path) -> None:
    """ROI 上限スキャンが trial_summaries から最大値を返すこと."""
    gate_json = tmp_path / "gate.json"
    gate_json.write_text(
        json.dumps(
            {
                "trial_summaries": [
                    {"roi_pct": 87.0},
                    {"roi_pct": 90.97},
                    {"roi_pct": 75.0},
                ],
            },
        ),
        encoding="utf-8",
    )
    result = scan_pg7_roi_ceiling(gate_recovery_json=gate_json, roi_optuna_json=tmp_path / "missing.json")
    assert result["gate_max_roi_pct"] == 90.97
    assert result["ceiling_confirmed"] is True


def test_evaluate_phase2_done_criteria_mocked(mocker: MockerFixture) -> None:
    """D1 未達時に fail が付くこと."""
    mocker.patch(
        "vanguard.analysis.stage1_patb4_phase2_adoption.load_pg7_best_metrics",
        return_value={
            "roi_pct": 87.0,
            "purchase_rate_pct": 10.7,
            "vs_standard_jaccard_pct": 2.5,
            "vs_standard_abs_corr": 0.11,
        },
    )
    mocker.patch(
        "vanguard.analysis.stage1_patb4_phase2_adoption._defensive_vs_l4_correlation",
        return_value={
            "jaccard_pct": 1.4,
            "phase2_d4_pass": True,
            "abs_return_correlation": 0.05,
        },
    )
    criteria = evaluate_phase2_done_criteria(gate_recovery_json=Path("/tmp/x.json"))
    d1 = next(c for c in criteria if c.criterion_id == "D1")
    d2 = next(c for c in criteria if c.criterion_id == "D2")
    assert d1.status == "fail"
    assert d2.status == "pass"


def test_build_patb4_adoption_rejected(mocker: MockerFixture) -> None:
    """D1 未達で patb4_verdict が rejected になること."""
    mocker.patch(
        "vanguard.analysis.stage1_patb4_phase2_adoption.evaluate_phase2_done_criteria",
        return_value=[
            MagicMock(criterion_id="D1", label="", status="fail", measured=87.0, threshold="", note=""),
            MagicMock(criterion_id="D2", label="", status="pass", measured=10.7, threshold="", note=""),
        ],
    )
    mocker.patch(
        "vanguard.analysis.stage1_patb4_phase2_adoption.scan_pg7_roi_ceiling",
        return_value={"combined_max_roi_pct": 90.97, "ceiling_confirmed": True},
    )
    mocker.patch(
        "vanguard.analysis.stage1_patb4_phase2_adoption.load_pg7_best_metrics",
        return_value={"roi_pct": 87.0},
    )
    verdict = build_patb4_adoption_verdict(gate_recovery_json=Path("/tmp/x.json"))
    assert verdict["patb4_verdict"] == "rejected"
    failed_criteria = cast(list[str], verdict["failed_criteria"])
    assert "D1" in failed_criteria


def test_build_lane_a_resolutions_has_six_items(mocker: MockerFixture) -> None:
    """レーン A は 6 項目すべての完走記録を返すこと."""
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure._defensive_vs_l4_independence",
        return_value={"jaccard": 0.014, "phase2_d4_pass": True},
    )
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure.scan_pg7_roi_ceiling",
        return_value={"combined_max_roi_pct": 90.97, "ceiling_confirmed": True},
    )
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure.build_patb4_adoption_verdict",
        return_value={
            "patb4_verdict": "rejected",
            "failed_criteria": ["D1"],
            "pg7_best": {"roi_pct": 87.0},
        },
    )
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure.build_s1s2_council_decision",
        return_value={"S1_subset_of_standard": {"status": "resolved"}},
    )
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure.resolve_l4_participation_hybrid_json",
        return_value=Path("/tmp/hybrid.json"),
    )
    resolutions = build_lane_a_resolutions()
    assert len(resolutions) == 6
    keys = {item.item_key for item in resolutions}
    assert "patb5_manifest_ui" in keys
    assert any(item.status == "deferred" for item in resolutions if item.item_key == "patb5_manifest_ui")


def test_lane_a_resolution_to_dict_roundtrip() -> None:
    """LaneAResolution の dict 変換に必須キーが含まれること."""
    from vanguard.analysis.stage1_fpa005_lane_a_closure import LaneAResolution

    item = LaneAResolution(
        item_key="patb4_phase2_adoption",
        label="test",
        status="closed",
        resolution_summary="summary",
        evidence={},
    )
    first = lane_a_resolution_to_dict(item)
    assert first["item_key"] == "patb4_phase2_adoption"
    assert first["status"] == "closed"


def test_export_lane_a_closure_writes_json(tmp_path: Path, mocker: MockerFixture) -> None:
    """export が JSON を書き出し lane_a_verdict を含むこと."""
    out = tmp_path / "lane_a.json"
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_a_closure.build_lane_a_closure_artifact",
        return_value={
            "lane_a_verdict": "closed_with_escalation",
            "patb4_adoption": {"patb4_verdict": "rejected"},
            "resolutions": [{"item_key": "patb4_phase2_adoption"}] * 6,
        },
    )
    path = export_lane_a_closure(output_json=out)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["lane_a_verdict"] == "closed_with_escalation"
    assert payload["patb4_adoption"]["patb4_verdict"] == "rejected"
