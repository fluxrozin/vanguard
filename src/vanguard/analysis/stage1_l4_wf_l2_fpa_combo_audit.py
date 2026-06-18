"""L4-WF-L2-3 — 新 OOF 上 L4-WF-L2 Optuna 上位候補 FPA combo 監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    collect_defensive_decouple_purchased,
    defensive_decouple_knobs_from_dict,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import _goal_assessment
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    PresetKey,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FocusConcentrationSpec,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_dict,
)
from vanguard.analysis.stage1_deploy_remediation import (
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_dict,
)
from vanguard.analysis.stage1_l4_gate7d_combo_audit import FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG
from vanguard.analysis.stage1_l4_milp_purchased_cache import load_l4_milp_purchased_cache
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import gate_configs_from_bundle_trial_params
from vanguard.analysis.stage1_l4_tier_s_goals import TierGoalAssessment, assess_tier_goals, describe_l4_tier_s_scoring
from vanguard.analysis.stage1_l4_wf_l2_joint_milp_gate_optuna import build_l4_wf_l2_paths
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import DEFAULT_FPA015_BASELINE_JSON
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT
from vanguard.analysis.stage1_l4_wf_shift_tier_s_audit import (
    FPA016_HYBRID_VARIANT_ID,
    evaluate_fpa015_baseline_variant,
    tier_s_hard_pass,
)
from vanguard.analysis.stage1_l4_wf_shift_tier_s_audit import (
    _run_gate7d_variant as run_wf5_gate7d_variant,
)

logger = structlog.get_logger()

WORK_PACKAGE_L2_3_ID = "L4-WF-L2-3"
PIPELINE_L2_3_REVIEW_ID = "20260617_stage1_l4_wf_l2_fpa_combo"
FPA018_REVIEW_ID = "20260617_u4_production_performance_audit_fpa018_l4_wf_l2_joint"
DEFAULT_L2_OPTUNA_JSON = DEFAULT_WORK_ROOT / "oof_joint_optuna/stage1_l4_joint_milp_gate_v8d_optuna.json"
DEFAULT_FPA_AUDIT_JSON = DEFAULT_WORK_ROOT / "fpa018_l4_wf_l2_joint_combo_audit.json"
DEFAULT_COMPARISON_MD = "fpa018_l4_wf_l2_joint_combo_comparison.md"
DEFAULT_REVIEW_ROOT = Path("docs/review")
PRESET_KEYS: tuple[PresetKey, ...] = ("standard", "focus", "defensive")

REFERENCE_VARIANT_ORDER: tuple[str, ...] = (
    "fpa015_baseline",
    FPA016_HYBRID_VARIANT_ID,
)


@dataclass(frozen=True, slots=True)
class L4WfL2FpaPaths:
    """L4-WF-L2-3 の主要パス."""

    work_root: Path
    audit_oof_csv: Path
    l4_milp_cache_root: Path
    l2_manifest_json: Path
    optuna_json: Path
    variant_output_root: Path
    fpa_audit_json: Path
    l2_3_manifest_json: Path


def build_l4_wf_l2_fpa_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> L4WfL2FpaPaths:
    """L4-WF-L2-3 固有パスを組み立てる."""
    l2_paths = build_l4_wf_l2_paths(work_root=work_root)
    return L4WfL2FpaPaths(
        work_root=work_root,
        audit_oof_csv=l2_paths.audit_oof_csv,
        l4_milp_cache_root=l2_paths.l4_milp_cache_root,
        l2_manifest_json=l2_paths.l2_manifest_json,
        optuna_json=l2_paths.output_root / "stage1_l4_joint_milp_gate_v8d_optuna.json",
        variant_output_root=work_root / "l2_fpa_combo_variants",
        fpa_audit_json=DEFAULT_FPA_AUDIT_JSON,
        l2_3_manifest_json=work_root / "stage1_l4_wf_l2_fpa_combo_manifest.json",
    )


def format_l4_wf_l2_fpa_combo_command() -> str:
    """L4-WF-L2-3 FPA combo 監査の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-wf-l2-fpa-combo-audit"


def _load_optuna_payload(optuna_json: Path) -> dict[str, Any]:
    if not optuna_json.is_file():
        msg = f"L4-WF-L2 Optuna JSON が無い: {optuna_json}"
        raise FileNotFoundError(msg)
    return cast(dict[str, Any], json.loads(optuna_json.read_text(encoding="utf-8")))


def _find_trial_row(payload: dict[str, Any], trial_number: int) -> dict[str, Any]:
    best = payload.get("best_trial")
    if isinstance(best, dict) and int(best.get("number", -1)) == trial_number:
        return cast(dict[str, Any], best)
    for row in payload.get("trial_summaries", []):
        if isinstance(row, dict) and int(row.get("trial", -1)) == trial_number:
            return cast(dict[str, Any], row)
    msg = f"Optuna trial #{trial_number} が JSON に無い"
    raise ValueError(msg)


def select_l2_fpa_candidate_trial_numbers(
    payload: dict[str, Any],
    *,
    max_optuna_candidates: int = 3,
) -> list[int]:
    """L4-WF-L2-2 上位 trial 番号を選ぶ (best · Tier B · score 順)."""
    best_raw = payload.get("best_trial")
    if not isinstance(best_raw, dict):
        msg = "Optuna JSON に best_trial が無い"
        raise ValueError(msg)
    selected: list[int] = [int(best_raw["number"])]
    summaries = [cast(dict[str, Any], row) for row in payload.get("trial_summaries", []) if isinstance(row, dict)]

    for row in summaries:
        if row.get("tier") == "B":
            trial_number = int(row["trial"])
            if trial_number not in selected:
                selected.append(trial_number)

    ranked = sorted(summaries, key=lambda row: float(row.get("score", 0.0)), reverse=True)
    for row in ranked:
        if len(selected) >= max_optuna_candidates:
            break
        trial_number = int(row["trial"])
        if trial_number not in selected:
            selected.append(trial_number)
    return selected


def _gate_configs_from_trial_row(trial_row: dict[str, Any]) -> dict[PresetKey, PresetGateConfig]:
    gate_configs_raw = trial_row.get("gate_configs")
    if isinstance(gate_configs_raw, dict):
        return {
            key: PresetGateConfig.from_dict(cast(dict[str, Any], gate_configs_raw[key]))
            for key in PRESET_KEYS
            if key in gate_configs_raw
        }
    params = trial_row.get("params")
    if not isinstance(params, dict):
        msg = "trial row に gate_configs / params が無い"
        raise ValueError(msg)
    return gate_configs_from_bundle_trial_params(cast(dict[str, Any], params))


def evaluate_l2_joint_trial_combo(
    trial_number: int,
    *,
    payload: dict[str, Any],
    l4_cache_root: Path,
    oof_path: Path,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
) -> dict[str, Any]:
    """L4-WF-L2 Optuna trial を新 OOF 上で FPA 型全窓監査する."""
    trial_row = _find_trial_row(payload, trial_number)
    variant_id = f"l2_optuna_trial_{trial_number}"

    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root / f"_work_{variant_id}",
    )
    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec: FocusConcentrationSpec | None = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )

    volume_raw = trial_row.get("volume_v2_knobs")
    focus_raw = trial_row.get("focus_throttle_knobs")
    defensive_raw = trial_row.get("defensive_decouple_knobs")
    if not all(isinstance(raw, dict) for raw in (volume_raw, focus_raw, defensive_raw)):
        msg = f"trial #{trial_number} の MILP knobs が不完全"
        raise ValueError(msg)

    volume_knobs = volume_v2_knobs_from_dict(cast(dict[str, object], volume_raw))
    focus_knobs = focus_throttle_knobs_from_dict(cast(dict[str, object], focus_raw))
    defensive_knobs = defensive_decouple_knobs_from_dict(cast(dict[str, object], defensive_raw))
    gate_configs = _gate_configs_from_trial_row(trial_row)

    purchased_by_key: dict[PresetKey, Any] = {
        "standard": collect_standard_volume_v2_purchased(
            volume_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=0,
        ),
        "focus": collect_focus_purchased_with_throttle_knobs(
            focus_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            oof_grouped=oof_grouped,
            focus_spec=focus_spec,
            params_toml=params_toml,
            max_races_per_window=0,
        ),
        "defensive": collect_defensive_decouple_purchased(
            defensive_knobs,
            eval_paths=eval_paths,
            supplements=supplements,
            params_toml=params_toml,
            max_races_per_window=0,
        ),
    }
    scoring_baseline = compute_no_gate_baseline_from_cache(load_l4_milp_purchased_cache(l4_cache_root))
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    goals = _goal_assessment(metrics_by_preset, pairwise)
    tier_s = assess_tier_goals(metrics_by_preset, pairwise)
    focus_metrics = metrics_dict.get("focus", {})

    return {
        "variant_id": variant_id,
        "label": f"L4-WF-L2 joint Optuna trial #{trial_number}",
        "lane_id": "L4-WF-L2",
        "optuna_trial_number": trial_number,
        "adoption_tier": tier,
        "objective_score": score,
        "tier_s_assessment": tier_s,
        "tier_s_pass": tier_s_hard_pass(tier_s),
        "goal_assessment": goals,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "optuna_tier": trial_row.get("tier"),
        "optuna_score": trial_row.get("score"),
        "combo_focus_metrics": {
            "overall_recovery_rate_pct": focus_metrics.get("overall_recovery_rate_pct"),
            "year_2025_recovery_rate_pct": focus_metrics.get("year_2025_recovery_rate_pct"),
            "year_2026_ytd_recovery_rate_pct": focus_metrics.get("year_2026_ytd_recovery_rate_pct"),
            "purchase_rate": focus_metrics.get("purchase_rate"),
            "n_bets": focus_metrics.get("n_bets"),
        },
        "fpa015_baseline_json": str(fpa015_baseline_json),
    }


def summarize_l2_fpa_combo_results(variants: list[dict[str, Any]]) -> dict[str, Any]:
    """L4-WF-L2-3 採点サマリ."""
    tier_s_pass_variants = [v["variant_id"] for v in variants if v.get("tier_s_pass") is True]
    hybrid = next((v for v in variants if v.get("variant_id") == FPA016_HYBRID_VARIANT_ID), None)
    best_optuna = next((v for v in variants if str(v.get("variant_id", "")).startswith("l2_optuna_trial_")), None)
    return {
        "tier_s_pass_count": len(tier_s_pass_variants),
        "tier_s_pass_variants": tier_s_pass_variants,
        "stop_condition": "l4_wf_l2_4_candidate" if tier_s_pass_variants else "tier_b_maintain",
        "fpa016_hybrid_reference": {
            "variant_id": FPA016_HYBRID_VARIANT_ID,
            "tier_s_pass": hybrid.get("tier_s_pass") if hybrid else None,
            "adoption_tier": hybrid.get("adoption_tier") if hybrid else None,
            "tier_s_assessment": hybrid.get("tier_s_assessment") if hybrid else None,
        },
        "l2_optuna_best_reference": {
            "variant_id": best_optuna.get("variant_id") if best_optuna else None,
            "tier_s_pass": best_optuna.get("tier_s_pass") if best_optuna else None,
            "adoption_tier": best_optuna.get("adoption_tier") if best_optuna else None,
            "optuna_trial_number": best_optuna.get("optuna_trial_number") if best_optuna else None,
        },
    }


def write_fpa018_comparison_md(
    *,
    review_dir: Path,
    variants: list[dict[str, Any]],
    summary: dict[str, Any],
    optuna_json: Path,
) -> Path:
    """FPA018 横並び比較表を review 配下に書き出す."""
    review_dir.mkdir(parents=True, exist_ok=True)
    path = review_dir / DEFAULT_COMPARISON_MD
    lines = [
        "# FPA018 — L4-WF-L2 joint Optuna 上位候補 combo 横並び",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{FPA018_REVIEW_ID}` |",
        f"| Optuna 正本 | `{optuna_json}` |",
        f"| tier_s pass | **{summary.get('tier_s_pass_count', 0)}** |",
        "",
        "## variant 比較",
        "",
        "| variant | Tier | tier_s | focus 2025 | focus overall |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for variant in variants:
        focus = variant.get("combo_focus_metrics") or variant.get("per_preset_metrics", {}).get("focus", {})
        y2025 = focus.get("year_2025_recovery_rate_pct")
        overall = focus.get("overall_recovery_rate_pct")
        y2025_text = f"{float(y2025):.1f}%" if isinstance(y2025, (int, float)) else "—"
        overall_text = f"{float(overall):.1f}%" if isinstance(overall, (int, float)) else "—"
        lines.append(
            f"| {variant.get('variant_id')} | {variant.get('adoption_tier', '—')} | "
            f"{'✅' if variant.get('tier_s_pass') else '❌'} | {y2025_text} | {overall_text} |"
        )
    lines.extend(
        [
            "",
            "## 再現",
            "",
            "```bash",
            format_l4_wf_l2_fpa_combo_command(),
            "```",
            "",
            "**本番 TOML 自動反映禁止**",
            "",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _assert_l2_optuna_complete(l2_manifest_path: Path) -> dict[str, Any]:
    if not l2_manifest_path.is_file():
        msg = f"L4-WF-L2 manifest が無い: {l2_manifest_path}"
        raise FileNotFoundError(msg)
    manifest = cast(dict[str, Any], json.loads(l2_manifest_path.read_text(encoding="utf-8")))
    joint = manifest.get("steps", {}).get("joint_optuna", {})
    if not isinstance(joint, dict) or joint.get("status") != "completed":
        msg = "L4-WF-L2-2 未完了のため L4-WF-L2-3 を開始できない"
        raise ValueError(msg)
    return manifest


def run_l4_wf_l2_fpa_combo_pipeline(
    *,
    paths: L4WfL2FpaPaths | None = None,
    optuna_json: Path | None = None,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    max_optuna_candidates: int = 3,
    include_references: bool = True,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
) -> dict[str, Any]:
    """L4-WF-L2-3 — Optuna 上位候補 + 参照 variant の FPA combo 監査."""
    lane_paths = paths or build_l4_wf_l2_fpa_paths()
    _assert_l2_optuna_complete(lane_paths.l2_manifest_json)

    resolved_optuna = optuna_json or lane_paths.optuna_json
    payload = _load_optuna_payload(resolved_optuna)
    candidate_trials = select_l2_fpa_candidate_trial_numbers(
        payload,
        max_optuna_candidates=max_optuna_candidates,
    )

    lane_paths.variant_output_root.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(tz=UTC).isoformat()
    variants: list[dict[str, Any]] = []

    if include_references:
        variants.append(
            evaluate_fpa015_baseline_variant(
                l4_cache_root=lane_paths.l4_milp_cache_root,
                fpa015_baseline_json=fpa015_baseline_json,
            )
        )
        hybrid_manifest = run_wf5_gate7d_variant(
            FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
            l4_cache_root=lane_paths.l4_milp_cache_root,
            oof_path=lane_paths.audit_oof_csv,
            output_root=lane_paths.variant_output_root / FPA016_HYBRID_VARIANT_ID,
            fpa015_baseline_json=fpa015_baseline_json,
        )
        variants.append(
            {
                "variant_id": hybrid_manifest.get("variant_id", FPA016_HYBRID_VARIANT_ID),
                "label": hybrid_manifest.get("label"),
                "adoption_tier": hybrid_manifest.get("adoption_tier"),
                "objective_score": hybrid_manifest.get("objective_score"),
                "tier_s_assessment": hybrid_manifest.get("tier_s_assessment"),
                "tier_s_pass": tier_s_hard_pass(cast(TierGoalAssessment, hybrid_manifest.get("tier_s_assessment"))),
                "per_preset_metrics": hybrid_manifest.get("per_preset_metrics"),
                "pairwise_stats": hybrid_manifest.get("pairwise_stats"),
                "combo_focus_metrics": hybrid_manifest.get("combo_focus_metrics"),
            }
        )

    for trial_number in candidate_trials:
        logger.info("l4_wf_l2_fpa_variant_start", trial_number=trial_number)
        result = evaluate_l2_joint_trial_combo(
            trial_number,
            payload=payload,
            l4_cache_root=lane_paths.l4_milp_cache_root,
            oof_path=lane_paths.audit_oof_csv,
            work_root=lane_paths.variant_output_root,
            fpa015_baseline_json=fpa015_baseline_json,
        )
        variant_json = lane_paths.variant_output_root / f"{result['variant_id']}.json"
        variant_json.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        result["json_path"] = str(variant_json)
        variants.append(result)
        logger.info(
            "l4_wf_l2_fpa_variant_complete",
            variant_id=result["variant_id"],
            tier_s_pass=result.get("tier_s_pass"),
            adoption_tier=result.get("adoption_tier"),
        )

    summary = summarize_l2_fpa_combo_results(variants)
    review_dir = review_output_root / FPA018_REVIEW_ID
    comparison_md = write_fpa018_comparison_md(
        review_dir=review_dir,
        variants=variants,
        summary=summary,
        optuna_json=resolved_optuna,
    )

    fpa_artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": FPA018_REVIEW_ID,
        "method": "fpa018_l4_wf_l2_joint_combo_audit",
        "optuna_json": str(resolved_optuna),
        "candidate_trials": candidate_trials,
        "variants": variants,
        "summary": summary,
        "comparison_md": str(comparison_md),
        "reproduction": format_l4_wf_l2_fpa_combo_command(),
        "note": "L4-WF-L2-3 · 本番 TOML 自動反映禁止",
    }
    lane_paths.fpa_audit_json.write_text(
        json.dumps(fpa_artifact, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_L2_3_ID,
        "pipeline_review_id": PIPELINE_L2_3_REVIEW_ID,
        "fpa018_review_id": FPA018_REVIEW_ID,
        "scoring": describe_l4_tier_s_scoring(),
        "notes": [
            "L4-WF-L2-3 は L4-WF-L2 Optuna 上位候補を FPA 型全窓監査する。",
            "参照として FPA015 正本 · FPA016 ハイブリッドを含む。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {
            "fpa_combo_audit": {
                "status": "completed",
                "started_at": started_at,
                "finished_at": datetime.now(tz=UTC).isoformat(),
                "candidate_trials": candidate_trials,
                "variants": variants,
                "summary": summary,
            },
        },
        "paths": {
            "work_root": str(lane_paths.work_root),
            "optuna_json": str(resolved_optuna),
            "fpa_audit_json": str(lane_paths.fpa_audit_json),
            "variant_output_root": str(lane_paths.variant_output_root),
            "comparison_md": str(comparison_md),
        },
        "reproduction": format_l4_wf_l2_fpa_combo_command(),
    }
    lane_paths.l2_3_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "l4_wf_l2_fpa_combo_complete",
        manifest=str(lane_paths.l2_3_manifest_json),
        tier_s_pass_count=summary["tier_s_pass_count"],
        stop_condition=summary["stop_condition"],
    )
    manifest["manifest_json"] = str(lane_paths.l2_3_manifest_json)
    manifest["fpa_artifact"] = fpa_artifact
    return manifest
