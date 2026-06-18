"""Stage1 L4 PG-L4-6: FPA015 Tier B 本番 remediation / manifest export."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_PG7_DECOUPLE_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    knobs_to_defensive_remediation_config,
    remediation_defensive_block_extended,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PresetKey,
    knobs_to_focus_remediation_config,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    DeployRemediationConfig,
    deploy_remediation_to_dict,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    knobs_to_volume_v2_remediation_config,
    remediation_standard_block_extended,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_OPTUNA_JSON,
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_OPTUNA_JSON,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_OPTUNA_JSON,
    DEFAULT_PG7_TRIAL_NUMBER,
    load_l4_focus_trial_throttle_knobs,
    load_l4_standard_trial_volume_knobs,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    load_l4_postpurchase_best_gate_bundle,
)

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_remediation")
DEFAULT_FOCUS_MILP_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_preset_participation_alignment/deploy_remediation_config_pg8_stage1_focus.json"
)
DEFAULT_L4_EXPORT_NAME = "deploy_remediation_config_l4_fpa015_tier_b.json"
DEFAULT_PRODUCTION_CONFIG_NAME = "deploy_remediation_config.json"
DEFAULT_MANIFEST_NAME = "stage1_l4_production_manifest.json"
DEFAULT_SHADOW_MANIFEST_NAME = "stage1_deploy_shadow_pilot_manifest.json"

COUNCIL_EVIDENCE = {
    "pack": "docs/analysis/evidence/stage1_l4_fpa015_production_council_pack_20260615.md",
    "minutes": "docs/analysis/evidence/stage1_l4_fpa015_production_council_minutes_20260615.md",
    "adoption_proposal": "docs/analysis/evidence/stage1_l4_fpa015_production_adoption_proposal_20260615.md",
}


def build_l4_production_remediation_config(
    *,
    l4_standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    l4_standard_trial_number: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    l4_focus_optuna_json: Path = DEFAULT_L4_FOCUS_OPTUNA_JSON,
    l4_focus_trial_number: int = DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    focus_milp_config_path: Path = DEFAULT_FOCUS_MILP_CONFIG,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
) -> tuple[DeployRemediationConfig, dict[str, Any]]:
    """L4 FPA015 Tier B の MILP ノブを 3 枠統合 remediation に組み立てる."""
    volume_knobs, std_meta = load_l4_standard_trial_volume_knobs(
        l4_standard_optuna_json,
        trial_number=l4_standard_trial_number,
    )
    focus_knobs, foc_meta = load_l4_focus_trial_throttle_knobs(
        l4_focus_optuna_json,
        trial_number=l4_focus_trial_number,
    )
    pg7_knobs, pg7_meta = load_defensive_decouple_best_knobs(
        pg7_optuna_json,
        trial_number=pg7_trial_number,
    )

    base = load_deploy_remediation_config(focus_milp_config_path)
    if base.focus is None:
        msg = f"focus ブロックが無い: {focus_milp_config_path}"
        raise ValueError(msg)
    focus_spec = base.focus.focus_spec

    cfg = knobs_to_volume_v2_remediation_config(volume_knobs, base=base, oof_path=oof_path)
    cfg = knobs_to_focus_remediation_config(focus_knobs, base=cfg, focus_spec=focus_spec)
    cfg = knobs_to_defensive_remediation_config(pg7_knobs, base=cfg, oof_path=oof_path)

    notes = (
        "PG-L4-6 production Tier B · "
        f"standard=PG-L4-1 #{l4_standard_trial_number} · "
        f"focus=PG-L4-2 #{l4_focus_trial_number} · "
        f"defensive=PG-7 #{pg7_trial_number} · "
        "gates=PG-L4-4 (manifest)"
    )
    cfg = DeployRemediationConfig(
        focus=cfg.focus,
        standard=cfg.standard,
        defensive=cfg.defensive,
        calibrated_oof_path=oof_path,
        generated_at=datetime.now(tz=UTC).isoformat(),
        notes=notes,
    )
    meta: dict[str, Any] = {
        "standard": std_meta,
        "focus": foc_meta,
        "defensive": pg7_meta,
        "milp_reference": {
            "standard": {
                "source": "PG-L4-1",
                "optuna_json": str(l4_standard_optuna_json),
                "trial_number": l4_standard_trial_number,
            },
            "focus": {
                "source": "PG-L4-2",
                "optuna_json": str(l4_focus_optuna_json),
                "trial_number": l4_focus_trial_number,
            },
            "defensive": {
                "source": "PG-7 decouple",
                "optuna_json": str(pg7_optuna_json),
                "trial_number": pg7_trial_number,
            },
        },
    }
    return cfg, meta


def remediation_payload_with_extended_blocks(
    cfg: DeployRemediationConfig,
    *,
    l4_standard_optuna_json: Path,
    l4_standard_trial_number: int,
    pg7_optuna_json: Path,
    pg7_trial_number: int,
) -> dict[str, object]:
    """拡張 standard / defensive ブロック付き remediation dict を組み立てる."""
    volume_knobs, _ = load_l4_standard_trial_volume_knobs(
        l4_standard_optuna_json,
        trial_number=l4_standard_trial_number,
    )
    pg7_knobs, _ = load_defensive_decouple_best_knobs(
        pg7_optuna_json,
        trial_number=pg7_trial_number,
    )
    payload = deploy_remediation_to_dict(cfg)
    payload["standard"] = remediation_standard_block_extended(volume_knobs)
    payload["defensive"] = remediation_defensive_block_extended(pg7_knobs)
    return payload


def build_l4_production_manifest(
    *,
    remediation_path: Path,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    gate_configs: dict[PresetKey, PresetGateConfig],
    gate_meta: dict[str, Any],
    milp_meta: dict[str, Any],
) -> dict[str, Any]:
    """L4 FPA015 Tier B 本番 manifest を組み立てる."""
    trial_numbers = gate_meta.get("trial_numbers", {})
    json_paths = gate_meta.get("json_paths", {})

    def _preset_block(key: PresetKey, ui_label: str, tier: str, milp_source: str, milp_trial: int) -> dict[str, Any]:
        gate_cfg = gate_configs[key]
        return {
            "ui_label": ui_label,
            "tier": tier,
            "mode": "production_tier_b",
            "milp_remediation_path": str(remediation_path),
            "milp_trial": {
                "source": milp_source,
                "trial_number": milp_trial,
            },
            "postpurchase_gate": {
                "source": "l4_postpurchase_gate_optuna",
                "json_path": str(json_paths.get(key, "")),
                "trial_number": int(trial_numbers.get(key, -1)),
                "config": gate_cfg.to_dict(),
            },
            "audit_review_id": "20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates",
            "audit_task": "analysis:stage1-l4-fpa015-audit",
        }

    milp_ref = milp_meta.get("milp_reference", {})
    std_ref = milp_ref.get("standard", {})
    foc_ref = milp_ref.get("focus", {})
    def_ref = milp_ref.get("defensive", {})

    single_tiers = gate_meta.get("single_preset_tiers", {})

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "stage1_l4_production_manifest",
        "status": "approved_tier_b_production",
        "production_toml_auto_apply": False,
        "supersedes": {
            "shadow_pilot_manifest": (
                "artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json"
            ),
            "council": "docs/analysis/evidence/stage1_deploy_pg6_council_minutes_20260615.md",
            "note": "PG-6 Tier C shadow remediation を L4 FPA015 Tier B に置換",
        },
        "council_evidence": COUNCIL_EVIDENCE,
        "adoption_tier": "B",
        "presets": {
            "standard": _preset_block(
                "standard",
                "標準(堅実)",
                str(single_tiers.get("standard", "C")),
                str(std_ref.get("source", "PG-L4-1")),
                int(std_ref.get("trial_number", DEFAULT_L4_STANDARD_TRIAL_NUMBER)),
            ),
            "focus": _preset_block(
                "focus",
                "利益最大",
                str(single_tiers.get("focus", "B")),
                str(foc_ref.get("source", "PG-L4-2")),
                int(foc_ref.get("trial_number", DEFAULT_L4_FOCUS_TRIAL_NUMBER)),
            ),
            "defensive": _preset_block(
                "defensive",
                "別券種",
                str(single_tiers.get("defensive", "B")),
                str(def_ref.get("source", "PG-7 decouple")),
                int(def_ref.get("trial_number", DEFAULT_PG7_TRIAL_NUMBER)),
            ),
        },
        "reproduction": {
            "export": "uv run task analysis:export-stage1-l4-production-config",
            "fpa015": "uv run task analysis:stage1-l4-fpa015-audit",
            "milp_cache": "uv run task analysis:stage1-l4-milp-purchased-cache",
            "gate_optuna": "uv run task analysis:stage1-l4-postpurchase-gate-optuna -- --trials 80 --preset all",
        },
    }


def run_l4_production_export(
    *,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    l4_standard_optuna_json: Path = DEFAULT_L4_STANDARD_OPTUNA_JSON,
    l4_standard_trial_number: int = DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    l4_focus_optuna_json: Path = DEFAULT_L4_FOCUS_OPTUNA_JSON,
    l4_focus_trial_number: int = DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_DECOUPLE_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    focus_milp_config_path: Path = DEFAULT_FOCUS_MILP_CONFIG,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    l4_export_name: str = DEFAULT_L4_EXPORT_NAME,
    production_config_name: str = DEFAULT_PRODUCTION_CONFIG_NAME,
    manifest_name: str = DEFAULT_MANIFEST_NAME,
    update_shadow_manifest: bool = True,
) -> dict[str, Any]:
    """L4 FPA015 Tier B 本番 remediation / manifest を export する."""
    output_root.mkdir(parents=True, exist_ok=True)
    l4_export_path = output_root / l4_export_name
    production_path = output_root / production_config_name
    manifest_path = output_root / manifest_name

    cfg, milp_meta = build_l4_production_remediation_config(
        l4_standard_optuna_json=l4_standard_optuna_json,
        l4_standard_trial_number=l4_standard_trial_number,
        l4_focus_optuna_json=l4_focus_optuna_json,
        l4_focus_trial_number=l4_focus_trial_number,
        pg7_optuna_json=pg7_optuna_json,
        pg7_trial_number=pg7_trial_number,
        focus_milp_config_path=focus_milp_config_path,
        oof_path=oof_path,
    )
    payload = remediation_payload_with_extended_blocks(
        cfg,
        l4_standard_optuna_json=l4_standard_optuna_json,
        l4_standard_trial_number=l4_standard_trial_number,
        pg7_optuna_json=pg7_optuna_json,
        pg7_trial_number=pg7_trial_number,
    )

    for path in (l4_export_path, production_path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    gate_configs, gate_meta = load_l4_postpurchase_best_gate_bundle(l4_gate_output_root)
    manifest = build_l4_production_manifest(
        remediation_path=production_path,
        l4_gate_output_root=l4_gate_output_root,
        gate_configs=gate_configs,
        gate_meta=gate_meta,
        milp_meta=milp_meta,
    )
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if update_shadow_manifest:
        shadow_path = output_root / DEFAULT_SHADOW_MANIFEST_NAME
        shadow_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        logger.info("shadow_manifest_superseded", path=str(shadow_path))

    logger.info(
        "l4_production_export_complete",
        l4_export=str(l4_export_path),
        production=str(production_path),
        manifest=str(manifest_path),
    )

    return {
        "l4_export_path": str(l4_export_path),
        "production_config_path": str(production_path),
        "manifest_path": str(manifest_path),
        "manifest": manifest,
        "gate_meta": gate_meta,
        "milp_meta": milp_meta,
    }
