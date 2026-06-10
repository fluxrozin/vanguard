"""Phase T U3 残プリセット起票の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.phase_t_u3_remaining_preset_redesign_entry import (
    build_remaining_preset_entry_artifact,
    render_remaining_preset_entry_markdown,
)


def test_build_u3_entry_shelved_on_demand() -> None:
    """U0 正本から shelved_on_demand 起票が構築できること."""
    u0 = Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json")
    if not u0.is_file():
        pytest.skip("U0 comparison artifact not found")
    artifact = build_remaining_preset_entry_artifact(u0_json=u0)
    assert artifact.get("status") == "shelved_on_demand"
    assessments = artifact.get("preset_assessment")
    assert isinstance(assessments, list)
    assert len(assessments) == 3
    shelved = artifact.get("shelved_presets")
    assert isinstance(shelved, list)
    assert "aggressive" in shelved
    assert "gamble" in shelved


def test_render_u3_entry_markdown() -> None:
    """Markdown に shelved と ROI 表が含まれること."""
    u0 = Path("artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json")
    if not u0.is_file():
        pytest.skip("U0 comparison artifact not found")
    md = render_remaining_preset_entry_markdown(build_remaining_preset_entry_artifact(u0_json=u0))
    assert "shelved_on_demand" in md
    assert "積極" in md
    assert "勝負" in md
