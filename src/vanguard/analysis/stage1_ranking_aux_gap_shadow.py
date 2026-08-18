"""Stage1 ranking_aux 影再学習 + 週次窓 gap 計測 (本番 models 非上書き)."""

from __future__ import annotations

import json
import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import run as run_profitability
from vanguard.analysis.weekly_gap_layer_shadow_diag import (
    WEEK_PREDICTION_CSV,
    _aggregate,
    _analyze_race_layers,
    _csv_gaps_by_race,
)
from vanguard.services.inference_engine import invalidate_cache
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.stage1_calibration_layer import ENV_CALIBRATION_LAYER

logger = structlog.get_logger()

APPROACH = "stage1_ranking_aux_gap_shadow"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_ranking_aux_gap_shadow_20260815")
PROD_MODELS_DIR = Path("artifacts/models")
ENV_MODELS_DIR = "VANGUARD_MODELS_DIR"

WEIGHT_CONFIGS: dict[str, Path] = {
    "w015": Path("configs/backtest/layer1_pure_wf_l4_ranking_aux_w015_shadow_20260815.toml"),
    "w010": Path("configs/backtest/layer1_pure_wf_l4_ranking_aux_w010_shadow_20260815.toml"),
}

BASELINE_A_EVAL = {
    "gap_p50": 0.0610,
    "pass_rate_at_0_10": 0.329,
    "gap_zero_rate": 0.0,
    "source": "weekly_gap_layer_shadow_diag_20260815 eval_lomo_platt (216R)",
}


def parse_run_name_from_toml(config_path: Path) -> str:
    """TOML の [run].name を読む (簡易)."""
    text = config_path.read_text(encoding="utf-8")
    match = re.search(r'(?m)^name\s*=\s*"([^"]+)"', text)
    if match is None:
        msg = f"run.name が無い: {config_path}"
        raise ValueError(msg)
    return match.group(1)


def assemble_shadow_models(*, run_models_dir: Path, shadow_models_dir: Path) -> dict[str, Any]:
    """WF run の models を影へコピーし、eval_lomo を本番から追加する."""
    if not run_models_dir.is_dir():
        msg = f"WF models が無い: {run_models_dir}"
        raise FileNotFoundError(msg)
    shadow_models_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for name in (
        "stage1_model.joblib",
        "stage1_calibrator.joblib",
        "stage1_te_maps.joblib",
        "stage1_feature_columns.json",
        "stage1_ranker.joblib",
        "stage1_ranking_aux.json",
    ):
        src = run_models_dir / name
        if not src.exists():
            msg = f"必須成果物が無い: {src}"
            raise FileNotFoundError(msg)
        shutil.copy2(src, shadow_models_dir / name)
        copied.append(name)

    eval_name = "stage1_calibrator_eval_lomo_platt.joblib"
    eval_src = PROD_MODELS_DIR / eval_name
    if eval_src.exists():
        shutil.copy2(eval_src, shadow_models_dir / eval_name)
        copied.append(eval_name)

    aux = json.loads((shadow_models_dir / "stage1_ranking_aux.json").read_text(encoding="utf-8"))
    feats = json.loads((shadow_models_dir / "stage1_feature_columns.json").read_text(encoding="utf-8"))
    return {
        "shadow_models_dir": str(shadow_models_dir),
        "copied": copied,
        "n_features": len(feats) if isinstance(feats, list) else None,
        "ranking_aux": aux,
        "eval_lomo_copied": eval_name in copied,
    }


def find_run_models_dir(output_root: Path, run_name: str) -> Path:
    """profitability_runner の models 配置を解決する.

    想定パス:
    - ``output_root/<run_name>/models``
    - ``output_root/<run_name>/<timestamp>/models``
    """
    direct = output_root / run_name / "models"
    if direct.is_dir():
        return direct
    stamped = sorted(output_root.glob(f"{run_name}/*/models"))
    if stamped:
        return stamped[-1]
    nested = sorted(output_root.glob(f"**/{run_name}/*/models"))
    if nested:
        return nested[-1]
    msg = f"run models を特定できない: output_root={output_root} run_name={run_name}"
    raise FileNotFoundError(msg)


def run_gap_diag_with_models(
    *,
    models_dir: Path,
    week_labels: tuple[str, ...],
    max_workers: int,
) -> dict[str, Any]:
    """影 models_dir を一時的に有効化して週次窓の gap を測る."""
    params = _load_portfolio_params()
    production_gap_threshold = float(params.no_bet.min_confidence_gap)

    jobs: list[tuple[str, str, str, float | None]] = []
    for week_label in week_labels:
        csv_path = WEEK_PREDICTION_CSV[week_label]
        csv_gaps = _csv_gaps_by_race(csv_path)
        meta = pd.read_csv(csv_path, usecols=["race_id", "race_date"]).drop_duplicates("race_id")
        for race_id_raw, race_date_raw in zip(
            meta["race_id"].astype(str).tolist(),
            meta["race_date"].astype(str).tolist(),
            strict=True,
        ):
            race_id = str(race_id_raw)
            jobs.append((race_id, week_label, str(race_date_raw), csv_gaps.get(race_id)))

    prior_models = os.environ.get(ENV_MODELS_DIR)
    prior_layer = os.environ.get(ENV_CALIBRATION_LAYER)
    os.environ[ENV_MODELS_DIR] = str(models_dir.resolve())
    os.environ[ENV_CALIBRATION_LAYER] = "shadow_dual"
    invalidate_cache()

    rows: list[dict[str, Any]] = []
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    _analyze_race_layers,
                    race_id=race_id,
                    week_label=week_label,
                    race_date=race_date,
                    csv_gap=csv_gap,
                    production_gap_threshold=production_gap_threshold,
                )
                for race_id, week_label, race_date, csv_gap in jobs
            ]
            for future in futures:
                rows.append(future.result())
    finally:
        if prior_models is None:
            os.environ.pop(ENV_MODELS_DIR, None)
        else:
            os.environ[ENV_MODELS_DIR] = prior_models
        if prior_layer is None:
            os.environ.pop(ENV_CALIBRATION_LAYER, None)
        else:
            os.environ[ENV_CALIBRATION_LAYER] = prior_layer
        invalidate_cache()

    overall = _aggregate(rows, production_gap_threshold=production_gap_threshold)
    by_week = {
        week: _aggregate(
            [r for r in rows if r.get("week_label") == week],
            production_gap_threshold=production_gap_threshold,
        )
        for week in week_labels
    }
    return {
        "production_min_confidence_gap": production_gap_threshold,
        "n_jobs": len(jobs),
        "summary": overall,
        "summary_by_week": by_week,
        "race_rows": rows,
    }


def verdict_from_eval_stats(eval_stats: dict[str, Any]) -> dict[str, Any]:
    """計画 KPI に基づく Go/No-Go."""
    p50 = float(eval_stats.get("gap_p50") or 0.0)
    zero = float(eval_stats.get("gap_zero_rate") or 0.0)
    pass_rates = eval_stats.get("threshold_pass_rates") or {}
    pass10 = 0.0
    if isinstance(pass_rates, dict) and isinstance(pass_rates.get("0.10"), dict):
        pass10 = float(pass_rates["0.10"].get("pass_rate") or 0.0)

    p50_go = p50 >= 0.08
    pass_go = pass10 >= 0.50
    zero_ok = zero <= 0.02
    decision = "conditional_go" if zero_ok and (p50_go or pass_go) else "no_go"
    return {
        "decision": decision,
        "gap_p50": p50,
        "pass_rate_at_0_10": pass10,
        "gap_zero_rate": zero,
        "p50_go": p50_go,
        "pass_go": pass_go,
        "zero_ok": zero_ok,
        "baseline_a_eval": BASELINE_A_EVAL,
    }


def run_stage1_ranking_aux_gap_shadow(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    weights: tuple[str, ...] = ("w015", "w010"),
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    skip_train: bool = False,
    max_workers: int = 4,
) -> dict[str, Any]:
    """影 WF → 影 models 組立 → gap 計測 → Go/No-Go."""
    out_root.mkdir(parents=True, exist_ok=True)
    bt_root = out_root / "backtest"
    results: dict[str, Any] = {}

    for weight_key in weights:
        cfg_path = WEIGHT_CONFIGS[weight_key]
        if not cfg_path.exists():
            msg = f"設定が無い: {cfg_path}"
            raise FileNotFoundError(msg)

        weight_dir = out_root / weight_key
        weight_dir.mkdir(parents=True, exist_ok=True)
        shadow_models = weight_dir / "models"
        run_name = parse_run_name_from_toml(cfg_path)

        if not skip_train:
            logger.info("ranking_aux_shadow_train_start", weight=weight_key, config=str(cfg_path))
            run_profitability(cfg_path, bt_root, cli_overrides=None)
            run_models = find_run_models_dir(bt_root, run_name)
            assemble_info = assemble_shadow_models(run_models_dir=run_models, shadow_models_dir=shadow_models)
        else:
            if not (shadow_models / "stage1_ranker.joblib").exists():
                msg = f"skip_train だが影 models が無い: {shadow_models}"
                raise FileNotFoundError(msg)
            assemble_info = {"shadow_models_dir": str(shadow_models), "skipped_train": True}

        gap_artifact = run_gap_diag_with_models(
            models_dir=shadow_models,
            week_labels=week_labels,
            max_workers=max_workers,
        )
        eval_stats = ((gap_artifact.get("summary") or {}).get("summary_by_variant") or {}).get("eval_lomo_platt") or {}
        verdict = verdict_from_eval_stats(eval_stats if isinstance(eval_stats, dict) else {})

        races_path = weight_dir / "gap_race_rows.json"
        races_path.write_text(
            json.dumps(gap_artifact.get("race_rows") or [], ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
        weight_payload = {
            "weight_key": weight_key,
            "config_path": str(cfg_path),
            "run_name": run_name,
            "assemble": assemble_info,
            "gap": {
                "summary": gap_artifact.get("summary"),
                "summary_by_week": gap_artifact.get("summary_by_week"),
                "n_jobs": gap_artifact.get("n_jobs"),
                "production_min_confidence_gap": gap_artifact.get("production_min_confidence_gap"),
            },
            "gap_race_rows_path": str(races_path),
            "verdict": verdict,
        }
        (weight_dir / "gap_result.json").write_text(
            json.dumps(weight_payload, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
        results[weight_key] = weight_payload
        logger.info(
            "ranking_aux_shadow_weight_done",
            weight=weight_key,
            decision=verdict.get("decision"),
            gap_p50=verdict.get("gap_p50"),
            pass10=verdict.get("pass_rate_at_0_10"),
        )

    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "out_root": str(out_root),
        "production_toml_auto_apply": False,
        "promote_models_to_canonical": False,
        "weights": {k: {"verdict": v.get("verdict"), "assemble": v.get("assemble")} for k, v in results.items()},
        "weight_result_paths": {k: str(out_root / k / "gap_result.json") for k in results},
        "baseline_a_eval": BASELINE_A_EVAL,
    }
    (out_root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    return summary
