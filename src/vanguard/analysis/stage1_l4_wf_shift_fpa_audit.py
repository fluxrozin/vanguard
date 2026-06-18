"""L4-WF-4 — 4961 窓 MILP キャッシュ再生成 + FPA 再監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.stage1_deploy_calibration import (
    DEPLOY_CALIBRATED_COLUMN,
    build_deploy_calibrated_audit_csv,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_fpa015_audit import (
    DEFAULT_L4_GATE_OUTPUT_ROOT,
    DEFAULT_REVIEW_ROOT,
    format_fpa015_audit_command,
    run_l4_fpa015_audit,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import build_l4_milp_purchased_cache
from vanguard.analysis.stage1_l4_phase1_capability import (
    EXPECTED_AUDIT_RACES,
    PHASE0_BASELINE_2025_ROI_PCT,
    evaluate_rescore_gate,
)
from vanguard.analysis.stage1_l4_wf_shift_calibration import build_l4_wf_shift_wf3_paths
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()

WORK_PACKAGE_WF4_ID = "L4-WF-4"
PIPELINE_WF4_REVIEW_ID = "20260617_stage1_l4_wf_shift_wf4"
FPA017_REVIEW_ID = "20260617_u4_production_performance_audit_fpa017_l4_wf_shift"
DEFAULT_FPA015_BASELINE_JSON = Path("artifacts/monitoring/stage1_l4_fpa015_audit/fpa015_l4_milp_gates_audit.json")
YTD_DEGRADATION_TOLERANCE_PT = 5.0
ROI_IMPROVEMENT_THRESHOLD_PT = 3.0


@dataclass(frozen=True, slots=True)
class L4WfShiftWf4Paths:
    """L4-WF-4 の主要パス."""

    work_root: Path
    calibrated_csv: Path
    audit_oof_csv: Path
    l4_milp_cache_root: Path
    fpa_audit_json: Path
    wf3_manifest_json: Path
    wf4_manifest_json: Path


def build_l4_wf_shift_wf4_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> L4WfShiftWf4Paths:
    """L4-WF-4 固有パスを組み立てる."""
    wf3_paths = build_l4_wf_shift_wf3_paths(work_root=work_root)
    return L4WfShiftWf4Paths(
        work_root=work_root,
        calibrated_csv=wf3_paths.calibrated_csv,
        audit_oof_csv=work_root / "oof_deploy_calibrated_l4_wf_for_audit.csv",
        l4_milp_cache_root=work_root / "l4_milp_purchased_cache",
        fpa_audit_json=work_root / "fpa017_l4_wf_shift_audit.json",
        wf3_manifest_json=wf3_paths.wf3_manifest_json,
        wf4_manifest_json=work_root / "stage1_l4_wf_shift_wf4_manifest.json",
    )


def _metric_pct(metrics: dict[str, Any], field: str) -> float | None:
    value = metrics.get(field)
    return float(value) if isinstance(value, (int, float)) else None


def _load_fpa015_baseline_metrics(
    path: Path = DEFAULT_FPA015_BASELINE_JSON,
) -> dict[PresetKey, dict[str, float | None]]:
    if not path.is_file():
        msg = f"FPA015 baseline JSON が無い: {path}"
        raise FileNotFoundError(msg)
    payload = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
    per_preset = payload.get("per_preset_metrics", {})
    if not isinstance(per_preset, dict):
        msg = "FPA015 baseline per_preset_metrics が不正"
        raise ValueError(msg)
    out: dict[PresetKey, dict[str, float | None]] = {}
    for preset_key in ("standard", "focus", "defensive"):
        block = per_preset.get(preset_key)
        if not isinstance(block, dict):
            continue
        out[preset_key] = {
            "overall": _metric_pct(block, "overall_recovery_rate_pct"),
            "year_2025": _metric_pct(block, "year_2025_recovery_rate_pct"),
            "year_2026_ytd": _metric_pct(block, "year_2026_ytd_recovery_rate_pct"),
        }
    return out


def evaluate_l4_wf_adoption_criteria(
    per_preset_metrics: dict[str, Any],
    *,
    phase0_baseline_2025: dict[PresetKey, float] = PHASE0_BASELINE_2025_ROI_PCT,
    fpa015_baseline: dict[PresetKey, dict[str, float | None]] | None = None,
) -> dict[str, Any]:
    """L4-WF-4 出口の採用判定を評価する."""
    baseline = fpa015_baseline or _load_fpa015_baseline_metrics()
    roi_deltas: list[dict[str, Any]] = []
    year_2025_non_inferior: list[str] = []
    year_2025_degraded: list[str] = []
    improvements: list[str] = []
    degradations_2026: list[str] = []

    for preset_key in ("standard", "focus", "defensive"):
        block = per_preset_metrics.get(preset_key)
        if not isinstance(block, dict):
            continue
        y2025 = _metric_pct(block, "year_2025_recovery_rate_pct")
        y2026 = _metric_pct(block, "year_2026_ytd_recovery_rate_pct")
        overall = _metric_pct(block, "overall_recovery_rate_pct")
        phase0 = phase0_baseline_2025[preset_key]
        base = baseline.get(preset_key, {})
        base_overall = base.get("overall")
        if y2025 is not None:
            if y2025 >= phase0:
                year_2025_non_inferior.append(preset_key)
            else:
                year_2025_degraded.append(preset_key)
        if isinstance(base_overall, (int, float)) and overall is not None:
            delta = overall - float(base_overall)
            roi_deltas.append(
                {
                    "preset_key": preset_key,
                    "delta_vs_fpa015_overall_pct": delta,
                    "overall_recovery_rate_pct": overall,
                    "fpa015_overall_recovery_rate_pct": base_overall,
                }
            )
            if delta >= ROI_IMPROVEMENT_THRESHOLD_PT:
                improvements.append(preset_key)
        if y2026 is not None and overall is not None and y2026 < overall - YTD_DEGRADATION_TOLERANCE_PT:
            degradations_2026.append(preset_key)

    gate_2025_non_inferior = len(year_2025_degraded) == 0
    gate_improvement = len(improvements) >= 1 or (
        bool(roi_deltas) and all(d["delta_vs_fpa015_overall_pct"] >= 0 for d in roi_deltas)
    )
    gate_2026_ytd = len(degradations_2026) == 0
    return {
        "gate_2025_non_inferior_vs_phase0": {
            "pass": gate_2025_non_inferior,
            "non_inferior_presets": year_2025_non_inferior,
            "degraded_presets": year_2025_degraded,
        },
        "gate_improvement_or_non_inferior_overall": {
            "pass": gate_improvement,
            "improved_presets_plus_3pt": improvements,
            "roi_deltas_vs_fpa015_overall": roi_deltas,
        },
        "gate_2026_ytd_within_5pt": {
            "pass": gate_2026_ytd,
            "degraded_presets": degradations_2026,
            "tolerance_pt": YTD_DEGRADATION_TOLERANCE_PT,
        },
        "pass": gate_2025_non_inferior and gate_improvement and gate_2026_ytd,
    }


def _assert_wf3_complete(wf3_manifest_path: Path) -> dict[str, Any]:
    if not wf3_manifest_path.is_file():
        msg = f"L4-WF-3 manifest が無い: {wf3_manifest_path}"
        raise FileNotFoundError(msg)
    manifest = cast(dict[str, Any], json.loads(wf3_manifest_path.read_text(encoding="utf-8")))
    steps = manifest.get("steps", {})
    if not isinstance(steps, dict):
        msg = "L4-WF-3 manifest steps が不正"
        raise ValueError(msg)
    calibrated = steps.get("calibrated_oof", {})
    if not isinstance(calibrated, dict) or calibrated.get("status") != "completed":
        msg = "L4-WF-3 校正 CSV 未完了のため L4-WF-4 を開始できない"
        raise ValueError(msg)
    return manifest


def prepare_l4_wf_audit_oof(
    *,
    calibrated_csv: Path,
    audit_oof_csv: Path,
) -> dict[str, Any]:
    """校正済み CSV から性能監査入力 CSV を生成する."""
    if not calibrated_csv.is_file():
        msg = f"校正 CSV が無い: {calibrated_csv}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(calibrated_csv)
    if DEPLOY_CALIBRATED_COLUMN not in frame.columns:
        msg = f"校正列が無い: {DEPLOY_CALIBRATED_COLUMN}"
        raise ValueError(msg)
    if DEPLOY_PROBA_COLUMN not in frame.columns and "pred_proba_deploy" in frame.columns:
        frame = frame.rename(columns={"pred_proba_deploy": DEPLOY_PROBA_COLUMN})
    stats = build_deploy_calibrated_audit_csv(src_path=calibrated_csv, dst_path=audit_oof_csv)
    scoped = pd.read_csv(audit_oof_csv)
    scoped["race_date"] = pd.to_datetime(scoped["race_date"], errors="coerce")
    rescore_gate = evaluate_rescore_gate(scoped, expected_races=EXPECTED_AUDIT_RACES)
    return {
        "audit_oof_csv": str(audit_oof_csv),
        "audit_csv_stats": stats,
        "performance_window": {"start": PERFORMANCE_TEST_START, "end": PERFORMANCE_TEST_END},
        "rescore_gate": rescore_gate,
    }


def run_l4_wf_wf4_pipeline(
    *,
    paths: L4WfShiftWf4Paths | None = None,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    skip_milp_cache: bool = False,
    skip_fpa_audit: bool = False,
    fpa_review_id: str = FPA017_REVIEW_ID,
) -> dict[str, Any]:
    """L4-WF-4 — MILP キャッシュ再生成 + FPA 再監査パイプライン."""
    lane_paths = paths or build_l4_wf_shift_wf4_paths()
    _assert_wf3_complete(lane_paths.wf3_manifest_json)
    lane_paths.work_root.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(tz=UTC).isoformat()
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_WF4_ID,
        "pipeline_review_id": PIPELINE_WF4_REVIEW_ID,
        "fpa017_review_id": fpa_review_id,
        "notes": [
            "L4-WF-4 は新 OOF 上で L4 MILP キャッシュ再生成 + FPA015 型監査。",
            "MILP/ゲート再探索は L4-WF-5。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {},
    }

    manifest["steps"]["audit_oof"] = prepare_l4_wf_audit_oof(
        calibrated_csv=lane_paths.calibrated_csv,
        audit_oof_csv=lane_paths.audit_oof_csv,
    )
    rescore_gate = manifest["steps"]["audit_oof"]["rescore_gate"]
    if not rescore_gate.get("pass"):
        msg = f"性能窓 rescore ゲート未達: {rescore_gate}"
        raise ValueError(msg)

    if skip_milp_cache and (lane_paths.l4_milp_cache_root / "l4_milp_purchased_cache_meta.json").is_file():
        manifest["steps"]["milp_cache"] = {
            "status": "skipped",
            "cache_root": str(lane_paths.l4_milp_cache_root),
        }
    else:
        milp_meta = build_l4_milp_purchased_cache(
            output_root=lane_paths.l4_milp_cache_root,
            oof_path=lane_paths.audit_oof_csv,
            remediation_config_path=remediation_config_path,
            work_root=lane_paths.work_root / "_work_l4_milp_cache",
        )
        manifest["steps"]["milp_cache"] = {
            "status": "completed",
            "started_at": started_at,
            "finished_at": datetime.now(tz=UTC).isoformat(),
            **milp_meta,
        }

    if skip_fpa_audit and lane_paths.fpa_audit_json.is_file():
        fpa_result = cast(dict[str, Any], json.loads(lane_paths.fpa_audit_json.read_text(encoding="utf-8")))
        manifest["steps"]["fpa_audit"] = {"status": "skipped", "json_path": str(lane_paths.fpa_audit_json)}
    else:
        fpa_result = run_l4_fpa015_audit(
            l4_cache_root=lane_paths.l4_milp_cache_root,
            l4_gate_output_root=l4_gate_output_root,
            oof_path=lane_paths.audit_oof_csv,
            remediation_config_path=remediation_config_path,
            output_root=lane_paths.work_root,
            review_output_root=review_output_root,
            review_id=fpa_review_id,
            skip_audit_export=False,
        )
        json_path = Path(str(fpa_result.get("json_path", lane_paths.fpa_audit_json)))
        if json_path.is_file() and json_path != lane_paths.fpa_audit_json:
            lane_paths.fpa_audit_json.write_text(json_path.read_text(encoding="utf-8"), encoding="utf-8")
        elif "per_preset_metrics" in fpa_result:
            lane_paths.fpa_audit_json.write_text(
                json.dumps(fpa_result, ensure_ascii=False, indent=2, default=str) + "\n",
                encoding="utf-8",
            )
        manifest["steps"]["fpa_audit"] = {
            "status": "completed",
            "review_id": fpa_review_id,
            "review_dir": fpa_result.get("review_dir"),
            "json_path": str(lane_paths.fpa_audit_json),
            "adoption_tier": fpa_result.get("adoption_tier"),
            "goal_assessment": fpa_result.get("goal_assessment"),
            "command": format_fpa015_audit_command(review_id=fpa_review_id),
        }

    per_preset = cast(dict[str, Any], fpa_result.get("per_preset_metrics", {}))
    adoption = evaluate_l4_wf_adoption_criteria(
        per_preset,
        fpa015_baseline=_load_fpa015_baseline_metrics(fpa015_baseline_json),
    )
    manifest["steps"]["adoption_criteria"] = adoption
    manifest["paths"] = {
        "work_root": str(lane_paths.work_root),
        "calibrated_csv": str(lane_paths.calibrated_csv),
        "audit_oof_csv": str(lane_paths.audit_oof_csv),
        "l4_milp_cache_root": str(lane_paths.l4_milp_cache_root),
        "fpa_audit_json": str(lane_paths.fpa_audit_json),
        "fpa015_baseline_json": str(fpa015_baseline_json),
    }
    lane_paths.wf4_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "l4_wf_wf4_pipeline_complete",
        manifest=str(lane_paths.wf4_manifest_json),
        adoption_pass=adoption["pass"],
    )
    manifest["manifest_json"] = str(lane_paths.wf4_manifest_json)
    return manifest
