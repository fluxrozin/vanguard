"""L4-WF-L2 — 新 OOF 上 MILP x ゲート joint Optuna (PG-L4-8d 同型)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import ScoringMode
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_V8D_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import (
    DEFAULT_TRIALS,
    run_l4_joint_milp_gate_v8d_optuna,
)
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import build_l4_wf_shift_wf4_paths
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()

WORK_PACKAGE_L2_ID = "L4-WF-L2"
PIPELINE_L2_REVIEW_ID = "20260617_stage1_l4_wf_l2_joint_optuna"
SCENARIO_KEY = "l4_wf_oof_joint_milp_gate_optuna"
DEFAULT_V8D_PRIOR_JSON = DEFAULT_V8D_OUTPUT_ROOT / "full_joint" / "stage1_l4_joint_milp_gate_v8d_optuna.json"
DEFAULT_L2_OUTPUT_ROOT = DEFAULT_WORK_ROOT / "oof_joint_optuna"
DEFAULT_L2_OUTPUT_JSON = "stage1_l4_wf_l2_joint_milp_gate_optuna.json"
OPTUNA_STUDY_NAME = "stage1_l4_wf_l2_joint_milp_gate"


@dataclass(frozen=True, slots=True)
class L4WfL2Paths:
    """L4-WF-L2 の主要パス."""

    work_root: Path
    audit_oof_csv: Path
    l4_milp_cache_root: Path
    wf4_manifest_json: Path
    wf5_manifest_json: Path
    output_root: Path
    optuna_json: Path
    l2_manifest_json: Path


def build_l4_wf_l2_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> L4WfL2Paths:
    """L4-WF-L2 固有パスを組み立てる."""
    wf4_paths = build_l4_wf_shift_wf4_paths(work_root=work_root)
    output_root = work_root / "oof_joint_optuna"
    return L4WfL2Paths(
        work_root=work_root,
        audit_oof_csv=wf4_paths.audit_oof_csv,
        l4_milp_cache_root=wf4_paths.l4_milp_cache_root,
        wf4_manifest_json=wf4_paths.wf4_manifest_json,
        wf5_manifest_json=work_root / "stage1_l4_wf_shift_wf5_manifest.json",
        output_root=output_root,
        optuna_json=output_root / DEFAULT_L2_OUTPUT_JSON,
        l2_manifest_json=work_root / "stage1_l4_wf_l2_joint_optuna_manifest.json",
    )


def format_l4_wf_l2_joint_optuna_command() -> str:
    """L4-WF-L2 Optuna の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-wf-l2-joint-milp-gate-optuna"


def load_v8d_best_trial_params(v8d_json: Path = DEFAULT_V8D_PRIOR_JSON) -> dict[str, Any]:
    """Phase 4 PG-L4-8d のベスト trial params を読み込む."""
    if not v8d_json.is_file():
        msg = f"v8d 先行結果が無い: {v8d_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(v8d_json.read_text(encoding="utf-8"))
    best_trial = payload.get("best_trial")
    if not isinstance(best_trial, dict):
        msg = f"v8d JSON に best_trial が無い: {v8d_json}"
        raise ValueError(msg)
    params = best_trial.get("params")
    if not isinstance(params, dict):
        msg = f"v8d best_trial.params が dict でない: {v8d_json}"
        raise ValueError(msg)
    return cast(dict[str, Any], dict(params))


def _assert_l4_wf_prerequisites(lane_paths: L4WfL2Paths) -> None:
    """L4-WF-4/5 完走と入力ファイルの存在を確認する."""
    for manifest_path, label in (
        (lane_paths.wf4_manifest_json, "L4-WF-4"),
        (lane_paths.wf5_manifest_json, "L4-WF-5"),
    ):
        if not manifest_path.is_file():
            msg = f"{label} manifest が無い: {manifest_path}"
            raise FileNotFoundError(msg)
    if not lane_paths.audit_oof_csv.is_file():
        msg = f"監査 OOF が無い: {lane_paths.audit_oof_csv}"
        raise FileNotFoundError(msg)
    if not (lane_paths.l4_milp_cache_root / "l4_milp_purchased_cache_meta.json").is_file():
        msg = f"L4 MILP キャッシュが無い: {lane_paths.l4_milp_cache_root}"
        raise FileNotFoundError(msg)


def run_l4_wf_l2_joint_milp_gate_optuna(
    *,
    paths: L4WfL2Paths | None = None,
    v8d_prior_json: Path = DEFAULT_V8D_PRIOR_JSON,
    n_trials: int = DEFAULT_TRIALS,
    enqueue_v8d_best: bool = True,
    enqueue_hybrid_warm_start: bool = True,
    scoring_mode: ScoringMode = "hard",
    regenerate_cache: bool = False,
) -> dict[str, Any]:
    """L4-WF-L2 — 新 OOF 上で PG-L4-8d 型 joint Optuna を実行する."""
    lane_paths = paths or build_l4_wf_l2_paths()
    _assert_l4_wf_prerequisites(lane_paths)

    extra_warm_start: list[dict[str, Any]] | None = None
    v8d_best_trial_number: int | None = None
    if enqueue_v8d_best:
        v8d_payload = json.loads(v8d_prior_json.read_text(encoding="utf-8"))
        best_trial = v8d_payload.get("best_trial")
        if isinstance(best_trial, dict):
            number = best_trial.get("number")
            v8d_best_trial_number = int(number) if isinstance(number, int) else None
        extra_warm_start = [load_v8d_best_trial_params(v8d_prior_json)]

    started_at = datetime.now(tz=UTC).isoformat()
    optuna_artifact = run_l4_joint_milp_gate_v8d_optuna(
        oof_path=lane_paths.audit_oof_csv,
        l4_cache_root=lane_paths.l4_milp_cache_root,
        output_root=lane_paths.output_root,
        work_root=lane_paths.output_root / "_work_joint_l2",
        n_trials=n_trials,
        scoring_mode=scoring_mode,
        enqueue_full_warm_start=enqueue_hybrid_warm_start,
        extra_warm_start_trials=extra_warm_start,
        regenerate_cache=regenerate_cache,
    )

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_L2_ID,
        "pipeline_review_id": PIPELINE_L2_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "council_minutes": "docs/analysis/evidence/stage1_l4_wf_level2_oof_milp_council_minutes_20260617.md",
        "notes": [
            "L4-WF-L2 は新 WF OOF 上で PG-L4-8d 型 joint Optuna を実行する。",
            "warm-start: FPA016 ハイブリッド + Phase 4 v8d ベスト trial。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {
            "joint_optuna": {
                "status": "completed",
                "started_at": started_at,
                "finished_at": datetime.now(tz=UTC).isoformat(),
                "n_trials": n_trials,
                "scoring_mode": scoring_mode,
                "tier_s_pass_count": optuna_artifact.get("tier_s_pass_count"),
                "best_trial": optuna_artifact.get("best_trial"),
            },
        },
        "paths": {
            "work_root": str(lane_paths.work_root),
            "audit_oof_csv": str(lane_paths.audit_oof_csv),
            "l4_milp_cache_root": str(lane_paths.l4_milp_cache_root),
            "output_root": str(lane_paths.output_root),
            "optuna_json": str(lane_paths.optuna_json),
            "v8d_prior_json": str(v8d_prior_json),
            "v8d_best_trial_number": v8d_best_trial_number,
        },
        "warm_start": {
            "hybrid_enqueue": enqueue_hybrid_warm_start,
            "v8d_best_enqueue": enqueue_v8d_best,
            "v8d_best_trial_number": v8d_best_trial_number,
        },
        "reproduction": format_l4_wf_l2_joint_optuna_command(),
        "optuna_artifact_path": optuna_artifact.get("json_path"),
    }
    lane_paths.l2_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "l4_wf_l2_joint_optuna_complete",
        manifest=str(lane_paths.l2_manifest_json),
        tier_s_pass_count=optuna_artifact.get("tier_s_pass_count"),
        best_tier=(optuna_artifact.get("best_trial") or {}).get("tier"),
    )
    manifest["manifest_json"] = str(lane_paths.l2_manifest_json)
    manifest["optuna_artifact"] = optuna_artifact
    return manifest
