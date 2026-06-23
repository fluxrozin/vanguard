"""Stage1 preset trial candidates to shadow manifest (dev only, no prod TOML)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_PR_REFERENCE_BANDS,
    PRESET_UI_LABELS,
    PresetReferenceKey,
)
from vanguard.analysis.stage1_l4_gate7d_combo_audit import FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG

logger = structlog.get_logger()

DEFAULT_MANIFEST_PATH = Path("artifacts/monitoring/stage1_deploy_remediation/stage1_l4_production_manifest.json")
DEFAULT_P1_CLOSURE_JSON = Path("artifacts/monitoring/stage1_preset_p1_lane/stage1_preset_p1_lane_closure.json")
DEFAULT_TRIAL_MANIFEST_NAME = "stage1_preset_trial_manifest.json"
P2_COUNCIL_EVIDENCE = "docs/analysis/evidence/stage1_preset_p2_lane_closure_20260620.md"


def _band_pct(key: PresetReferenceKey) -> list[float]:
    low, high = PRESET_PR_REFERENCE_BANDS[key]
    return [round(low * 100.0, 2), round(high * 100.0, 2)]


def build_trial_preset_blocks(p1_closure: dict[str, Any]) -> dict[str, Any]:
    """P1 closure JSON から trial_presets ブロックを組み立てる."""
    steady = cast(dict[str, Any], p1_closure["steady_preset"])
    l4 = cast(dict[str, Any], p1_closure["l4_participation_preset"])
    hybrid_cfg = FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG
    steady_metrics = cast(dict[str, Any], steady["metrics"])
    l4_metrics = cast(dict[str, Any], l4["metrics"])

    return {
        "steady": {
            "ui_label": PRESET_UI_LABELS["steady"],
            "tier": "trial",
            "mode": "shadow_bt_trial",
            "status": "p1_validated",
            "production_toml_auto_apply": False,
            "reference_band_pct": _band_pct("steady"),
            "milp_remediation_path": steady["remediation_config"],
            "psych_profile": steady.get("psych_profile", "v1"),
            "bt_psych_profile": steady.get("bt_psych_profile", "off"),
            "shadow_bt_json": steady["shadow_bt_json"],
            "shadow_bt_run_id": Path(str(steady["shadow_bt_json"])).stem.removeprefix("u4_triple_preset_shadow_bt_"),
            "metrics": {
                "purchase_rate": steady_metrics["purchase_rate"],
                "roi_pct": steady_metrics["roi_pct"],
                "n_bets": steady_metrics["n_bets"],
                "total_profit_jpy": steady_metrics.get("total_profit_jpy"),
            },
            "band_assessment": steady.get("band_assessment"),
            "roi_target_pct": steady.get("roi_target_pct"),
            "council_evidence": P2_COUNCIL_EVIDENCE,
            "note": "FPA016 remediation 正本 · manifest psych v1 (P1 登録ラベル) · BT 再現は bt_psych_profile=off",
        },
        "l4_participation": {
            "ui_label": PRESET_UI_LABELS["l4_participation"],
            "tier": "trial",
            "mode": "gate7d_milp_combo_audit",
            "status": "p1_validated",
            "production_toml_auto_apply": False,
            "reference_band_pct": _band_pct("l4_participation"),
            "frame": l4.get("frame"),
            "hybrid_json": l4["hybrid_json"],
            "gate7d_optuna_json": str(hybrid_cfg.gate7d_optuna_json),
            "gate7d_trial_number": hybrid_cfg.gate7d_trial_number,
            "focus_v7_optuna_json": str(hybrid_cfg.focus_v7_optuna_json),
            "focus_trial_number": hybrid_cfg.focus_trial_number,
            "metrics": {
                "purchase_rate": l4_metrics["purchase_rate"],
                "roi_pct": l4_metrics["roi_pct"],
                "n_bets": l4_metrics["n_bets"],
                "total_profit_jpy": l4_metrics.get("total_profit_jpy"),
            },
            "band_assessment": l4.get("band_assessment"),
            "participation_10pct_met": l4.get("participation_10pct_met"),
            "council_evidence": P2_COUNCIL_EVIDENCE,
            "note": "参戦 10% 超ルート · v3 OOF · 本番 3 枠とは別試験スロット",
        },
    }


def merge_trial_presets_into_manifest(
    manifest: dict[str, Any],
    trial_presets: dict[str, Any],
    *,
    p1_closure_path: Path,
    jaccard: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Merge trial_presets into production manifest without changing presets slots."""
    merged = dict(manifest)
    merged["trial_presets"] = trial_presets
    merged["trial_presets_meta"] = {
        "registered_at": datetime.now(tz=UTC).isoformat(),
        "method": "stage1_preset_trial_manifest_export",
        "production_toml_auto_apply": False,
        "p1_closure_json": str(p1_closure_path),
        "council_evidence": P2_COUNCIL_EVIDENCE,
        "independence_jaccard": jaccard,
        "note": "開発試験スロット · 本番 presets 3 枠は変更しない",
    }
    return merged


def run_preset_trial_manifest_export(
    *,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    p1_closure_path: Path = DEFAULT_P1_CLOSURE_JSON,
    output_manifest_path: Path | None = None,
    write_shadow_copy: bool = True,
) -> dict[str, Any]:
    """P1 成果を shadow manifest に試験登録する."""
    if not manifest_path.is_file():
        msg = f"ベース manifest が無い: {manifest_path}"
        raise FileNotFoundError(msg)
    if not p1_closure_path.is_file():
        msg = f"P1 closure JSON が無い: {p1_closure_path}"
        raise FileNotFoundError(msg)

    base_manifest = cast(dict[str, Any], json.loads(manifest_path.read_text(encoding="utf-8")))
    p1_closure = cast(dict[str, Any], json.loads(p1_closure_path.read_text(encoding="utf-8")))
    trial_presets = build_trial_preset_blocks(p1_closure)
    jaccard = cast(dict[str, Any] | None, p1_closure.get("jaccard_shadow_steady_vs_l4_hybrid"))
    merged = merge_trial_presets_into_manifest(
        base_manifest,
        trial_presets,
        p1_closure_path=p1_closure_path,
        jaccard=jaccard,
    )

    out_path = output_manifest_path or manifest_path.parent / DEFAULT_TRIAL_MANIFEST_NAME
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    shadow_path: Path | None = None
    if write_shadow_copy:
        shadow_path = manifest_path.parent / "stage1_deploy_shadow_pilot_manifest.json"
        shadow_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        logger.info("shadow_manifest_trial_presets_registered", path=str(shadow_path))

    logger.info("preset_trial_manifest_export_complete", path=str(out_path))
    return {
        "trial_manifest_path": str(out_path),
        "shadow_manifest_path": str(shadow_path) if shadow_path else None,
        "base_manifest_path": str(manifest_path),
        "trial_preset_keys": list(trial_presets.keys()),
        "manifest": merged,
    }
