"""GAP-BODY-1 期間追随スモーク: 影 WF → gap 計測 (本番非上書き)."""

from __future__ import annotations

import json
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.profitability_runner import run as run_profitability
from vanguard.analysis.stage1_ranking_aux_gap_shadow import (
    BASELINE_A_EVAL,
    find_run_models_dir,
    parse_run_name_from_toml,
    run_gap_diag_with_models,
    verdict_from_eval_stats,
)

logger = structlog.get_logger()

APPROACH = "stage1_gap_body_period_smoke"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_body_shadow_20260815")
SMOKE_CONFIG = Path("configs/backtest/layer1_pure_wf_gap_body_period_smoke_20260815.toml")
PROD_MODELS_DIR = Path("artifacts/models")


def assemble_period_shadow_models(*, run_models_dir: Path, shadow_models_dir: Path) -> dict[str, Any]:
    """WF models を影へコピーする (ranker は任意 · eval_lomo は本番から追加)."""
    if not run_models_dir.is_dir():
        msg = f"WF models が無い: {run_models_dir}"
        raise FileNotFoundError(msg)
    shadow_models_dir.mkdir(parents=True, exist_ok=True)
    required = (
        "stage1_model.joblib",
        "stage1_calibrator.joblib",
        "stage1_te_maps.joblib",
        "stage1_feature_columns.json",
    )
    copied: list[str] = []
    for name in required:
        src = run_models_dir / name
        if not src.exists():
            msg = f"必須成果物が無い: {src}"
            raise FileNotFoundError(msg)
        shutil.copy2(src, shadow_models_dir / name)
        copied.append(name)

    for optional in ("stage1_ranker.joblib", "stage1_ranking_aux.json"):
        src = run_models_dir / optional
        if src.exists():
            shutil.copy2(src, shadow_models_dir / optional)
            copied.append(optional)

    eval_name = "stage1_calibrator_eval_lomo_platt.joblib"
    eval_src = PROD_MODELS_DIR / eval_name
    if eval_src.exists():
        shutil.copy2(eval_src, shadow_models_dir / eval_name)
        copied.append(eval_name)

    feats = json.loads((shadow_models_dir / "stage1_feature_columns.json").read_text(encoding="utf-8"))
    return {
        "shadow_models_dir": str(shadow_models_dir),
        "copied": copied,
        "n_features": len(feats) if isinstance(feats, list) else None,
        "eval_lomo_copied": eval_name in copied,
        "ranker_present": "stage1_ranker.joblib" in copied,
    }


def run_gap_body_period_smoke(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    config_path: Path = SMOKE_CONFIG,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    skip_train: bool = False,
    max_workers: int = 4,
) -> dict[str, Any]:
    """期間追随スモークを実行し Go/No-Go を書く."""
    out_root.mkdir(parents=True, exist_ok=True)
    bt_root = out_root / "backtest"
    shadow_models = out_root / "models"
    run_name = parse_run_name_from_toml(config_path)

    mtime_path = out_root / "prod_models_mtime_before.json"
    if not mtime_path.exists():
        mt = {
            n: os.path.getmtime(PROD_MODELS_DIR / n)
            for n in (
                "stage1_model.joblib",
                "stage1_feature_columns.json",
                "stage1_calibrator.joblib",
            )
            if (PROD_MODELS_DIR / n).exists()
        }
        mtime_path.write_text(json.dumps(mt, indent=2) + "\n", encoding="utf-8")

    if not skip_train:
        logger.info("gap_body_period_smoke_train_start", config=str(config_path))
        run_profitability(config_path, bt_root, cli_overrides=None)
        run_models = find_run_models_dir(bt_root, run_name)
        assemble = assemble_period_shadow_models(run_models_dir=run_models, shadow_models_dir=shadow_models)
    else:
        if not (shadow_models / "stage1_model.joblib").exists():
            msg = f"skip_train だが影 models が無い: {shadow_models}"
            raise FileNotFoundError(msg)
        assemble = {"shadow_models_dir": str(shadow_models), "skipped_train": True}

    gap_artifact = run_gap_diag_with_models(
        models_dir=shadow_models,
        week_labels=week_labels,
        max_workers=max_workers,
    )
    eval_stats = ((gap_artifact.get("summary") or {}).get("summary_by_variant") or {}).get("eval_lomo_platt") or {}
    verdict = verdict_from_eval_stats(eval_stats if isinstance(eval_stats, dict) else {})

    races_path = out_root / "gap_race_rows.json"
    races_path.write_text(
        json.dumps(gap_artifact.get("race_rows") or [], ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-BODY-1",
        "config_path": str(config_path),
        "run_name": run_name,
        "assemble": assemble,
        "baseline_a_eval": BASELINE_A_EVAL,
        "verdict": verdict,
        "gap": {
            "summary": gap_artifact.get("summary"),
            "summary_by_week": gap_artifact.get("summary_by_week"),
            "n_jobs": gap_artifact.get("n_jobs"),
            "production_min_confidence_gap": gap_artifact.get("production_min_confidence_gap"),
        },
        "gap_race_rows_path": str(races_path),
        "production_toml_auto_apply": False,
        "promote_models_to_canonical": False,
    }
    (out_root / "gap_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "gap_body_period_smoke_complete",
        decision=verdict.get("decision"),
        gap_p50=verdict.get("gap_p50"),
        pass10=verdict.get("pass_rate_at_0_10"),
    )
    return result
