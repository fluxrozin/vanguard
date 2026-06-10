"""Phase T U レーン closure の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.phase_t_u_lane_closure import (
    build_u_lane_closure_artifact,
    render_u_lane_closure_markdown,
    verify_code_state,
)
from vanguard.services.tactic_profile import is_tactic_sealed_for_q4


def test_diversify_unsealed_in_code() -> None:
    """分散が Q4 封印されていないこと."""
    assert is_tactic_sealed_for_q4("diversify") is False


def test_verify_code_state_passes() -> None:
    """U1/U2 v1 コード反映が検証できること."""
    violations, state = verify_code_state()
    assert violations == []
    assert state.get("diversify_unsealed") is True


def test_build_u_lane_closure_artifact() -> None:
    """U0-U2 正本が揃っていれば closure artifact が構築できること."""
    required = [
        Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json"),
        Path("artifacts/monitoring/phase_t_u1_conservative_preset_adoption_review_20260610.json"),
        Path("artifacts/monitoring/phase_t_u2_diversified_preset_unseal_review_20260610.json"),
    ]
    if not all(p.is_file() for p in required):
        pytest.skip("U lane evidence artifacts not found")
    artifact = build_u_lane_closure_artifact()
    assert artifact.get("verdict") == "phase_t_u_lane_complete_monitoring_active"
    assert artifact.get("proceed_u_lane") is True
    checks = artifact.get("checks")
    assert isinstance(checks, dict)
    assert checks.get("u1_adopted_v1") is True
    assert checks.get("u2_unsealed_with_monitoring") is True


def test_render_u_lane_closure_markdown() -> None:
    """closure Markdown に U0/U1/U2 セクションが含まれること."""
    required = Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json")
    if not required.is_file():
        pytest.skip("U0 comparison artifact not found")
    md = render_u_lane_closure_markdown(build_u_lane_closure_artifact())
    assert "U0" in md
    assert "U1" in md
    assert "U2" in md
    assert "accumulate" in md
