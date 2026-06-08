"""Phase T T6-B handoff closure の単体テスト."""

from __future__ import annotations

from vanguard.analysis.phase_t_t6b_handoff_closure import (
    EXPECTED_ABLATION_VERDICTS,
    PROMOTED_CANDIDATE_ID,
    build_handoff_closure_artifact,
    evaluate_handoff_closure,
    verify_handoff_prerequisites,
)


def test_verify_handoff_prerequisites_passes_with_repo_artifacts() -> None:
    """リポジトリ内の正本 artifact で前提検証が通ること."""
    violations, refs = verify_handoff_prerequisites()
    assert violations == []
    assert "ext_a_ablation" in refs
    assert "t6b_limited_bt" in refs


def test_build_handoff_closure_artifact_closed() -> None:
    """artifact が CLOSED / t6_b_handoff_closed になること."""
    artifact = build_handoff_closure_artifact()
    assert artifact["verdict"] == "t6_b_handoff_closed"
    assert artifact["handoff_status"] == "CLOSED"
    assert artifact["violations"] == []
    promoted = artifact["promoted_candidate"]
    assert promoted["candidate_id"] == PROMOTED_CANDIDATE_ID
    assert artifact["checks"]["t6_b_eligible"] is True


def test_evaluate_handoff_closure_blocked_on_violations() -> None:
    """違反があるとき handoff がブロックされること."""
    verdict, status, notes = evaluate_handoff_closure(violations=["t_x2_not_pass"])
    assert verdict == "handoff_closure_blocked"
    assert status == "OPEN"
    assert "resolve_prerequisite_violations" in notes


def test_expected_ablation_verdicts_cover_three_ablations() -> None:
    """3 ablation の期待 verdict が定義されていること."""
    assert set(EXPECTED_ABLATION_VERDICTS) == {"ext_a", "ext_b", "focal"}
