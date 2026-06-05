"""Phase R5-final 実行準備の単体テスト."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r5_final_readiness import (
    PRECHECK_PROCEED_PROVISIONAL_LOCKED,
    PRECHECK_VERDICT_LOCKED,
    R5_FINAL_ARTIFACT_SCHEMA_KEYS,
    build_forbidden_adaptive_actions,
    build_phase_r_close_branch_plan,
    build_precheck_verdict_locked_section,
    load_precheck_artifact,
    preflight_r5_final,
    verify_capital_constraint_reproducibility,
)


def test_precheck_verdict_locked_is_ng() -> None:
    precheck = load_precheck_artifact()
    locked = build_precheck_verdict_locked_section(precheck=precheck)
    assert locked["verdict"] == PRECHECK_VERDICT_LOCKED
    assert locked["proceed_provisional"] is PRECHECK_PROCEED_PROVISIONAL_LOCKED


def test_forbidden_actions_include_holdout_tuning() -> None:
    forbidden = build_forbidden_adaptive_actions()
    assert any("c11" in item or "c9" in item for item in forbidden)
    assert any("封印窓汚染" in item for item in forbidden)


def test_r5_final_schema_has_g_r5_and_formal_proceed() -> None:
    assert "g_r5" in R5_FINAL_ARTIFACT_SCHEMA_KEYS
    assert "formal_proceed" in R5_FINAL_ARTIFACT_SCHEMA_KEYS
    assert "run_mode" in R5_FINAL_ARTIFACT_SCHEMA_KEYS


def test_preflight_blocks_final_while_june_pending() -> None:
    preflight = preflight_r5_final()
    if preflight.get("june_oof_pending"):
        assert preflight.get("can_run_final") is False


def test_standard_bankruptcy_reproducible_from_precheck() -> None:
    precheck_path = Path("artifacts/monitoring/phase_r_r5_q_asset_reconnect_precheck_20260605.json")
    if not precheck_path.is_file():
        pytest.skip("precheck artifact missing")
    precheck = load_precheck_artifact(json_path=precheck_path)
    repro = verify_capital_constraint_reproducibility(precheck=precheck)
    assert repro["standard_bankrupt"] is True
    assert repro["reproducible"] is True


def test_close_branch_includes_ng_path() -> None:
    branch = build_phase_r_close_branch_plan()
    ng = as_dict(branch.get("r_g5_ng"))
    assert "Phase R NG" in str(ng.get("next"))
