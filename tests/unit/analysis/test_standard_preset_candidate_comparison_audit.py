"""標準プリセット候補 6 系比較監査のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.standard_preset_candidate_comparison_audit import (
    STANDARD_PRESET_CANDIDATE_SLOTS,
    format_standard_preset_candidate_audit_command,
)


def test_standard_preset_candidate_slots_count() -> None:
    assert len(STANDARD_PRESET_CANDIDATE_SLOTS) == 6
    keys = {slot.key for slot in STANDARD_PRESET_CANDIDATE_SLOTS}
    assert keys == {
        "v31_d6",
        "conservative",
        "standard",
        "aggressive",
        "gamble",
        "deploy_pg9_t7",
    }


def test_format_standard_preset_candidate_audit_command() -> None:
    cmd = format_standard_preset_candidate_audit_command(
        review_id="20260621_standard_preset_candidate_comparison_test",
    )
    assert "analysis:standard-preset-candidate-comparison-audit" in cmd
    assert "20260621_standard_preset_candidate_comparison_test" in cmd
