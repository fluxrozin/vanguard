"""L4-L3-5 joint Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.stage1_l4_l3_joint_milp_gate_optuna import (
    build_l4_l3_joint_optuna_paths,
    format_l4_l3_joint_optuna_command,
    load_prior_best_trial_params,
    run_l4_l3_joint_milp_gate_optuna,
)


def test_format_l4_l3_joint_optuna_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_l4_l3_joint_optuna_command()
    assert "analysis:stage1-l4-l3-joint-milp-gate-optuna" in cmd


def test_build_l4_l3_joint_optuna_paths() -> None:
    """L4-L3-5 パスが統合 run に紐づくこと."""
    paths = build_l4_l3_joint_optuna_paths()
    assert paths.integrated_root.name == "integrated"
    assert paths.l3_manifest_json.name == "stage1_l4_l3_joint_optuna_manifest.json"
    assert paths.audit_oof_csv.name == "oof_deploy_calibrated_l4_wf_for_audit.csv"


def test_load_prior_best_trial_params(tmp_path: Path) -> None:
    """先行 Optuna JSON から best trial params を読めること."""
    payload = {
        "best_trial": {
            "number": 17,
            "params": {"vol_selector_mode": "milp", "foc_min_eri_extra": 0.2},
        }
    }
    prior_json = tmp_path / "prior.json"
    prior_json.write_text(json.dumps(payload), encoding="utf-8")
    params = load_prior_best_trial_params(prior_json)
    assert params["vol_selector_mode"] == "milp"


def test_run_l4_l3_joint_optuna_requires_l3_4_manifest(tmp_path: Path) -> None:
    """L4-L3-4 未完了時は manifest 不足で失敗すること."""
    with pytest.raises(FileNotFoundError, match="L4-L3-4"):
        run_l4_l3_joint_milp_gate_optuna(
            paths=build_l4_l3_joint_optuna_paths(work_root=tmp_path),
        )
