"""L4-L3-5 — 統合 OOF 上 MILP x ゲート joint Optuna (L4-WF-L2 同型)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import ScoringMode
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import (
    DEFAULT_OUTPUT_JSON as DEFAULT_V8D_OUTPUT_JSON,
)
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import (
    DEFAULT_TRIALS,
    run_l4_joint_milp_gate_v8d_optuna,
)
from vanguard.analysis.stage1_l4_l3_feature_ablation import (
    DEFAULT_L3_WORK_ROOT,
    PIPELINE_L3_REVIEW_ID,
)
from vanguard.analysis.stage1_l4_l3_oof_fpa_audit import (
    DEFAULT_L3_4_MANIFEST,
    INTEGRATED_RUN_ID,
)
from vanguard.analysis.stage1_l4_wf_l2_joint_milp_gate_optuna import (
    DEFAULT_V8D_PRIOR_JSON,
    load_v8d_best_trial_params,
)
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import build_l4_wf_shift_wf4_paths

logger = structlog.get_logger()

WORK_PACKAGE_L3_5_ID = "L4-L3-5"
PIPELINE_L3_5_REVIEW_ID = "20260618_stage1_l4_l3_joint_optuna"
SCENARIO_KEY = "l4_l3_joint_milp_gate_optuna"
DEFAULT_L3_OUTPUT_ROOT_NAME = "oof_joint_optuna"
DEFAULT_L3_MANIFEST = "stage1_l4_l3_joint_optuna_manifest.json"
DEFAULT_L4_WF_L2_PRIOR_JSON = Path(
    "artifacts/monitoring/stage1_l4_wf/oof_joint_optuna/stage1_l4_joint_milp_gate_v8d_optuna.json"
)


@dataclass(frozen=True, slots=True)
class L4L3JointOptunaPaths:
    """L4-L3-5 の主要パス."""

    work_root: Path
    integrated_root: Path
    audit_oof_csv: Path
    l4_milp_cache_root: Path
    l3_4_manifest_json: Path
    output_root: Path
    optuna_json: Path
    l3_manifest_json: Path


def build_l4_l3_joint_optuna_paths(*, work_root: Path = DEFAULT_L3_WORK_ROOT) -> L4L3JointOptunaPaths:
    """L4-L3-5 固有パスを組み立てる."""
    integrated_root = work_root / "runs" / INTEGRATED_RUN_ID
    wf4_paths = build_l4_wf_shift_wf4_paths(work_root=integrated_root)
    output_root = work_root / DEFAULT_L3_OUTPUT_ROOT_NAME
    return L4L3JointOptunaPaths(
        work_root=work_root,
        integrated_root=integrated_root,
        audit_oof_csv=wf4_paths.audit_oof_csv,
        l4_milp_cache_root=wf4_paths.l4_milp_cache_root,
        l3_4_manifest_json=work_root / DEFAULT_L3_4_MANIFEST,
        output_root=output_root,
        optuna_json=output_root / DEFAULT_V8D_OUTPUT_JSON,
        l3_manifest_json=work_root / DEFAULT_L3_MANIFEST,
    )


def format_l4_l3_joint_optuna_command() -> str:
    """L4-L3-5 Optuna の再現コマンド正本を返す."""
    return "uv run task analysis:stage1-l4-l3-joint-milp-gate-optuna"


def load_prior_best_trial_params(optuna_json: Path) -> dict[str, Any]:
    """先行 Optuna JSON から best trial params を読み込む."""
    if not optuna_json.is_file():
        msg = f"先行 Optuna 結果が無い: {optuna_json}"
        raise FileNotFoundError(msg)
    payload = json.loads(optuna_json.read_text(encoding="utf-8"))
    best_trial = payload.get("best_trial")
    if not isinstance(best_trial, dict):
        msg = f"JSON に best_trial が無い: {optuna_json}"
        raise ValueError(msg)
    params = best_trial.get("params")
    if not isinstance(params, dict):
        msg = f"best_trial.params が dict でない: {optuna_json}"
        raise ValueError(msg)
    return cast(dict[str, Any], dict(params))


def _assert_l4_l3_joint_optuna_prerequisites(lane_paths: L4L3JointOptunaPaths) -> None:
    """L4-L3-4 完走と入力ファイルの存在を確認する."""
    if not lane_paths.l3_4_manifest_json.is_file():
        msg = f"L4-L3-4 manifest が無い: {lane_paths.l3_4_manifest_json}"
        raise FileNotFoundError(msg)
    if not lane_paths.audit_oof_csv.is_file():
        msg = f"監査 OOF が無い: {lane_paths.audit_oof_csv}"
        raise FileNotFoundError(msg)
    if not (lane_paths.l4_milp_cache_root / "l4_milp_purchased_cache_meta.json").is_file():
        msg = f"L4 MILP キャッシュが無い: {lane_paths.l4_milp_cache_root}"
        raise FileNotFoundError(msg)


def run_l4_l3_joint_milp_gate_optuna(
    *,
    paths: L4L3JointOptunaPaths | None = None,
    v8d_prior_json: Path = DEFAULT_V8D_PRIOR_JSON,
    wf_l2_prior_json: Path = DEFAULT_L4_WF_L2_PRIOR_JSON,
    n_trials: int = DEFAULT_TRIALS,
    enqueue_v8d_best: bool = True,
    enqueue_wf_l2_best: bool = True,
    enqueue_hybrid_warm_start: bool = True,
    scoring_mode: ScoringMode = "hard",
    regenerate_cache: bool = False,
) -> dict[str, Any]:
    """L4-L3-5 — 統合 OOF 上で PG-L4-8d 型 joint Optuna を実行する."""
    lane_paths = paths or build_l4_l3_joint_optuna_paths()
    _assert_l4_l3_joint_optuna_prerequisites(lane_paths)

    extra_warm_start: list[dict[str, Any]] = []
    v8d_best_trial_number: int | None = None
    wf_l2_best_trial_number: int | None = None

    if enqueue_v8d_best:
        v8d_payload = json.loads(v8d_prior_json.read_text(encoding="utf-8"))
        best_trial = v8d_payload.get("best_trial")
        if isinstance(best_trial, dict):
            number = best_trial.get("number")
            v8d_best_trial_number = int(number) if isinstance(number, int) else None
        extra_warm_start.append(load_v8d_best_trial_params(v8d_prior_json))

    if enqueue_wf_l2_best and wf_l2_prior_json.is_file():
        wf_l2_payload = json.loads(wf_l2_prior_json.read_text(encoding="utf-8"))
        best_trial = wf_l2_payload.get("best_trial")
        if isinstance(best_trial, dict):
            number = best_trial.get("number")
            wf_l2_best_trial_number = int(number) if isinstance(number, int) else None
        extra_warm_start.append(load_prior_best_trial_params(wf_l2_prior_json))
    elif enqueue_wf_l2_best:
        logger.warning("l4_wf_l2_prior_missing", path=str(wf_l2_prior_json))

    started_at = datetime.now(tz=UTC).isoformat()
    optuna_artifact = run_l4_joint_milp_gate_v8d_optuna(
        oof_path=lane_paths.audit_oof_csv,
        l4_cache_root=lane_paths.l4_milp_cache_root,
        output_root=lane_paths.output_root,
        work_root=lane_paths.output_root / "_work_joint_l3",
        n_trials=n_trials,
        scoring_mode=scoring_mode,
        enqueue_full_warm_start=enqueue_hybrid_warm_start,
        extra_warm_start_trials=extra_warm_start or None,
        regenerate_cache=regenerate_cache,
    )

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_L3_5_ID,
        "pipeline_review_id": PIPELINE_L3_5_REVIEW_ID,
        "parent_pipeline_review_id": PIPELINE_L3_REVIEW_ID,
        "scenario_key": SCENARIO_KEY,
        "council_minutes": "docs/analysis/evidence/stage1_l4_l3_feature_ablation_council_minutes_20260617.md",
        "notes": [
            "L4-L3-5 は統合特徴 OOF 上で L4-WF-L2 同型 joint Optuna を実行する。",
            "warm-start: FPA016 ハイブリッド + Phase 4 v8d ベスト + L4-WF-L2 ベスト if available。",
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
            "integrated_root": str(lane_paths.integrated_root),
            "audit_oof_csv": str(lane_paths.audit_oof_csv),
            "l4_milp_cache_root": str(lane_paths.l4_milp_cache_root),
            "l3_4_manifest_json": str(lane_paths.l3_4_manifest_json),
            "output_root": str(lane_paths.output_root),
            "optuna_json": str(lane_paths.optuna_json),
            "v8d_prior_json": str(v8d_prior_json),
            "wf_l2_prior_json": str(wf_l2_prior_json),
            "v8d_best_trial_number": v8d_best_trial_number,
            "wf_l2_best_trial_number": wf_l2_best_trial_number,
        },
        "warm_start": {
            "hybrid_enqueue": enqueue_hybrid_warm_start,
            "v8d_best_enqueue": enqueue_v8d_best,
            "wf_l2_best_enqueue": enqueue_wf_l2_best,
            "v8d_best_trial_number": v8d_best_trial_number,
            "wf_l2_best_trial_number": wf_l2_best_trial_number,
        },
        "reproduction": format_l4_l3_joint_optuna_command(),
        "optuna_artifact_path": optuna_artifact.get("json_path"),
    }
    lane_paths.l3_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "l4_l3_joint_optuna_complete",
        manifest=str(lane_paths.l3_manifest_json),
        tier_s_pass_count=optuna_artifact.get("tier_s_pass_count"),
        best_tier=(optuna_artifact.get("best_trial") or {}).get("tier"),
    )
    manifest["manifest_json"] = str(lane_paths.l3_manifest_json)
    manifest["optuna_artifact"] = optuna_artifact
    return manifest
