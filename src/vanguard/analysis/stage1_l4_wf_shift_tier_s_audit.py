"""L4-WF-5 — 新 OOF 上 MILP/ゲート Tier S 再監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_l4_fpa015_audit import DEFAULT_L4_GATE_OUTPUT_ROOT
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
    FPA015_GATE7D_COMBO_CONFIG,
    Gate7dComboConfig,
    run_gate7d_combo_audit,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import load_l4_milp_purchased_cache
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    FOCUS69_SWAP_CONFIG,
    Phase3MilpSwapComboConfig,
    run_phase3_milp_swap_fpa015_combo_audit,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import load_l4_postpurchase_best_gate_bundle
from vanguard.analysis.stage1_l4_tier_s_goals import TierGoalAssessment, assess_tier_goals, describe_l4_tier_s_scoring
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import (
    DEFAULT_FPA015_BASELINE_JSON,
    build_l4_wf_shift_wf4_paths,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()

WORK_PACKAGE_WF5_ID = "L4-WF-5"
PIPELINE_WF5_REVIEW_ID = "20260617_stage1_l4_wf_shift_wf5"
FPA016_HYBRID_VARIANT_ID = "focus69_gate7d21_hybrid"

WF5_VARIANT_ORDER: tuple[str, ...] = (
    "fpa015_baseline",
    FPA016_HYBRID_VARIANT_ID,
    "fpa015_gate7d_best",
    "focus69_gate38",
)


@dataclass(frozen=True, slots=True)
class L4WfShiftWf5Paths:
    """L4-WF-5 の主要パス."""

    work_root: Path
    audit_oof_csv: Path
    l4_milp_cache_root: Path
    wf4_manifest_json: Path
    wf5_manifest_json: Path
    variant_output_root: Path


def build_l4_wf_shift_wf5_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> L4WfShiftWf5Paths:
    """L4-WF-5 固有パスを組み立てる."""
    wf4_paths = build_l4_wf_shift_wf4_paths(work_root=work_root)
    return L4WfShiftWf5Paths(
        work_root=work_root,
        audit_oof_csv=wf4_paths.audit_oof_csv,
        l4_milp_cache_root=wf4_paths.l4_milp_cache_root,
        wf4_manifest_json=wf4_paths.wf4_manifest_json,
        wf5_manifest_json=work_root / "stage1_l4_wf_shift_wf5_manifest.json",
        variant_output_root=work_root / "wf5_tier_s_variants",
    )


def tier_s_hard_pass(assessment: TierGoalAssessment) -> bool:
    """tier_s hard — G-ROI · G-YEAR · G-PR · G-CORR 全達."""
    return bool(assessment["g_roi"] and assessment["g_year"] and assessment["g_pr"] and assessment["g_corr"])


def evaluate_fpa015_baseline_variant(
    *,
    l4_cache_root: Path,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
) -> dict[str, Any]:
    """FPA015 本番正本 (PG-L4-4 ゲート + FPA015 MILP) を新 OOF キャッシュで評価する."""
    gate_configs, gate_meta = load_l4_postpurchase_best_gate_bundle(l4_gate_output_root)
    purchased_by_key = load_l4_milp_purchased_cache(l4_cache_root)
    scoring_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        scoring_baseline=scoring_baseline,
    )
    tier_s = assess_tier_goals(metrics_by_preset, pairwise)
    return {
        "variant_id": "fpa015_baseline",
        "label": "FPA015 本番正本 (PG-L4-4 ゲート)",
        "adoption_tier": tier,
        "objective_score": score,
        "tier_s_assessment": tier_s,
        "tier_s_pass": tier_s_hard_pass(tier_s),
        "per_preset_metrics": _metrics_to_dict(metrics_by_preset),
        "pairwise_stats": pairwise,
        "gate_bundle_meta": gate_meta,
        "fpa015_baseline_json": str(fpa015_baseline_json),
    }


def _run_gate7d_variant(
    config: Gate7dComboConfig,
    *,
    l4_cache_root: Path,
    oof_path: Path,
    output_root: Path,
    fpa015_baseline_json: Path,
) -> dict[str, Any]:
    manifest = run_gate7d_combo_audit(
        config,
        l4_cache_root=l4_cache_root,
        oof_path=oof_path,
        fpa015_baseline_json=fpa015_baseline_json,
        output_root=output_root,
        work_root=output_root / f"_work_{config.variant_id}",
    )
    tier_s_raw = manifest.get("tier_s_assessment", {})
    if not isinstance(tier_s_raw, dict):
        msg = f"tier_s_assessment が無い: {config.variant_id}"
        raise ValueError(msg)
    tier_s = cast(TierGoalAssessment, tier_s_raw)
    return {
        "variant_id": config.variant_id,
        "label": config.label,
        "adoption_tier": manifest.get("adoption_tier"),
        "objective_score": manifest.get("objective_score"),
        "tier_s_assessment": tier_s,
        "tier_s_pass": tier_s_hard_pass(tier_s),
        "per_preset_metrics": manifest.get("per_preset_metrics"),
        "pairwise_stats": manifest.get("pairwise_stats"),
        "json_path": manifest.get("json_path"),
        "combo_focus_metrics": manifest.get("combo_focus_metrics"),
        "delta_focus_vs_fpa015": manifest.get("delta_focus_vs_fpa015"),
    }


def _run_phase3_swap_variant(
    config: Phase3MilpSwapComboConfig,
    *,
    l4_cache_root: Path,
    oof_path: Path,
    output_root: Path,
    fpa015_baseline_json: Path,
) -> dict[str, Any]:
    manifest = run_phase3_milp_swap_fpa015_combo_audit(
        config,
        l4_cache_root=l4_cache_root,
        oof_path=oof_path,
        fpa015_baseline_json=fpa015_baseline_json,
        output_root=output_root,
        work_root=output_root / f"_work_{config.variant_id}",
    )
    tier_s_raw = manifest.get("tier_s_assessment", {})
    if not isinstance(tier_s_raw, dict):
        msg = f"tier_s_assessment が無い: {config.variant_id}"
        raise ValueError(msg)
    tier_s = cast(TierGoalAssessment, tier_s_raw)
    return {
        "variant_id": config.variant_id,
        "label": config.label,
        "adoption_tier": manifest.get("adoption_tier"),
        "objective_score": manifest.get("objective_score"),
        "tier_s_assessment": tier_s,
        "tier_s_pass": tier_s_hard_pass(tier_s),
        "per_preset_metrics": manifest.get("per_preset_metrics"),
        "pairwise_stats": manifest.get("pairwise_stats"),
        "json_path": manifest.get("json_path"),
        "combo_focus_metrics": manifest.get("combo_focus_metrics"),
        "delta_focus_vs_fpa015": manifest.get("delta_focus_vs_fpa015"),
    }


def _assert_wf4_complete(wf4_manifest_path: Path) -> dict[str, Any]:
    if not wf4_manifest_path.is_file():
        msg = f"L4-WF-4 manifest が無い: {wf4_manifest_path}"
        raise FileNotFoundError(msg)
    manifest = cast(dict[str, Any], json.loads(wf4_manifest_path.read_text(encoding="utf-8")))
    fpa_step = manifest.get("steps", {}).get("fpa_audit", {})
    if not isinstance(fpa_step, dict) or fpa_step.get("status") not in {"completed", "skipped"}:
        msg = "L4-WF-4 FPA 監査未完了のため L4-WF-5 を開始できない"
        raise ValueError(msg)
    return manifest


def summarize_wf5_tier_s_results(variants: list[dict[str, Any]]) -> dict[str, Any]:
    """variant 結果から tier_s 採点サマリを作る."""
    tier_s_pass_variants = [v["variant_id"] for v in variants if v.get("tier_s_pass") is True]
    hybrid = next((v for v in variants if v.get("variant_id") == FPA016_HYBRID_VARIANT_ID), None)
    return {
        "tier_s_pass_count": len(tier_s_pass_variants),
        "tier_s_pass_variants": tier_s_pass_variants,
        "stop_condition": "l4_wf_6_candidate" if tier_s_pass_variants else "tier_b_maintain",
        "fpa016_hybrid_reference": {
            "variant_id": FPA016_HYBRID_VARIANT_ID,
            "tier_s_pass": hybrid.get("tier_s_pass") if hybrid else None,
            "adoption_tier": hybrid.get("adoption_tier") if hybrid else None,
            "tier_s_assessment": hybrid.get("tier_s_assessment") if hybrid else None,
        },
    }


def run_l4_wf_wf5_pipeline(
    *,
    paths: L4WfShiftWf5Paths | None = None,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    variant_ids: tuple[str, ...] = WF5_VARIANT_ORDER,
) -> dict[str, Any]:
    """L4-WF-5 — 新 OOF 上で FPA016 主要 variant を tier_s hard 採点する."""
    lane_paths = paths or build_l4_wf_shift_wf5_paths()
    _assert_wf4_complete(lane_paths.wf4_manifest_json)
    if not lane_paths.audit_oof_csv.is_file():
        msg = f"監査 OOF が無い: {lane_paths.audit_oof_csv}"
        raise FileNotFoundError(msg)
    if not (lane_paths.l4_milp_cache_root / "l4_milp_purchased_cache_meta.json").is_file():
        msg = f"L4 MILP キャッシュが無い: {lane_paths.l4_milp_cache_root}"
        raise FileNotFoundError(msg)

    lane_paths.variant_output_root.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(tz=UTC).isoformat()
    variants: list[dict[str, Any]] = []

    for variant_id in variant_ids:
        logger.info("l4_wf_wf5_variant_start", variant_id=variant_id)
        if variant_id == "fpa015_baseline":
            result = evaluate_fpa015_baseline_variant(
                l4_cache_root=lane_paths.l4_milp_cache_root,
                l4_gate_output_root=l4_gate_output_root,
                fpa015_baseline_json=fpa015_baseline_json,
            )
        elif variant_id == FPA016_HYBRID_VARIANT_ID:
            result = _run_gate7d_variant(
                FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
                l4_cache_root=lane_paths.l4_milp_cache_root,
                oof_path=lane_paths.audit_oof_csv,
                output_root=lane_paths.variant_output_root / FPA016_HYBRID_VARIANT_ID,
                fpa015_baseline_json=fpa015_baseline_json,
            )
        elif variant_id == "fpa015_gate7d_best":
            result = _run_gate7d_variant(
                FPA015_GATE7D_COMBO_CONFIG,
                l4_cache_root=lane_paths.l4_milp_cache_root,
                oof_path=lane_paths.audit_oof_csv,
                output_root=lane_paths.variant_output_root / "fpa015_gate7d_best",
                fpa015_baseline_json=fpa015_baseline_json,
            )
        elif variant_id == "focus69_gate38":
            result = _run_phase3_swap_variant(
                FOCUS69_SWAP_CONFIG,
                l4_cache_root=lane_paths.l4_milp_cache_root,
                oof_path=lane_paths.audit_oof_csv,
                output_root=lane_paths.variant_output_root / "focus69_gate38",
                fpa015_baseline_json=fpa015_baseline_json,
            )
        else:
            msg = f"未対応 variant_id: {variant_id}"
            raise ValueError(msg)
        variants.append(result)
        logger.info(
            "l4_wf_wf5_variant_complete",
            variant_id=variant_id,
            tier_s_pass=result.get("tier_s_pass"),
            adoption_tier=result.get("adoption_tier"),
        )

    summary = summarize_wf5_tier_s_results(variants)
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_WF5_ID,
        "pipeline_review_id": PIPELINE_WF5_REVIEW_ID,
        "scoring": describe_l4_tier_s_scoring(),
        "notes": [
            "L4-WF-5 は新 OOF 上で FPA016 主要 variant を tier_s hard 採点する。",
            "大規模 Optuna は別合議 — 本 WP では既知ゲート/MILP 組合せのみ。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {
            "tier_s_audit": {
                "status": "completed",
                "started_at": started_at,
                "finished_at": datetime.now(tz=UTC).isoformat(),
                "variant_ids": list(variant_ids),
                "variants": variants,
                "summary": summary,
            },
        },
        "paths": {
            "work_root": str(lane_paths.work_root),
            "audit_oof_csv": str(lane_paths.audit_oof_csv),
            "l4_milp_cache_root": str(lane_paths.l4_milp_cache_root),
            "variant_output_root": str(lane_paths.variant_output_root),
            "fpa015_baseline_json": str(fpa015_baseline_json),
            "v3_oof_reference": str(DEFAULT_CALIBRATED_V3_OOF),
        },
    }
    lane_paths.wf5_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "l4_wf_wf5_pipeline_complete",
        manifest=str(lane_paths.wf5_manifest_json),
        tier_s_pass_count=summary["tier_s_pass_count"],
        stop_condition=summary["stop_condition"],
    )
    manifest["manifest_json"] = str(lane_paths.wf5_manifest_json)
    return manifest
