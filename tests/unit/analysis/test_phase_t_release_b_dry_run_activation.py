"""Phase T Release B dry-run activation の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_dry_run_activation import (
    evaluate_activation_verdict,
    run_activation_verification,
    run_phase_t_release_b_dry_run_activation,
    verify_admin_access_control,
    verify_prerequisites,
)
from vanguard.config import settings_api


@pytest.fixture(autouse=True)
def _enable_release_b(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings_api, "release_b_experimental_enabled", True)


def test_verify_prerequisites_ok() -> None:
    """前提 evidence が揃っていること."""
    result = verify_prerequisites()
    assert result["ok"] is True
    assert result["violations"] == []


def test_verify_admin_access_control() -> None:
    """admin のみ許可されること."""
    results = verify_admin_access_control()
    by_id = {r["check_id"]: r for r in results}
    assert by_id["admin_access_allowed"]["pass_"] is True
    assert by_id["non_admin_forbidden"]["pass_"] is True


def test_run_activation_verification_passes(tmp_path: Path) -> None:
    """検証シナリオが PASS すること."""
    result = run_activation_verification(
        state_path=tmp_path / "state.json",
        log_path=tmp_path / "events.jsonl",
        activation_path=tmp_path / "activation.json",
    )
    assert result["verdict"] == "PASS"
    assert result["activation_state"] is not None
    assert as_dict(result["activation_state"]).get("active") is True


def test_evaluate_activation_verdict() -> None:
    """完了判定が期待どおりであること."""
    verdict = evaluate_activation_verdict(
        {
            "all_pass": True,
            "activation_state": {
                "active": True,
                "admin_only_experimental_runtime": "active",
            },
        }
    )
    assert verdict["release_b_dry_run_activation"] == "PASS"
    assert verdict["real_betting"] is False
    assert verdict["production_activation"] is False
    assert verdict["admin_only_experimental_runtime"] == "active"


def test_run_phase_t_release_b_dry_run_activation_writes_artifact(tmp_path: Path) -> None:
    """evidence が生成されること."""
    json_path = tmp_path / "artifact.json"
    md_path = tmp_path / "artifact.md"
    activation_path = tmp_path / "activation.json"
    artifact = run_phase_t_release_b_dry_run_activation(
        json_path=json_path,
        md_path=md_path,
        activation_path=activation_path,
    )
    verdict = as_dict(artifact.get("activation_verdict"))
    assert verdict.get("release_b_dry_run_activation") == "PASS"
    assert json_path.is_file()
    assert md_path.is_file()
    assert activation_path.is_file()
