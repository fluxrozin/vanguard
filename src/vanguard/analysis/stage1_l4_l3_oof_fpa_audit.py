"""L4-L3-4 — 統合 OOF deploy · 校正 · FPA 再監査."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    DEFAULT_L3_WORK_ROOT,
    PIPELINE_L3_REVIEW_ID,
    SCENARIO_KEY,
)
from vanguard.analysis.stage1_l4_l3_h1_h5_ablation_retrain import _hypothesis_completed
from vanguard.analysis.stage1_l4_l3_integrated_feature_retrain import DEFAULT_INTEGRATED_MANIFEST
from vanguard.analysis.stage1_l4_wf_shift_calibration import (
    build_l4_wf_shift_wf3_paths,
    run_l4_wf_wf3_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import (
    build_l4_wf_shift_wf4_paths,
    run_l4_wf_wf4_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_oof_deploy import (
    build_l4_wf_shift_paths,
    run_l4_wf_wf2_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import L4WfShiftPaths

logger = structlog.get_logger()

WORK_PACKAGE_L3_4_ID = "L4-L3-4"
INTEGRATED_RUN_ID = "integrated"
DEFAULT_L3_4_MANIFEST = "stage1_l4_l3_oof_fpa_audit_manifest.json"
FPA019_REVIEW_ID = "20260618_u4_production_performance_audit_fpa019_l4_l3_integrated"
DEFAULT_FPA019_AUDIT_JSON = DEFAULT_L3_WORK_ROOT / "fpa019_l4_l3_integrated_audit.json"


def format_l4_l3_oof_fpa_audit_command() -> str:
    """L4-L3-4 パイプラインの再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-oof-fpa-audit"


def build_l4_l3_integrated_lane_paths(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
) -> L4WfShiftPaths:
    """L4-L3 統合 run を L4-WF レーン paths として組み立てる."""
    integrated_root = work_root / "runs" / INTEGRATED_RUN_ID
    return build_l4_wf_shift_paths(work_root=integrated_root)


def _assert_l4_l3_integrated_prerequisites(
    *,
    work_root: Path,
    integrated_paths: L4WfShiftPaths,
) -> None:
    integrated_manifest = work_root / DEFAULT_INTEGRATED_MANIFEST
    if not integrated_manifest.is_file():
        msg = f"L4-L3-3 manifest が無い: {integrated_manifest}"
        raise FileNotFoundError(msg)
    if not _hypothesis_completed(integrated_paths.work_root):
        msg = f"L4-L3-3 統合 WF 未完了: {integrated_paths.work_root}"
        raise FileNotFoundError(msg)
    if not integrated_paths.predictions_csv.is_file():
        msg = f"統合 OOF predictions が無い: {integrated_paths.predictions_csv}"
        raise FileNotFoundError(msg)


def run_l4_l3_oof_fpa_audit_pipeline(
    *,
    work_root: Path = DEFAULT_L3_WORK_ROOT,
    skip_rescore: bool = False,
    skip_milp_cache: bool = False,
    skip_fpa_audit: bool = False,
    resume_rescore: bool = True,
) -> dict[str, Any]:
    """L4-L3-4 — rescore · 校正 · MILP キャッシュ · FPA 再監査."""
    integrated_paths = build_l4_l3_integrated_lane_paths(work_root=work_root)
    _assert_l4_l3_integrated_prerequisites(work_root=work_root, integrated_paths=integrated_paths)
    integrated_root = integrated_paths.work_root

    wf2_manifest = run_l4_wf_wf2_pipeline(
        paths=integrated_paths,
        skip_rescore=skip_rescore,
        resume=resume_rescore,
        require_column_alignment=False,
    )
    gates = wf2_manifest.get("steps", {}).get("gates", {})
    if not isinstance(gates, dict) or not gates.get("pass"):
        msg = f"L4-L3 rescore ゲート未達: {gates}"
        raise ValueError(msg)

    wf3_paths = build_l4_wf_shift_wf3_paths(work_root=integrated_root)
    wf3_manifest = run_l4_wf_wf3_pipeline(paths=wf3_paths)

    wf4_paths = replace(
        build_l4_wf_shift_wf4_paths(work_root=integrated_root),
        fpa_audit_json=DEFAULT_FPA019_AUDIT_JSON,
    )
    wf4_manifest = run_l4_wf_wf4_pipeline(
        paths=wf4_paths,
        skip_milp_cache=skip_milp_cache,
        skip_fpa_audit=skip_fpa_audit,
        review_output_root=Path("docs/review"),
        fpa_review_id=FPA019_REVIEW_ID,
    )

    artifact: dict[str, Any] = {
        "work_package_id": WORK_PACKAGE_L3_4_ID,
        "pipeline_review_id": PIPELINE_L3_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "fpa019_review_id": FPA019_REVIEW_ID,
        "integrated_run_root": str(integrated_root),
        "steps": {
            "wf2_rescore": wf2_manifest,
            "wf3_calibration": wf3_manifest,
            "wf4_fpa_audit": wf4_manifest,
        },
        "paths": {
            "work_root": str(work_root),
            "audit_oof_csv": str(wf4_paths.audit_oof_csv),
            "l4_milp_cache_root": str(wf4_paths.l4_milp_cache_root),
            "fpa_audit_json": str(wf4_paths.fpa_audit_json),
            "integrated_manifest": str(work_root / DEFAULT_INTEGRATED_MANIFEST),
        },
        "adoption_criteria": wf4_manifest.get("steps", {}).get("adoption_criteria"),
        "reproduce_command": format_l4_l3_oof_fpa_audit_command(),
    }
    manifest_path = work_root / DEFAULT_L3_4_MANIFEST
    manifest_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["manifest_json"] = str(manifest_path)
    logger.info(
        "l4_l3_oof_fpa_audit_complete",
        manifest=str(manifest_path),
        adoption_pass=(artifact.get("adoption_criteria") or {}).get("pass"),
    )
    return artifact
