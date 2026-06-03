"""tactic_preset_v3_o2_ac_gates のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.tactic_preset_v3_o2_ac_gates import (
    AC_ACCEPTANCE_TESTS,
    evaluate_section_63,
)


def _artifact(*presets: tuple[str, int]) -> dict[str, object]:
    return {"presets": [{"key": key, "n_bets": n_bets} for key, n_bets in presets]}


def _structure(*entries: tuple[str, float]) -> dict[str, object]:
    return {"structure_by_preset": {key: {"median_single_stake_jpy": median} for key, median in entries}}


def test_ac_registry_covers_ac01_through_ac13() -> None:
    assert len(AC_ACCEPTANCE_TESTS) == 13
    assert AC_ACCEPTANCE_TESTS["AC-01"]
    assert AC_ACCEPTANCE_TESTS["AC-13"]


def test_evaluate_section_63_gate_pass_on_v3_like_ratios(tmp_path) -> None:
    import json
    from pathlib import Path

    v3 = _artifact(("standard", 1778), ("diversified", 4022), ("aggressive", 3543))
    v2 = _artifact(("standard", 5393), ("diversified", 6112))
    structure = _structure(("diversified", 800.0), ("aggressive", 1700.0))

    v3_path = Path(tmp_path) / "v3.json"
    v2_path = Path(tmp_path) / "v2.json"
    structure_path = Path(tmp_path) / "structure.json"
    v3_path.write_text(json.dumps(v3), encoding="utf-8")
    v2_path.write_text(json.dumps(v2), encoding="utf-8")
    structure_path.write_text(json.dumps(structure), encoding="utf-8")

    checks, _, gate_pass = evaluate_section_63(
        v3_artifact_path=v3_path,
        v2_baseline_path=v2_path,
        structure_artifact_path=structure_path,
    )
    s63_01 = next(c for c in checks if c["criterion_id"] == "S63-01")
    s63_03 = next(c for c in checks if c["criterion_id"] == "S63-03")
    assert s63_01["passed"] is True
    assert s63_03["passed"] is False
    assert gate_pass is True
