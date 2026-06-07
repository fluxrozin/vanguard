"""Phase T Release B live micro experiment readiness gate の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_live_micro_experiment_readiness import (
    evaluate_readiness_verdict,
    run_phase_t_release_b_live_micro_experiment_readiness,
    verify_log_review_prerequisite,
)


def test_verify_log_review_prerequisite_ok() -> None:
    """log review 前提が満たされていること."""
    result = verify_log_review_prerequisite()
    assert result["ok"] is True


def test_evaluate_readiness_verdict_blocked_on_ng() -> None:
    """verification NG なら readiness は blocked."""
    verdict = evaluate_readiness_verdict({"all_pass": False, "activation_state": None})
    assert verdict["live_micro_experiment_readiness"] == "blocked"
    assert verdict["release_b_live_micro_activation"] == "NG"


def test_run_phase_t_release_b_live_micro_readiness_writes_artifact(tmp_path: Path) -> None:
    """evidence と live micro activation が生成されること."""
    activation_path = tmp_path / "live_micro_activation.json"
    json_path = tmp_path / "artifact.json"
    md_path = tmp_path / "artifact.md"
    artifact = run_phase_t_release_b_live_micro_experiment_readiness(
        json_path=json_path,
        md_path=md_path,
        activation_path=activation_path,
    )
    verdict = as_dict(artifact.get("readiness_verdict"))
    assert verdict.get("live_micro_experiment_readiness") == "ready"
    assert verdict.get("release_b_live_micro_activation") == "PASS"
    assert json_path.is_file()
    assert md_path.is_file()
    assert activation_path.is_file()
    saved = json.loads(activation_path.read_text(encoding="utf-8"))
    assert saved["active"] is True
    assert saved["activation_mode"] == "live_micro"
    assert saved["manual_purchase_logging"] is True
