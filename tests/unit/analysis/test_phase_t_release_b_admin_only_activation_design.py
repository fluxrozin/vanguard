"""Phase T Release B activation design の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_admin_only_activation_design import (
    CANDIDATE_ID,
    POLICY_ID,
    build_candidate_contract,
    build_operational_guardrails,
    build_race_skip_conditions,
    evaluate_activation_decision,
    run_activation_preflight,
    run_phase_t_release_b_activation_design,
)


def test_run_activation_preflight_passes_with_t6b_evidence() -> None:
    """T6-B evidence が揃っていれば preflight が通ること."""
    result = run_activation_preflight()
    assert result["checks"]["t_x2_pass"] is True
    assert result["checks"]["production_toml_flag_unchanged"] is True


def test_build_candidate_contract_fixed_ids() -> None:
    """候補契約が固定 ID であること."""
    contract = build_candidate_contract()
    assert contract["candidate_id"] == CANDIDATE_ID
    assert contract["selection_policy_id"] == POLICY_ID
    assert contract["production_status"] == "not_production_candidate"


def test_build_race_skip_conditions_has_rules() -> None:
    """レーススキップ条件が定義されていること."""
    skip = build_race_skip_conditions()
    rules = skip.get("rules")
    assert isinstance(rules, list)
    assert len(rules) >= 4


def test_evaluate_activation_decision_ready_when_preflight_ok() -> None:
    """preflight OK なら activation ready であること."""
    decision = evaluate_activation_decision(preflight_ok=True)
    assert decision["activation_design_status"] == "ready"
    assert decision["production_activation"] is False
    assert decision["admin_only_experimental_activation"] == "allowed"


def test_operational_guardrails_forbid_production_changes() -> None:
    """本番 TOML/flag 変更が禁止であること."""
    guardrails = build_operational_guardrails()
    assert guardrails["production_toml_change"] is False
    assert guardrails["production_flag_change"] is False


def test_run_phase_t_release_b_activation_design_writes_artifact(tmp_path: Path) -> None:
    """設計 evidence が生成されること."""
    artifact = run_phase_t_release_b_activation_design(
        json_path=tmp_path / "activation_design.json",
        md_path=tmp_path / "activation_design.md",
    )
    decision = as_dict(artifact.get("final_decision"))
    assert decision.get("activation_design_status") == "ready"
    assert "logging_contract" in artifact
    assert "race_skip_conditions" in artifact
