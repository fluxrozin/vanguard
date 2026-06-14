"""Stage1 deploy PG-6 shadow pilot 設定 export."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_deploy_fpa014_pg9_standard_redesign_audit import load_pg9_trial_bundle
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import _find_trial_record
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    DeployRemediationConfig,
    deploy_remediation_to_dict,
    load_deploy_remediation_config,
    save_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    knobs_to_volume_v2_remediation_config,
    remediation_standard_block_extended,
    volume_v2_knobs_from_dict,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_remediation")
DEFAULT_PG9_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_standard_redesign_fullwindow_hard/standard_redesign_optuna.json"
)
DEFAULT_JOINT_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_gates_joint_optuna.json"
)
DEFAULT_FOCUS_MILP_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_preset_participation_alignment/deploy_remediation_config_pg8_stage1_focus.json"
)
DEFAULT_DEFENSIVE_MILP_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_pg7_defensive.json"
)
DEFAULT_MANIFEST_NAME = "stage1_deploy_shadow_pilot_manifest.json"
DEFAULT_PG9_EXPORT_NAME = "deploy_remediation_config_pg9_t7_standard_pilot.json"
DEFAULT_FOCUS_EXPORT_NAME = "deploy_remediation_config_shadow_focus_joint_v24_pilot.json"

PG9_TRIAL_NUMBER = 7
JOINT_FOCUS_GATE_TRIAL = 24
DEFENSIVE_REFERENCE_TRIAL = 17


def _gate_config_from_joint_trial(payload: dict[str, Any], trial_number: int, preset: str) -> dict[str, Any]:
    """joint Optuna JSON から preset ゲート設定を取り出す."""
    record = _find_trial_record(payload, trial_number)
    gate_configs = record.get("gate_configs")
    if not isinstance(gate_configs, dict):
        best = payload.get("best_trial")
        if isinstance(best, dict) and int(best.get("number", -1)) == trial_number:
            gate_configs = best.get("gate_configs")
    if not isinstance(gate_configs, dict):
        msg = f"trial #{trial_number} に gate_configs が無い"
        raise ValueError(msg)
    preset_gate = gate_configs.get(preset)
    if not isinstance(preset_gate, dict):
        msg = f"trial #{trial_number} に gate_configs.{preset} が無い"
        raise ValueError(msg)
    return cast(dict[str, Any], preset_gate)


def export_pg9_standard_pilot_remediation(
    *,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    trial_number: int = PG9_TRIAL_NUMBER,
    focus_milp_config_path: Path = DEFAULT_FOCUS_MILP_CONFIG,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    output_path: Path,
) -> Path:
    """PG-9 trial の標準 MILP ノブを remediation JSON へ export する."""
    knobs_raw, _gate, meta = load_pg9_trial_bundle(pg9_optuna_json, trial_number=trial_number)
    knobs = volume_v2_knobs_from_dict(knobs_raw)
    base = load_deploy_remediation_config(focus_milp_config_path)
    cfg = knobs_to_volume_v2_remediation_config(knobs, base=base, oof_path=oof_path)
    cfg = DeployRemediationConfig(
        focus=cfg.focus,
        standard=cfg.standard,
        defensive=cfg.defensive,
        calibrated_oof_path=oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes=(
            f"PG-6 shadow pilot · PG-9 trial #{trial_number} standard MILP · source={pg9_optuna_json} · meta={meta}"
        ),
    )
    payload = deploy_remediation_to_dict(cfg)
    standard_block = remediation_standard_block_extended(knobs)
    payload["standard"] = standard_block
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("pg9_standard_pilot_remediation_exported", path=str(output_path), trial=trial_number)
    return output_path


def export_focus_pilot_remediation(
    *,
    focus_milp_config_path: Path = DEFAULT_FOCUS_MILP_CONFIG,
    output_path: Path,
) -> Path:
    """利益最大 pilot 用 MILP 正本 (PG-8 focus throttle) を export する."""
    cfg = load_deploy_remediation_config(focus_milp_config_path)
    cfg = DeployRemediationConfig(
        focus=cfg.focus,
        standard=cfg.standard,
        defensive=cfg.defensive,
        calibrated_oof_path=cfg.calibrated_oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes="PG-6 shadow pilot · focus MILP = PG-8 stage1 focus throttle · gate = joint #24 (manifest)",
    )
    save_deploy_remediation_config(output_path, cfg)
    return output_path


def build_shadow_pilot_manifest(
    *,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    joint_optuna_json: Path = DEFAULT_JOINT_OPTUNA_JSON,
    pg9_remediation_path: Path,
    focus_remediation_path: Path,
    defensive_milp_config_path: Path = DEFAULT_DEFENSIVE_MILP_CONFIG,
    pg9_trial: int = PG9_TRIAL_NUMBER,
    joint_focus_gate_trial: int = JOINT_FOCUS_GATE_TRIAL,
) -> dict[str, Any]:
    """shadow pilot 正本マニフェストを組み立てる."""
    _knobs_raw, standard_gate, pg9_meta = load_pg9_trial_bundle(pg9_optuna_json, trial_number=pg9_trial)
    joint_payload = cast(dict[str, Any], json.loads(joint_optuna_json.read_text(encoding="utf-8")))
    focus_gate = _gate_config_from_joint_trial(joint_payload, joint_focus_gate_trial, "focus")

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "stage1_deploy_shadow_pilot_manifest",
        "status": "approved_tier_c_pilot",
        "production_toml_auto_apply": False,
        "council_evidence": {
            "pack": "docs/analysis/evidence/stage1_deploy_pg6_council_pack_20260615.md",
            "minutes": "docs/analysis/evidence/stage1_deploy_pg6_council_minutes_20260615.md",
            "adoption_proposal": "docs/analysis/evidence/stage1_deploy_pg6_adoption_proposal_20260615.md",
        },
        "presets": {
            "standard": {
                "ui_label": "標準(堅実)",
                "tier": "C",
                "mode": "shadow_pilot",
                "milp_remediation_path": str(pg9_remediation_path),
                "postpurchase_gate": {
                    "source": "pg9_optuna",
                    "json_path": str(pg9_optuna_json),
                    "trial_number": pg9_trial,
                    "config": standard_gate.to_dict(),
                },
                "audit_review_id": "20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7",
                "audit_task": "analysis:fpa014-deploy-pg9-standard-redesign-audit",
                "meta": pg9_meta,
            },
            "focus": {
                "ui_label": "利益最大",
                "tier": "C",
                "mode": "shadow_pilot",
                "milp_remediation_path": str(focus_remediation_path),
                "postpurchase_gate": {
                    "source": "joint_optuna",
                    "json_path": str(joint_optuna_json),
                    "trial_number": joint_focus_gate_trial,
                    "preset_key": "focus",
                    "config": focus_gate,
                },
                "audit_review_id": "20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates",
                "audit_task": (
                    "analysis:fpa013-deploy-combined-remediation-audit -- --gate-source joint --joint-gates-trial 24"
                ),
            },
            "defensive": {
                "ui_label": "別券種",
                "tier": "reference",
                "mode": "hold_pg7_decouple",
                "milp_remediation_path": str(defensive_milp_config_path),
                "postpurchase_gate": None,
                "note": f"PG-7 trial #{DEFENSIVE_REFERENCE_TRIAL} MILP 参照 · gate #64 不採用",
            },
        },
        "reproduction": {
            "export": "uv run task analysis:export-stage1-deploy-shadow-pilot-config",
            "fpa014": (
                "uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- "
                "--review-id 20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7"
            ),
            "fpa013b": (
                "uv run task analysis:fpa013-deploy-combined-remediation-audit -- "
                "--gate-source joint --joint-gates-trial 24 --pg7-gate-trial 64 "
                "--review-id 20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates"
            ),
        },
    }


def run_shadow_pilot_export(
    *,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    joint_optuna_json: Path = DEFAULT_JOINT_OPTUNA_JSON,
    focus_milp_config_path: Path = DEFAULT_FOCUS_MILP_CONFIG,
    defensive_milp_config_path: Path = DEFAULT_DEFENSIVE_MILP_CONFIG,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    pg9_export_name: str = DEFAULT_PG9_EXPORT_NAME,
    focus_export_name: str = DEFAULT_FOCUS_EXPORT_NAME,
    manifest_name: str = DEFAULT_MANIFEST_NAME,
) -> dict[str, Any]:
    """PG-6 shadow pilot export を一括実行する."""
    output_root.mkdir(parents=True, exist_ok=True)
    pg9_path = output_root / pg9_export_name
    focus_path = output_root / focus_export_name
    manifest_path = output_root / manifest_name

    export_pg9_standard_pilot_remediation(
        pg9_optuna_json=pg9_optuna_json,
        trial_number=PG9_TRIAL_NUMBER,
        focus_milp_config_path=focus_milp_config_path,
        oof_path=oof_path,
        output_path=pg9_path,
    )
    export_focus_pilot_remediation(
        focus_milp_config_path=focus_milp_config_path,
        output_path=focus_path,
    )
    manifest = build_shadow_pilot_manifest(
        pg9_optuna_json=pg9_optuna_json,
        joint_optuna_json=joint_optuna_json,
        pg9_remediation_path=pg9_path,
        focus_remediation_path=focus_path,
        defensive_milp_config_path=defensive_milp_config_path,
    )
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("shadow_pilot_export_complete", manifest=str(manifest_path))

    return {
        "pg9_remediation_path": str(pg9_path),
        "focus_remediation_path": str(focus_path),
        "manifest_path": str(manifest_path),
        "manifest": manifest,
    }
