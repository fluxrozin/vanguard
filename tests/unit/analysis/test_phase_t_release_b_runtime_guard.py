"""Phase T Release B runtime guard preflight の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_runtime_guard import (
    evaluate_implementation_readiness,
    run_dry_run_preflight,
    run_phase_t_release_b_runtime_guard,
    verify_ui_label_contract,
)


def test_run_dry_run_preflight_passes(tmp_path: Path) -> None:
    """dry-run シナリオが PASS すること."""
    result = run_dry_run_preflight(
        state_path=tmp_path / "state.json",
        log_path=tmp_path / "events.jsonl",
    )
    assert result["verdict"] == "PASS"
    assert result["all_pass"] is True


def test_verify_ui_label_contract_ready() -> None:
    """UI ラベル契約が ready であること."""
    result = verify_ui_label_contract()
    assert result["ui_label_status"] == "ready"


def test_evaluate_implementation_readiness() -> None:
    """implementation_ready 判定が返ること."""
    readiness = evaluate_implementation_readiness(
        dry_run={"verdict": "PASS"},
        ui_labels={"ui_label_status": "ready"},
        runtime_contract={"runtime_guard_status": "ready"},
    )
    assert readiness["implementation_ready"] is True
    assert readiness["production_activation"] is False
    assert readiness["admin_only_experimental_activation"] == "implementation_ready"


def test_run_phase_t_release_b_runtime_guard_writes_artifact(tmp_path: Path) -> None:
    """evidence が生成されること."""
    artifact = run_phase_t_release_b_runtime_guard(
        json_path=tmp_path / "runtime_guard.json",
        md_path=tmp_path / "runtime_guard.md",
    )
    readiness = as_dict(artifact.get("implementation_readiness"))
    assert readiness.get("dry_run_preflight") == "PASS"
    assert readiness.get("runtime_guard_status") == "ready"
