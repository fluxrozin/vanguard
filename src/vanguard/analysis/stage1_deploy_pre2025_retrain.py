"""pre-2025 単一窓 deploy 再学習 — train · rescore · v3 校正 · L3 診断 · FPA011 監査."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    build_performance_audit_artifact,
    export_performance_audit_package,
    format_performance_audit_command,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.stage1_deploy_calibration import PRE2026_TRAIN_END, run_deploy_pre2026_calibration_fit
from vanguard.analysis.stage1_deploy_model_diagnostics import run_deploy_model_diagnostics
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    run_deploy_joint_remediation,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)
from vanguard.analysis.stage1_deploy_retrain_cost_estimate import FPA009_AUDIT_WALL_CLOCK_SEC

logger = structlog.get_logger()

DEFAULT_TRAIN_CONFIG = Path("configs/backtest/layer1_pure_wf_l1_1_i2_pre2025_single_fold_20260614.toml")
DEFAULT_BACKTEST_ROOT = Path("artifacts/backtest")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/stage1_deploy_pre2025_retrain")
DEFAULT_OOF_INPUT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/"
    "oof_predictions_full.csv"
)
DEFAULT_CANONICAL_MODELS = Path("artifacts/models")
DEFAULT_BASELINE_OOF = DEFAULT_CALIBRATED_V3_OOF
DEFAULT_BASELINE_REMEDIATION = DEFAULT_REMEDIATION_ROOT / "deploy_remediation_config.json"

STAGE1_ARTIFACT_NAMES: tuple[str, ...] = (
    "stage1_model.joblib",
    "stage1_calibrator.joblib",
    "stage1_te_maps.joblib",
    "stage1_feature_columns.json",
    "stage1_ranker.joblib",
    "stage1_ranking_aux.json",
    "stage1_tree_ensemble.json",
    "stage1_catboost_model.joblib",
    "stage1_xgboost_model.joblib",
    "stage1_stack_meta.joblib",
    "stage1_stack_meta.json",
)

FPA011_REVIEW_ID = "20260614_u4_production_performance_audit_fpa011_deploy_pre2025_retrain"
PIPELINE_REVIEW_ID = "20260614_stage1_deploy_pre2025_retrain"

TrainStatus = Literal["pending", "running", "completed", "skipped", "failed"]


@dataclass(frozen=True, slots=True)
class Pre2025RetrainPaths:
    """pre-2025 再学習レーンの主要パス."""

    work_root: Path
    models_backup: Path
    retrained_models: Path
    rescore_csv: Path
    rescore_failures: Path
    calibrated_v3_csv: Path
    audit_oof_csv: Path
    calibration_json: Path
    diagnostics_json: Path
    manifest_json: Path
    train_run_root: Path


def build_pre2025_retrain_paths(*, work_root: Path = DEFAULT_WORK_ROOT) -> Pre2025RetrainPaths:
    """レーン固有パスを組み立てる."""
    cfg = load_config(DEFAULT_TRAIN_CONFIG)
    return Pre2025RetrainPaths(
        work_root=work_root,
        models_backup=work_root / "models_canonical_backup",
        retrained_models=work_root / "models",
        rescore_csv=work_root / "oof_deploy_rescore_pre2025.csv",
        rescore_failures=work_root / "rescore_failures_pre2025.json",
        calibrated_v3_csv=work_root / "oof_deploy_rescore_calibrated_v3_pre2025.csv",
        audit_oof_csv=work_root / "oof_deploy_calibrated_v3_pre2025_for_audit.csv",
        calibration_json=work_root / "stage1_deploy_calibration_v3_pre2025.json",
        diagnostics_json=work_root / "stage1_deploy_l3_period_diagnostics_pre2025.json",
        manifest_json=work_root / "stage1_deploy_pre2025_retrain_manifest.json",
        train_run_root=DEFAULT_BACKTEST_ROOT / cfg.run.name,
    )


def _existing_stage1_artifacts(models_dir: Path) -> list[Path]:
    return [models_dir / name for name in STAGE1_ARTIFACT_NAMES if (models_dir / name).is_file()]


def backup_canonical_stage1_models(
    *,
    canonical_dir: Path = DEFAULT_CANONICAL_MODELS,
    backup_dir: Path,
) -> list[str]:
    """本番 models の Stage1 ファイルのみ退避する."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    backed_up: list[str] = []
    for src in _existing_stage1_artifacts(canonical_dir):
        dst = backup_dir / src.name
        shutil.copy2(src, dst)
        backed_up.append(src.name)
    logger.info("canonical_stage1_backup_complete", n_files=len(backed_up), backup_dir=str(backup_dir))
    return backed_up


def restore_canonical_stage1_models(
    *,
    backup_dir: Path,
    canonical_dir: Path = DEFAULT_CANONICAL_MODELS,
) -> list[str]:
    """退避した Stage1 ファイルを本番 models に戻す."""
    canonical_dir.mkdir(parents=True, exist_ok=True)
    restored: list[str] = []
    for src in sorted(backup_dir.glob("*")):
        if not src.is_file():
            continue
        shutil.copy2(src, canonical_dir / src.name)
        restored.append(src.name)
    logger.info("canonical_stage1_restore_complete", n_files=len(restored))
    return restored


def copy_stage1_models(*, source_dir: Path, target_dir: Path) -> list[str]:
    """学習 run の models をレーン用ディレクトリへ複写する."""
    target_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for src in _existing_stage1_artifacts(source_dir):
        shutil.copy2(src, target_dir / src.name)
        copied.append(src.name)
    if not copied:
        msg = f"学習 models が空: {source_dir}"
        raise FileNotFoundError(msg)
    logger.info("retrained_models_copied", n_files=len(copied), target=str(target_dir))
    return copied


def promote_canonical_stage1_models(
    *,
    source_dir: Path,
    canonical_dir: Path = DEFAULT_CANONICAL_MODELS,
) -> list[str]:
    """採用確定 Run の models を本番 canonical へ明示反映する."""
    copied = copy_stage1_models(source_dir=source_dir, target_dir=canonical_dir)
    logger.info(
        "canonical_stage1_promoted",
        source_dir=str(source_dir),
        canonical_dir=str(canonical_dir),
        n_files=len(copied),
    )
    return copied


def find_latest_run_dir(run_root: Path) -> Path:
    """output_root/<run_name>/<timestamp>/ の最新 run を返す."""
    if not run_root.is_dir():
        msg = f"学習 run ルートが無い: {run_root}"
        raise FileNotFoundError(msg)
    # mtime が同値でも決定的になるよう、タイムスタンプ形式のディレクトリ名をタイブレークに使う
    candidates = sorted(
        (p for p in run_root.iterdir() if p.is_dir()),
        key=lambda p: (p.stat().st_mtime, p.name),
        reverse=True,
    )
    if not candidates:
        msg = f"学習 run サブディレクトリが無い: {run_root}"
        raise FileNotFoundError(msg)
    return candidates[0]


def run_pre2025_single_fold_training(
    *,
    config_path: Path = DEFAULT_TRAIN_CONFIG,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    paths: Pre2025RetrainPaths,
) -> dict[str, Any]:
    """profitability_runner で pre-2025 単一窓学習を実行する (本番 models は復元)."""
    paths.work_root.mkdir(parents=True, exist_ok=True)
    backup_canonical_stage1_models(backup_dir=paths.models_backup)
    cmd = [
        "uv",
        "run",
        "python",
        "-m",
        "vanguard.analysis.profitability_runner",
        "--config",
        str(config_path),
        "--output-root",
        str(backtest_root),
    ]
    started_at = datetime.now(tz=UTC).isoformat()
    logger.info("pre2025_training_start", command=" ".join(cmd))
    try:
        subprocess.run(cmd, check=True)
        run_dir = find_latest_run_dir(paths.train_run_root)
        copied = copy_stage1_models(source_dir=run_dir / "models", target_dir=paths.retrained_models)
        return {
            "status": "completed",
            "started_at": started_at,
            "finished_at": datetime.now(tz=UTC).isoformat(),
            "run_dir": str(run_dir),
            "copied_models": copied,
        }
    finally:
        restore_canonical_stage1_models(backup_dir=paths.models_backup)


def run_pre2025_deploy_rescore(
    *,
    input_csv: Path,
    paths: Pre2025RetrainPaths,
    max_races: int | None = None,
    resume: bool = True,
) -> dict[str, Any]:
    """再学習 models で deploy 再スコアを実行する."""
    if not paths.retrained_models.joinpath("stage1_model.joblib").is_file():
        msg = f"再学習 models が無い: {paths.retrained_models}"
        raise FileNotFoundError(msg)
    if not input_csv.is_file():
        msg = f"rescore 入力 CSV が無い: {input_csv}"
        raise FileNotFoundError(msg)

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/rescore_predictions_meta_deployed_stage1.py",
        "--input",
        str(input_csv),
        "--output",
        str(paths.rescore_csv),
        "--failures-path",
        str(paths.rescore_failures),
        "--models-dir",
        str(paths.retrained_models),
    ]
    if resume:
        cmd.append("--resume")
    if max_races is not None:
        cmd.extend(["--max-races", str(max_races)])

    started_at = datetime.now(tz=UTC).isoformat()
    logger.info("pre2025_rescore_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)
    frame = pd.read_csv(paths.rescore_csv, usecols=[DEPLOY_PROBA_COLUMN], nrows=1)
    if DEPLOY_PROBA_COLUMN not in frame.columns:
        msg = f"rescore 出力に {DEPLOY_PROBA_COLUMN} が無い"
        raise ValueError(msg)
    return {
        "status": "completed",
        "started_at": started_at,
        "finished_at": datetime.now(tz=UTC).isoformat(),
        "output_csv": str(paths.rescore_csv),
        "failures_json": str(paths.rescore_failures),
    }


def run_pre2025_v3_calibration(
    *,
    paths: Pre2025RetrainPaths,
    train_end: str = PRE2026_TRAIN_END,
) -> dict[str, Any]:
    """pre-2025 rescore 上で v3 校正 fit + 監査 CSV を生成する."""
    artifact = run_deploy_pre2026_calibration_fit(
        input_path=paths.rescore_csv,
        output_root=paths.work_root,
        json_path=paths.calibration_json,
        train_end=train_end,
        audit_csv_name=paths.audit_oof_csv.name,
        calibrated_csv_name=paths.calibrated_v3_csv.name,
        calibrator_name="stage1_deploy_calibrator_v3_pre2025.joblib",
    )
    return artifact


def run_pre2025_l3_diagnostics(*, paths: Pre2025RetrainPaths) -> dict[str, Any]:
    """L3 期間別診断を rescore CSV で実行する."""
    artifact = run_deploy_model_diagnostics(
        input_path=paths.rescore_csv,
        output_root=paths.work_root,
    )
    if paths.diagnostics_json.name != Path(str(artifact.get("json_path", ""))).name:
        src = Path(str(artifact["json_path"]))
        if src.is_file():
            shutil.copy2(src, paths.diagnostics_json)
            artifact["json_path"] = str(paths.diagnostics_json)
    return artifact


def run_pre2025_fpa011_audit(
    *,
    paths: Pre2025RetrainPaths,
    remediation_config: Path = DEFAULT_BASELINE_REMEDIATION,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    review_output_root: Path = Path("docs/review"),
) -> dict[str, Any]:
    """v4 是正 (ゲートなし) + FPA011 性能監査."""
    joint = run_deploy_joint_remediation(
        oof_path=paths.audit_oof_csv,
        baseline_oof_path=DEFAULT_BASELINE_OOF,
        params_toml=params_toml,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        normalize_budget_jpy=3000,
        output_root=paths.work_root / "remediation",
        skip_focus_search=True,
        remediation_config_path=remediation_config,
    )
    audit_cfg = PerformanceAuditConfig(
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        params_toml=params_toml,
        oof_path=paths.audit_oof_csv,
        normalize_budget_jpy=3000,
        lineup_mode="u4_production",
        remediation_config_path=remediation_config,
    )
    review_dir = review_output_root / FPA011_REVIEW_ID
    command = format_performance_audit_command(lineup_mode=audit_cfg.lineup_mode, review_id=FPA011_REVIEW_ID)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg)
    export_performance_audit_package(
        artifact=artifact,
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=FPA011_REVIEW_ID,
        command=command,
    )
    return {
        "joint_remediation": joint,
        "review_dir": str(review_dir),
        "review_id": FPA011_REVIEW_ID,
    }


def run_pre2025_retrain_pipeline(
    *,
    paths: Pre2025RetrainPaths | None = None,
    oof_input: Path = DEFAULT_OOF_INPUT,
    skip_train: bool = False,
    skip_rescore: bool = False,
    skip_calibration: bool = False,
    skip_diagnostics: bool = False,
    skip_audit: bool = False,
    rescore_max_races: int | None = None,
) -> dict[str, Any]:
    """pre-2025 単一窓再学習パイプラインを順次実行する."""
    lane_paths = paths or build_pre2025_retrain_paths()
    lane_paths.work_root.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "pipeline_review_id": PIPELINE_REVIEW_ID,
        "fpa011_review_id": FPA011_REVIEW_ID,
        "train_config": str(DEFAULT_TRAIN_CONFIG),
        "oof_input": str(oof_input),
        "baseline_fpa009_oof": str(DEFAULT_BASELINE_OOF),
        "performance_period": {"start": PERFORMANCE_TEST_START, "end": PERFORMANCE_TEST_END},
        "estimated_wall_clock_hours": 5.16,
        "steps": {},
    }

    if skip_train and lane_paths.retrained_models.joinpath("stage1_model.joblib").is_file():
        manifest["steps"]["train"] = {"status": "skipped", "models_dir": str(lane_paths.retrained_models)}
    else:
        manifest["steps"]["train"] = run_pre2025_single_fold_training(paths=lane_paths)

    if skip_rescore and lane_paths.rescore_csv.is_file():
        manifest["steps"]["rescore"] = {"status": "skipped", "output_csv": str(lane_paths.rescore_csv)}
    else:
        manifest["steps"]["rescore"] = run_pre2025_deploy_rescore(
            input_csv=oof_input,
            paths=lane_paths,
            max_races=rescore_max_races,
        )

    if skip_calibration and lane_paths.audit_oof_csv.is_file():
        manifest["steps"]["calibration"] = {"status": "skipped", "audit_oof_csv": str(lane_paths.audit_oof_csv)}
    else:
        manifest["steps"]["calibration"] = run_pre2025_v3_calibration(paths=lane_paths)

    if skip_diagnostics:
        manifest["steps"]["diagnostics"] = {"status": "skipped"}
    else:
        manifest["steps"]["diagnostics"] = run_pre2025_l3_diagnostics(paths=lane_paths)

    if skip_audit:
        manifest["steps"]["fpa011_audit"] = {"status": "skipped"}
    else:
        manifest["steps"]["fpa011_audit"] = run_pre2025_fpa011_audit(paths=lane_paths)

    manifest["paths"] = {
        "work_root": str(lane_paths.work_root),
        "retrained_models": str(lane_paths.retrained_models),
        "rescore_csv": str(lane_paths.rescore_csv),
        "audit_oof_csv": str(lane_paths.audit_oof_csv),
        "calibration_json": str(lane_paths.calibration_json),
        "diagnostics_json": str(lane_paths.diagnostics_json),
    }
    manifest["reference"] = {
        "fpa009_audit_sec": FPA009_AUDIT_WALL_CLOCK_SEC,
        "cost_estimate_scenario": "pre2025_retrain_single_fold",
    }
    lane_paths.manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("pre2025_retrain_pipeline_complete", manifest=str(lane_paths.manifest_json))
    manifest["manifest_json"] = str(lane_paths.manifest_json)
    return manifest
