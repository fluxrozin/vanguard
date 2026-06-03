"""standard_v31_design_audit のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.standard_v31_design_audit import (
    build_standard_v31_design_audit_artifact,
    render_standard_v31_design_audit_markdown,
)


@pytest.mark.parametrize("profile_id", ["D6", "D3"])
def test_build_audit_artifact_contains_checks(profile_id: str) -> None:
    artifact = build_standard_v31_design_audit_artifact()
    assert artifact["approach"] == "standard_v31_design_audit"
    assert artifact["targets"][profile_id]
    check_ids = {row["check_id"] for row in artifact["checks"]}
    assert "odds_timing" in check_ids
    assert "production_parity" in check_ids
    parity = as_dict(artifact["parity_status"][profile_id])
    assert parity["parity_passed"] is True


def test_odds_timing_fails_overall_audit() -> None:
    artifact = build_standard_v31_design_audit_artifact()
    odds_check = next(row for row in artifact["checks"] if row["check_id"] == "odds_timing")
    assert odds_check["status"] == "fail"
    assert artifact["overall_status"] == "fail"
    assert artifact["blockers"]


def test_t6_e1_short_audit_is_conditional_not_full_pass() -> None:
    artifact = build_standard_v31_design_audit_artifact(
        odds_contract="t6",
        remediation_path="e1_short",
    )
    odds_check = next(row for row in artifact["checks"] if row["check_id"] == "odds_timing")
    assert odds_check["status"] == "pass"
    future = next(row for row in artifact["checks"] if row["check_id"] == "future_information")
    assert future["status"] == "conditional_pass"
    assert artifact["overall_status"] == "conditional_pass"
    assert artifact["remediation_path"] == "e1_short"
    assert "adoption 更新不可" in artifact["overall_verdict"]


def test_t6_odds_contract_passes_timing_check() -> None:
    artifact = build_standard_v31_design_audit_artifact(odds_contract="t6")
    odds_check = next(row for row in artifact["checks"] if row["check_id"] == "odds_timing")
    assert odds_check["status"] == "pass"


def test_e1b_full_t6_audit_passes_when_cancellation_remediated() -> None:
    """E1b-full + cancellation remediation 済みなら overall pass となること."""
    artifact = build_standard_v31_design_audit_artifact(
        odds_contract="t6",
        remediation_path="e1b_full",
        cancellation_refund_remediated=True,
    )
    cancel = next(row for row in artifact["checks"] if row["check_id"] == "cancellation_refund")
    assert cancel["status"] == "pass"
    assert artifact["overall_status"] == "pass"
    assert "shadow run に進める" in artifact["overall_verdict"]


def test_render_markdown_includes_verdict() -> None:
    artifact = build_standard_v31_design_audit_artifact()
    md = render_standard_v31_design_audit_markdown(artifact)
    assert "# v3.1 設計監査" in md
    assert artifact["overall_verdict"] in md


def test_build_requires_selector_matrix(tmp_path: Path) -> None:
    bad_path = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        build_standard_v31_design_audit_artifact(selector_d6_path=bad_path)
