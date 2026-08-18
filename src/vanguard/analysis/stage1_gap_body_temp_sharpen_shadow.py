"""GAP-BODY-1 C10: eval_lomo 勝率への温度尖鋭化影診断 (再学習なし · 本番非反映)."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.cal_live_1_wp3_live_resimulation import (
    THRESHOLD_VALUES,
    confidence_gap,
    gap_stats_to_dict,
    normalize_win_probs,
    summarize_gaps,
)
from vanguard.analysis.stage1_ranking_aux_gap_shadow import BASELINE_A_EVAL, verdict_from_eval_stats
from vanguard.analysis.weekly_gap_layer_shadow_diag import WEEK_PREDICTION_CSV, _csv_gaps_by_race
from vanguard.services.inference_engine import (
    RealtimeMlEngineResult,
    invalidate_cache,
    predict_race_score_layers,
)
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.stage1_calibration_layer import ENV_CALIBRATION_LAYER

logger = structlog.get_logger()

APPROACH = "stage1_gap_body_temp_sharpen_shadow"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_body_temp_shadow_20260815")
PROD_MODELS_DIR = Path("artifacts/models")
ENV_MODELS_DIR = "VANGUARD_MODELS_DIR"
DEFAULT_TEMPERATURES: tuple[float, ...] = (1.0, 0.85, 0.7, 0.55, 0.4)


def sharpen_win_probs_temperature(
    probs_by_horse: dict[int, float],
    *,
    temperature: float,
) -> dict[int, float]:
    """勝率を logit 温度で尖らせ、レース内合計1に戻す.

    T=1 では入力勝率を正規化しただけになる (恒等).
    """
    if not probs_by_horse:
        return {}
    base = normalize_win_probs(probs_by_horse)
    if abs(float(temperature) - 1.0) < 1e-12:
        return base
    horses = list(base.keys())
    raw = np.asarray([float(base[h]) for h in horses], dtype=np.float64)
    clipped = np.clip(raw, 1e-6, 1.0 - 1e-6)
    logits = np.log(clipped / (1.0 - clipped))
    temp = max(float(temperature), 1e-6)
    sharpened = 1.0 / (1.0 + np.exp(-logits / temp))
    return normalize_win_probs({int(h): float(p) for h, p in zip(horses, sharpened, strict=True)})


def _analyze_race_temperatures(
    *,
    race_id: str,
    week_label: str,
    race_date: str,
    csv_gap: float | None,
    temperatures: tuple[float, ...],
    production_gap_threshold: float,
) -> dict[str, Any]:
    layers = predict_race_score_layers(race_id)
    if isinstance(layers, RealtimeMlEngineResult):
        return {
            "race_id": race_id,
            "week_label": week_label,
            "race_date": race_date,
            "status": "inference_failed",
            "ml_status": layers.failure_code or "inference_failed",
            "gaps_by_temp": {},
            "baseline_eval_gap": None,
            "weekly_csv_gap": csv_gap,
        }

    base = layers.alternate_calibrated_proba_by_horse or layers.calibrated_proba_by_horse
    base_norm = normalize_win_probs(base)
    gaps_by_temp: dict[str, float | None] = {}
    threshold_pass: dict[str, dict[str, bool]] = {}
    for temp in temperatures:
        key = f"T={temp:.2f}"
        sharpened = sharpen_win_probs_temperature(base_norm, temperature=temp)
        gap = confidence_gap(normalize_win_probs(sharpened))
        gaps_by_temp[key] = gap
        if gap is None:
            threshold_pass[key] = {k: False for k in THRESHOLD_VALUES}
        else:
            threshold_pass[key] = {k: bool(gap >= v) for k, v in THRESHOLD_VALUES.items()}

    return {
        "race_id": race_id,
        "week_label": week_label,
        "race_date": race_date,
        "status": "ok",
        "gaps_by_temp": gaps_by_temp,
        "threshold_pass": threshold_pass,
        "baseline_eval_gap": confidence_gap(base_norm),
        "weekly_csv_gap": csv_gap,
        "production_gap_threshold": production_gap_threshold,
    }


def _aggregate_by_temp(
    rows: list[dict[str, Any]],
    *,
    temperatures: tuple[float, ...],
    production_gap_threshold: float,
) -> dict[str, Any]:
    ok_rows = [r for r in rows if r.get("status") == "ok"]
    by_temp: dict[str, Any] = {}
    for temp in temperatures:
        key = f"T={temp:.2f}"
        gaps = []
        for row in ok_rows:
            gmap = row.get("gaps_by_temp")
            if not isinstance(gmap, dict):
                continue
            value = gmap.get(key)
            if isinstance(value, (int, float)):
                gaps.append(float(value))
        stats = summarize_gaps(gaps, threshold=production_gap_threshold)
        threshold_rates: dict[str, Any] = {}
        for tkey, tval in THRESHOLD_VALUES.items():
            passes = 0
            for row in ok_rows:
                pass_map = row.get("threshold_pass")
                if not isinstance(pass_map, dict):
                    continue
                variant_pass = pass_map.get(key)
                if isinstance(variant_pass, dict) and variant_pass.get(tkey) is True:
                    passes += 1
            threshold_rates[tkey] = {
                "pass_count": passes,
                "pass_rate": passes / max(len(ok_rows), 1),
                "threshold": tval,
            }
        eval_stats = {
            "gap_p50": float(stats.gap_p50),
            "gap_zero_rate": float(stats.gap_zero_rate),
            "threshold_pass_rates": threshold_rates,
        }
        by_temp[key] = {
            **gap_stats_to_dict(stats),
            "threshold_pass_rates": threshold_rates,
            "verdict": verdict_from_eval_stats(eval_stats),
        }
    return {
        "n_races_total": len(rows),
        "n_races_ok": len(ok_rows),
        "n_races_failed": sum(1 for r in rows if r.get("status") != "ok"),
        "summary_by_temperature": by_temp,
    }


def run_gap_body_temp_sharpen_shadow(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    models_dir: Path = PROD_MODELS_DIR,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    temperatures: tuple[float, ...] = DEFAULT_TEMPERATURES,
    max_workers: int = 4,
) -> dict[str, Any]:
    """温度グリッドで gap を測り Go/No-Go を書く."""
    out_root.mkdir(parents=True, exist_ok=True)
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
            jobs.append((str(race_id_raw), week_label, str(race_date_raw), csv_gaps.get(str(race_id_raw))))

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
                    _analyze_race_temperatures,
                    race_id=race_id,
                    week_label=week_label,
                    race_date=race_date,
                    csv_gap=csv_gap,
                    temperatures=temperatures,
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

    summary = _aggregate_by_temp(
        rows,
        temperatures=temperatures,
        production_gap_threshold=production_gap_threshold,
    )
    # 最良温度: Go 優先, なければ pass 最大
    best_key = None
    best_verdict: dict[str, Any] = {}
    for key, block in (summary.get("summary_by_temperature") or {}).items():
        verd = block.get("verdict") if isinstance(block, dict) else None
        if not isinstance(verd, dict):
            continue
        decision = str(verd.get("decision") or "")
        if decision in {"go", "conditional_go"}:
            best_key = key
            best_verdict = verd
            break
        if not best_verdict or float(verd.get("pass_rate_at_0_10") or 0) > float(
            best_verdict.get("pass_rate_at_0_10") or 0
        ):
            best_key = key
            best_verdict = verd

    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-BODY-1",
        "work_package": "GB-C10",
        "models_dir": str(models_dir),
        "temperatures": list(temperatures),
        "method": "binary_logit_temperature_then_race_normalize",
        "baseline_a_eval": BASELINE_A_EVAL,
        "summary": summary,
        "best_temperature_key": best_key,
        "best_verdict": best_verdict,
        "production_toml_auto_apply": False,
        "promote_models_to_canonical": False,
        "production_min_confidence_gap": production_gap_threshold,
        "n_jobs": len(jobs),
    }
    (out_root / "temp_sharpen_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    (out_root / "temp_sharpen_race_rows.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "gap_body_temp_sharpen_complete",
        best_key=best_key,
        decision=(best_verdict or {}).get("decision"),
        gap_p50=(best_verdict or {}).get("gap_p50"),
        pass10=(best_verdict or {}).get("pass_rate_at_0_10"),
    )
    return result
