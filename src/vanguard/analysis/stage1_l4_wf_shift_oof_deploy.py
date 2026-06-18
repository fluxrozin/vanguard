"""L4-WF-2 — OOF/deploy 再生成 · 70 列整合 · rescore ゲート."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.stage1_l4_phase1_capability import (
    EXPECTED_AUDIT_RACES,
    evaluate_rescore_gate,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_CANONICAL_MODELS,
    PIPELINE_WF2_REVIEW_ID,
    PRODUCTION_FEATURE_COLUMN_TARGET,
    WORK_PACKAGE_WF2_ID,
    L4WfShiftPaths,
    build_l4_wf_shift_paths,
)

logger = structlog.get_logger()

_REQUIRED_OOF_COLUMNS = ("race_id", "horse_number", "race_date", "pred_proba")


def _load_feature_columns(models_dir: Path) -> list[str]:
    path = models_dir / "stage1_feature_columns.json"
    if not path.is_file():
        msg = f"feature_columns JSON が無い: {path}"
        raise FileNotFoundError(msg)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not all(isinstance(c, str) for c in raw):
        msg = f"feature_columns の形式が不正: {path}"
        raise ValueError(msg)
    return raw


def evaluate_model_column_alignment_gate(
    *,
    lane_models_dir: Path,
    canonical_models_dir: Path = DEFAULT_CANONICAL_MODELS,
    production_target: int = PRODUCTION_FEATURE_COLUMN_TARGET,
) -> dict[str, Any]:
    """レーン学習モデルと本番 70 列の整合を検証する."""
    lane_cols = _load_feature_columns(lane_models_dir)
    canon_cols = _load_feature_columns(canonical_models_dir)
    lane_set = set(lane_cols)
    canon_set = set(canon_cols)
    missing_in_lane = sorted(canon_set - lane_set)
    extra_in_lane = sorted(lane_set - canon_set)
    aligned = lane_set == canon_set and len(lane_cols) == production_target
    return {
        "lane_n_columns": len(lane_cols),
        "canonical_n_columns": len(canon_cols),
        "production_target": production_target,
        "missing_in_lane": missing_in_lane,
        "extra_in_lane": extra_in_lane,
        "pass": aligned,
    }


def validate_wf_oof_input(frame: pd.DataFrame) -> dict[str, Any]:
    """WF OOF 入力 CSV の必須列を検証する."""
    missing = [c for c in _REQUIRED_OOF_COLUMNS if c not in frame.columns]
    if missing:
        msg = f"WF OOF に必須列が不足: {missing}"
        raise ValueError(msg)
    return {
        "n_rows": len(frame),
        "n_races": int(frame["race_id"].nunique()),
        "date_min": str(pd.to_datetime(frame["race_date"], errors="coerce").min()),
        "date_max": str(pd.to_datetime(frame["race_date"], errors="coerce").max()),
    }


def run_l4_wf_deploy_rescore(
    *,
    paths: L4WfShiftPaths,
    input_csv: Path | None = None,
    max_races: int | None = None,
    resume: bool = True,
) -> dict[str, Any]:
    """レーン models で WF OOF 全件 deploy 再スコアを実行する."""
    oof_input = input_csv or paths.predictions_csv
    if not oof_input.is_file():
        msg = f"WF OOF 入力が無い: {oof_input}"
        raise FileNotFoundError(msg)
    if not paths.retrained_models.joinpath("stage1_model.joblib").is_file():
        msg = f"レーン models が無い: {paths.retrained_models}"
        raise FileNotFoundError(msg)

    input_meta = validate_wf_oof_input(pd.read_csv(oof_input))
    logger.info("l4_wf_rescore_input_ready", **input_meta)

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/rescore_predictions_meta_deployed_stage1.py",
        "--input",
        str(oof_input),
        "--output",
        str(paths.oof_deploy_rescore_csv),
        "--failures-path",
        str(paths.rescore_failures_json),
        "--models-dir",
        str(paths.retrained_models),
    ]
    if resume:
        cmd.append("--resume")
    if max_races is not None:
        cmd.extend(["--max-races", str(max_races)])

    started_at = datetime.now(tz=UTC).isoformat()
    logger.info("l4_wf_rescore_start", command=" ".join(cmd), work_package=WORK_PACKAGE_WF2_ID)
    subprocess.run(cmd, check=True)

    output_frame = pd.read_csv(paths.oof_deploy_rescore_csv)
    oof_summary = validate_wf_oof_input(output_frame)
    return {
        "status": "completed",
        "started_at": started_at,
        "finished_at": datetime.now(tz=UTC).isoformat(),
        "input_csv": str(oof_input),
        "output_csv": str(paths.oof_deploy_rescore_csv),
        "failures_json": str(paths.rescore_failures_json),
        "n_rows": oof_summary["n_rows"],
        "n_races": oof_summary["n_races"],
        "max_races": max_races,
    }


def evaluate_l4_wf_oof_deploy_gates(
    *,
    rescore_csv: Path,
    lane_models_dir: Path,
    canonical_models_dir: Path = DEFAULT_CANONICAL_MODELS,
    comparison_start: str = PERFORMANCE_TEST_START,
    comparison_end: str = PERFORMANCE_TEST_END,
    expected_races: int = EXPECTED_AUDIT_RACES,
    require_column_alignment: bool = True,
) -> dict[str, Any]:
    """70 列整合ゲート + deploy 再スコア成功率ゲートを評価する."""
    frame = pd.read_csv(rescore_csv)
    column_gate = evaluate_model_column_alignment_gate(
        lane_models_dir=lane_models_dir,
        canonical_models_dir=canonical_models_dir,
    )
    rescore_gate = evaluate_rescore_gate(
        frame,
        comparison_start=comparison_start,
        comparison_end=comparison_end,
        expected_races=expected_races,
    )
    column_ok = bool(column_gate["pass"]) if require_column_alignment else True
    return {
        "column_alignment_gate": column_gate,
        "rescore_gate": rescore_gate,
        "require_column_alignment": require_column_alignment,
        "pass": column_ok and bool(rescore_gate["pass"]),
        "comparison_window": {"start": comparison_start, "end": comparison_end},
    }


def run_l4_wf_wf2_pipeline(
    *,
    paths: L4WfShiftPaths | None = None,
    skip_rescore: bool = False,
    max_races: int | None = None,
    resume: bool = True,
    require_column_alignment: bool = True,
) -> dict[str, Any]:
    """L4-WF-2 — OOF/deploy 再生成 + ゲート評価パイプライン."""
    lane_paths = paths or build_l4_wf_shift_paths()
    lane_paths.work_root.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_WF2_ID,
        "pipeline_review_id": PIPELINE_WF2_REVIEW_ID,
        "wf1_predictions_csv": str(lane_paths.predictions_csv),
        "notes": [
            "L4-WF-2 は deploy 再スコア + 70 列 / 0% 失敗ゲート。",
            "枠別校正 A/B は L4-WF-3。",
            "本番 TOML 自動反映禁止。",
        ],
        "steps": {},
    }

    if skip_rescore and lane_paths.oof_deploy_rescore_csv.is_file():
        manifest["steps"]["rescore"] = {
            "status": "skipped",
            "output_csv": str(lane_paths.oof_deploy_rescore_csv),
        }
    else:
        manifest["steps"]["rescore"] = run_l4_wf_deploy_rescore(
            paths=lane_paths,
            max_races=max_races,
            resume=resume,
        )

    manifest["steps"]["gates"] = evaluate_l4_wf_oof_deploy_gates(
        rescore_csv=lane_paths.oof_deploy_rescore_csv,
        lane_models_dir=lane_paths.retrained_models,
        canonical_models_dir=lane_paths.canonical_models_dir,
        require_column_alignment=require_column_alignment,
    )

    manifest["paths"] = {
        "work_root": str(lane_paths.work_root),
        "oof_deploy_rescore_csv": str(lane_paths.oof_deploy_rescore_csv),
        "rescore_failures_json": str(lane_paths.rescore_failures_json),
        "retrained_models": str(lane_paths.retrained_models),
    }
    lane_paths.wf2_manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("l4_wf_wf2_pipeline_complete", manifest=str(lane_paths.wf2_manifest_json))
    manifest["manifest_json"] = str(lane_paths.wf2_manifest_json)
    return manifest
