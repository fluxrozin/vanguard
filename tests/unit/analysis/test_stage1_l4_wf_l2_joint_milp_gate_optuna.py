"""L4-WF-L2 joint Optuna の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_l4_wf_l2_joint_milp_gate_optuna import (
    build_l4_wf_l2_paths,
    format_l4_wf_l2_joint_optuna_command,
    load_v8d_best_trial_params,
)


def test_format_l4_wf_l2_joint_optuna_command() -> None:
    """再現コマンドに task 名が含まれること."""
    cmd = format_l4_wf_l2_joint_optuna_command()
    assert "analysis:stage1-l4-wf-l2-joint-milp-gate-optuna" in cmd


def test_build_l4_wf_l2_paths() -> None:
    """L4-WF-L2 パスが work_root 配下に揃うこと."""
    paths = build_l4_wf_l2_paths(work_root=Path("artifacts/monitoring/stage1_l4_wf"))
    assert paths.l2_manifest_json.name == "stage1_l4_wf_l2_joint_optuna_manifest.json"
    assert paths.output_root.name == "oof_joint_optuna"
    assert paths.audit_oof_csv.name == "oof_deploy_calibrated_l4_wf_for_audit.csv"


def test_load_v8d_best_trial_params(tmp_path: Path) -> None:
    """v8d JSON から best trial params を読めること."""
    payload = {
        "best_trial": {
            "number": 42,
            "params": {"vol_selector_mode": "milp", "foc_min_eri_extra": 0.1},
        }
    }
    v8d_json = tmp_path / "v8d.json"
    v8d_json.write_text(json.dumps(payload), encoding="utf-8")
    params = load_v8d_best_trial_params(v8d_json)
    assert params["vol_selector_mode"] == "milp"
    assert params["foc_min_eri_extra"] == 0.1
