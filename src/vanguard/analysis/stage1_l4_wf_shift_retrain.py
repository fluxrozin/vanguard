"""L4-WF — Layer1 walk-forward 再学習 (L4-WF-1)."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.features import get_feature_columns
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.profitability_runner import ProfitabilityConfig, load_config
from vanguard.analysis.stage1_deploy_pre2025_retrain import (
    backup_canonical_stage1_models,
    copy_stage1_models,
    find_latest_run_dir,
    restore_canonical_stage1_models,
)
from vanguard.analysis.stage1_deploy_retrain_cost_estimate import WF_FOLDS
from vanguard.analysis.stage1_l4_phase1_capability import build_l4_wf_shift_design

logger = structlog.get_logger()

DEFAULT_TRAIN_CONFIG = Path("configs/backtest/layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml")
DEFAULT_BACKTEST_ROOT = Path("artifacts/backtest")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/stage1_l4_wf")
DEFAULT_CANONICAL_MODELS = Path("artifacts/models")
PRODUCTION_FEATURE_COLUMN_TARGET = 70

PIPELINE_REVIEW_ID = "20260617_stage1_l4_wf_shift_wf1"
PIPELINE_WF2_REVIEW_ID = "20260617_stage1_l4_wf_shift_wf2"
WORK_PACKAGE_ID = "L4-WF-1"
WORK_PACKAGE_WF2_ID = "L4-WF-2"
FORBIDDEN_SINGLE_FOLD_SIZE_DAYS = 999
TARGET_ENCODING_COLUMNS = ("te_jockey_cd", "te_trainer_cd")


def _expected_static_feature_columns(cfg: ProfitabilityConfig) -> list[str]:
    return get_feature_columns(
        include_odds=cfg.model.include_odds,
        expanded=cfg.model.include_expanded,
        tier2=cfg.model.tier2,
        include_structured_comment=cfg.model.include_structured_comment,
        include_structured_comment_split=cfg.model.include_structured_comment_split,
        include_mining=cfg.model.include_mining,
        include_burden=cfg.model.include_burden,
        include_cross=cfg.model.include_cross,
        include_sire_stats=cfg.model.include_sire_stats,
        include_synthetic=cfg.model.include_synthetic,
        include_prev_k_pilot=cfg.model.include_prev_k_pilot,
        include_prev_scalar_block=cfg.model.include_prev_scalar_block,
        include_interval_days=cfg.model.include_interval_days,
        include_prev_position=cfg.model.include_prev_position,
        include_prev_last_3f=cfg.model.include_prev_last_3f,
        include_prev_speed_nishida=cfg.model.include_prev_speed_nishida,
        layer1_pure=cfg.model.layer1_pure,
    )


def _load_canonical_feature_columns(models_dir: Path = DEFAULT_CANONICAL_MODELS) -> list[str]:
    path = models_dir / "stage1_feature_columns.json"
    if not path.is_file():
        msg = f"本番 feature_columns が無い: {path}"
        raise FileNotFoundError(msg)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not all(isinstance(c, str) for c in raw):
        msg = f"本番 feature_columns の形式が不正: {path}"
        raise ValueError(msg)
    return raw


def evaluate_production_column_alignment(
    cfg: ProfitabilityConfig,
    *,
    canonical_models_dir: Path = DEFAULT_CANONICAL_MODELS,
) -> dict[str, Any]:
    """学習 TOML から期待される列集合が本番 deploy 70 列と一致するか検証する."""
    static_cols = _expected_static_feature_columns(cfg)
    expected_saved = [*static_cols, *TARGET_ENCODING_COLUMNS]
    canonical_cols = _load_canonical_feature_columns(canonical_models_dir)
    canonical_set = set(canonical_cols)
    expected_set = set(expected_saved)
    return {
        "static_n_columns": len(static_cols),
        "expected_saved_n_columns": len(expected_saved),
        "canonical_n_columns": len(canonical_cols),
        "production_target": PRODUCTION_FEATURE_COLUMN_TARGET,
        "include_expanded": cfg.model.include_expanded,
        "include_synthetic": cfg.model.include_synthetic,
        "missing_vs_canonical": sorted(canonical_set - expected_set),
        "extra_vs_canonical": sorted(expected_set - canonical_set),
        "pass": expected_set == canonical_set and len(canonical_cols) == PRODUCTION_FEATURE_COLUMN_TARGET,
    }


@dataclass(frozen=True, slots=True)
class L4WfShiftPaths:
    """L4-WF レーンの主要パス."""

    work_root: Path
    models_backup: Path
    retrained_models: Path
    wf_run_root: Path
    manifest_json: Path
    predictions_csv: Path
    fold_summary_csv: Path
    oof_deploy_rescore_csv: Path
    rescore_failures_json: Path
    wf2_manifest_json: Path
    canonical_models_dir: Path


def build_l4_wf_shift_paths(
    *,
    work_root: Path = DEFAULT_WORK_ROOT,
    config_path: Path = DEFAULT_TRAIN_CONFIG,
) -> L4WfShiftPaths:
    """L4-WF レーン固有パスを組み立てる."""
    cfg = load_config(config_path)
    wf_run_root = DEFAULT_BACKTEST_ROOT / cfg.run.name
    return L4WfShiftPaths(
        work_root=work_root,
        models_backup=work_root / "models_canonical_backup",
        retrained_models=work_root / "models",
        wf_run_root=wf_run_root,
        manifest_json=work_root / "stage1_l4_wf_shift_wf1_manifest.json",
        predictions_csv=work_root / "oof_predictions_wf1.csv",
        fold_summary_csv=work_root / "fold_summary_wf1.csv",
        oof_deploy_rescore_csv=work_root / "oof_deploy_rescore_l4_wf.csv",
        rescore_failures_json=work_root / "rescore_failures_l4_wf.json",
        wf2_manifest_json=work_root / "stage1_l4_wf_shift_wf2_manifest.json",
        canonical_models_dir=DEFAULT_CANONICAL_MODELS,
    )


def estimate_wf_outer_fold_count(*, n_unique_dates: int, fold_size_days: int) -> int:
    """外側 walk-forward の fold 数を見積もる."""
    if n_unique_dates <= MIN_TRAIN_DAYS or fold_size_days <= 0:
        return 0
    test_days = n_unique_dates - MIN_TRAIN_DAYS
    return (test_days + fold_size_days - 1) // fold_size_days


def validate_l4_wf_train_config(
    cfg: ProfitabilityConfig,
    *,
    expected_folds: int = WF_FOLDS,
    require_production_alignment: bool = True,
) -> dict[str, Any]:
    """L4-WF 学習 TOML が禁止パターンでないことを検証する."""
    fold_size = cfg.period.fold_size_days
    if fold_size >= FORBIDDEN_SINGLE_FOLD_SIZE_DAYS:
        msg = f"fold_size_days={fold_size} は FPA011 型単窓禁止 (>={FORBIDDEN_SINGLE_FOLD_SIZE_DAYS})"
        raise ValueError(msg)
    if not cfg.model.layer1_pure:
        msg = "layer1_pure=true が必須"
        raise ValueError(msg)
    if cfg.model.include_odds:
        msg = "include_odds=false が必須 (layer1_pure)"
        raise ValueError(msg)
    if not cfg.model.include_expanded:
        msg = "include_expanded=true が必須 (本番 deploy 70 列整合)"
        raise ValueError(msg)
    if cfg.period.test_start > "2025-12-31" or cfg.period.test_end < "2025-01-01":
        msg = f"test_start={cfg.period.test_start} test_end={cfg.period.test_end} — 2025 を検証に含める必要がある"
        raise ValueError(msg)

    column_alignment = evaluate_production_column_alignment(cfg)
    alignment_ok = bool(column_alignment["pass"]) if require_production_alignment else True

    return {
        "pass": alignment_ok,
        "fold_size_days": fold_size,
        "expected_folds_target": expected_folds,
        "validation_includes_2025": cfg.period.test_start <= "2025-12-31",
        "test_end": cfg.period.test_end,
        "layer1_pure": cfg.model.layer1_pure,
        "include_expanded": cfg.model.include_expanded,
        "forbidden_single_fold": False,
        "require_production_alignment": require_production_alignment,
        "production_column_alignment": column_alignment,
    }


def _copy_wf_artifacts(*, run_dir: Path, paths: L4WfShiftPaths) -> dict[str, Any]:
    predictions_src = run_dir / "predictions.csv"
    fold_summary_src = run_dir / "fold_summary.csv"
    if not predictions_src.is_file():
        msg = f"predictions.csv が無い: {predictions_src}"
        raise FileNotFoundError(msg)

    paths.work_root.mkdir(parents=True, exist_ok=True)
    predictions_dst = paths.predictions_csv
    predictions_dst.write_bytes(predictions_src.read_bytes())

    n_folds = 0
    if fold_summary_src.is_file():
        paths.fold_summary_csv.write_bytes(fold_summary_src.read_bytes())
        fold_df = pd.read_csv(paths.fold_summary_csv)
        n_folds = len(fold_df)

    return {
        "run_dir": str(run_dir),
        "predictions_csv": str(predictions_dst),
        "fold_summary_csv": str(paths.fold_summary_csv) if fold_summary_src.is_file() else None,
        "n_folds": n_folds,
    }


def run_l4_wf_shift_training(
    *,
    config_path: Path = DEFAULT_TRAIN_CONFIG,
    backtest_root: Path = DEFAULT_BACKTEST_ROOT,
    paths: L4WfShiftPaths,
    require_production_alignment: bool = True,
) -> dict[str, Any]:
    """profitability_runner で L4-WF 16 fold 学習を実行する (本番 models は復元)."""
    cfg = load_config(config_path)
    gate = validate_l4_wf_train_config(cfg, require_production_alignment=require_production_alignment)
    if not gate.get("pass"):
        msg = f"L4-WF 学習 TOML が本番列整合を満たさない: {gate.get('production_column_alignment')}"
        raise ValueError(msg)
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
    logger.info("l4_wf_training_start", command=" ".join(cmd), work_package=WORK_PACKAGE_ID)
    try:
        subprocess.run(cmd, check=True)
        run_dir = find_latest_run_dir(paths.wf_run_root)
        copied_models = copy_stage1_models(source_dir=run_dir / "models", target_dir=paths.retrained_models)
        artifacts = _copy_wf_artifacts(run_dir=run_dir, paths=paths)
        n_folds = int(artifacts["n_folds"])
        fold_warning: str | None = None
        if n_folds > 0 and abs(n_folds - WF_FOLDS) > 3:
            fold_warning = f"n_folds={n_folds} が目標 {WF_FOLDS} から乖離"
            logger.warning("l4_wf_fold_count_drift", n_folds=n_folds, target=WF_FOLDS)

        return {
            "status": "completed",
            "started_at": started_at,
            "finished_at": datetime.now(tz=UTC).isoformat(),
            "run_dir": str(run_dir),
            "copied_models": copied_models,
            "config_gate": gate,
            "n_folds": n_folds,
            "fold_warning": fold_warning,
            **artifacts,
        }
    finally:
        restore_canonical_stage1_models(backup_dir=paths.models_backup)


def run_l4_wf_wf1_pipeline(
    *,
    paths: L4WfShiftPaths | None = None,
    config_path: Path = DEFAULT_TRAIN_CONFIG,
    skip_train: bool = False,
    require_production_alignment: bool = True,
) -> dict[str, Any]:
    """L4-WF-1 — Layer1 16 fold WF 再学習パイプライン."""
    lane_paths = paths or build_l4_wf_shift_paths(config_path=config_path)
    lane_paths.work_root.mkdir(parents=True, exist_ok=True)
    wf_design = build_l4_wf_shift_design(layer1_config_path=config_path)

    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "work_package_id": WORK_PACKAGE_ID,
        "pipeline_review_id": PIPELINE_REVIEW_ID,
        "train_config": str(config_path),
        "wf_shift_design": wf_design,
        "cost_estimate_scenario_key": "l4_wf_shift_rescore_audit",
        "estimated_wf_folds_target": WF_FOLDS,
        "notes": [
            "L4-WF-1 は WF 再学習のみ。OOF/deploy ゲートは L4-WF-2。",
            "本番 TOML 自動反映禁止。Tier B shadow pilot 維持。",
        ],
        "steps": {},
    }

    if skip_train and lane_paths.retrained_models.joinpath("stage1_model.joblib").is_file():
        manifest["steps"]["train"] = {
            "status": "skipped",
            "models_dir": str(lane_paths.retrained_models),
            "predictions_csv": str(lane_paths.predictions_csv),
        }
    else:
        manifest["steps"]["train"] = run_l4_wf_shift_training(
            config_path=config_path,
            paths=lane_paths,
            require_production_alignment=require_production_alignment,
        )

    manifest["paths"] = {
        "work_root": str(lane_paths.work_root),
        "retrained_models": str(lane_paths.retrained_models),
        "predictions_csv": str(lane_paths.predictions_csv),
        "fold_summary_csv": str(lane_paths.fold_summary_csv),
        "wf_run_root": str(lane_paths.wf_run_root),
    }
    lane_paths.manifest_json.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("l4_wf_wf1_pipeline_complete", manifest=str(lane_paths.manifest_json))
    manifest["manifest_json"] = str(lane_paths.manifest_json)
    return manifest
