"""stage1_deploy_fpa013_combined_remediation_audit の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    COMBINED_CACHE_FILENAMES,
    FPA013_REVIEW_ID,
    assemble_combined_from_component_caches,
    build_fpa013_gate_bundle,
    format_fpa013_audit_command,
    load_joint_optuna_gate_bundle,
)


def test_format_fpa013_audit_command_includes_review_id() -> None:
    """再現コマンドに review_id が含まれること."""
    cmd = format_fpa013_audit_command(review_id=FPA013_REVIEW_ID)
    assert FPA013_REVIEW_ID in cmd
    assert "fpa013-deploy-combined-remediation-audit" in cmd


def test_assemble_combined_returns_none_when_cache_missing(tmp_path: Path) -> None:
    """コンポーネント CSV が無いとき assemble が None を返すこと."""
    result = assemble_combined_from_component_caches(
        volume_v2_cache_root=tmp_path / "volume_v2",
        pg7_cache_root=tmp_path / "pg7",
    )
    assert result is None


def test_build_fpa013_gate_bundle_from_minimal_json(tmp_path: Path) -> None:
    """最小 JSON からゲート束を組み立てられること."""
    pg7_payload = {
        "best_trial": {
            "number": 3,
            "defensive_gate_config": {
                "exclude_odds_under_3": False,
                "exclude_odds_3_5": False,
                "exclude_odds_5_10": False,
                "exclude_odds_10_20": False,
                "exclude_odds_20_plus": False,
                "halt_month_07": False,
                "halt_month_08": False,
                "halt_month_09": False,
                "halt_month_10": False,
                "stake_scale_month_07": 1.0,
                "stake_scale_month_08": 1.0,
                "stake_scale_month_09": 1.0,
                "stake_scale_month_10": 1.0,
                "apply_mode": "global",
            },
        }
    }
    pg7_path = tmp_path / "pg7_gate.json"
    pg7_path.write_text(json.dumps(pg7_payload), encoding="utf-8")

    pg3_payload = {
        "best_trial": {
            "number": 89,
            "gate_configs": {
                "standard": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
                "focus": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
                "defensive": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
            },
        }
    }
    pg3_path = tmp_path / "pg3.json"
    pg3_path.write_text(json.dumps(pg3_payload), encoding="utf-8")

    configs, meta = build_fpa013_gate_bundle(
        pg7_gate_recovery_json=pg7_path,
        pg3_volume_v2_optuna_json=pg3_path,
        pg3_gate_trial_number=89,
    )
    assert configs["defensive"].apply_mode == "global"
    assert configs["standard"].apply_mode == "global"
    assert meta["pg3_gate_trial"] == 89
    assert meta["pg7_gate_trial"] == 3


def test_combined_cache_filenames_cover_three_presets() -> None:
    """3 プリセット分のキャッシュ名が定義されていること."""
    assert set(COMBINED_CACHE_FILENAMES.keys()) == {"standard", "focus", "defensive"}


def test_load_joint_optuna_gate_bundle_from_minimal_json(tmp_path: Path) -> None:
    """joint Optuna JSON から standard+focus ゲートを読み込めること."""
    payload = {
        "best_trial": {
            "number": 24,
            "gate_configs": {
                "standard": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
                "focus": {
                    "exclude_odds_under_3": True,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
            },
        }
    }
    json_path = tmp_path / "joint.json"
    json_path.write_text(json.dumps(payload), encoding="utf-8")
    configs, meta = load_joint_optuna_gate_bundle(json_path, trial_number=24)
    assert configs["standard"].apply_mode == "global"
    assert configs["focus"].exclude_odds_under_3 is True
    assert meta["number"] == 24


def test_build_fpa013_gate_bundle_joint_source(tmp_path: Path) -> None:
    """gate_source=joint_v2_gates で PG-7 守備 + joint standard/focus を束ねられること."""
    pg7_payload = {
        "best_trial": {
            "number": 64,
            "defensive_gate_config": {
                "exclude_odds_under_3": False,
                "exclude_odds_3_5": False,
                "exclude_odds_5_10": False,
                "exclude_odds_10_20": False,
                "exclude_odds_20_plus": False,
                "halt_month_07": False,
                "halt_month_08": False,
                "halt_month_09": False,
                "halt_month_10": False,
                "stake_scale_month_07": 1.0,
                "stake_scale_month_08": 1.0,
                "stake_scale_month_09": 1.0,
                "stake_scale_month_10": 1.0,
                "apply_mode": "global",
            },
        }
    }
    pg7_path = tmp_path / "pg7_gate.json"
    pg7_path.write_text(json.dumps(pg7_payload), encoding="utf-8")

    joint_payload = {
        "best_trial": {
            "number": 24,
            "gate_configs": {
                "standard": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
                "focus": {
                    "exclude_odds_under_3": False,
                    "exclude_odds_3_5": False,
                    "exclude_odds_5_10": False,
                    "exclude_odds_10_20": False,
                    "exclude_odds_20_plus": False,
                    "halt_month_07": False,
                    "halt_month_08": False,
                    "halt_month_09": False,
                    "halt_month_10": False,
                    "stake_scale_month_07": 1.0,
                    "stake_scale_month_08": 1.0,
                    "stake_scale_month_09": 1.0,
                    "stake_scale_month_10": 1.0,
                    "apply_mode": "global",
                },
            },
        }
    }
    joint_path = tmp_path / "joint.json"
    joint_path.write_text(json.dumps(joint_payload), encoding="utf-8")

    configs, meta = build_fpa013_gate_bundle(
        pg7_gate_recovery_json=pg7_path,
        gate_source="joint_v2_gates",
        joint_gates_optuna_json=joint_path,
        joint_gates_trial_number=24,
        pg7_gate_trial_number=64,
    )
    assert meta["gate_source"] == "joint_v2_gates"
    assert meta["joint_gates_trial"] == 24
    assert meta["pg7_gate_trial"] == 64
    assert set(configs.keys()) == {"standard", "focus", "defensive"}
