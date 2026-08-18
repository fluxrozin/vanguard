"""週次窓の予測差を校正レイヤ別に影診断する (本番設定不変)."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.cal_live_1_wp3_live_resimulation import (
    THRESHOLD_VALUES,
    confidence_gap,
    gap_stats_to_dict,
    normalize_win_probs,
    summarize_gaps,
)
from vanguard.services.inference_engine import (
    RealtimeMlEngineResult,
    invalidate_cache,
    predict_race_score_layers,
)
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.stage1_calibration_layer import ENV_CALIBRATION_LAYER

logger = structlog.get_logger()

APPROACH = "weekly_gap_layer_shadow_diag"
SHADOW_LAYER = "shadow_dual"
DEFAULT_OUT_DIR = Path("artifacts/monitoring/mvp_weekly/shadow_gap_layer_diag_20260815")

WEEK_PREDICTION_CSV: dict[str, Path] = {
    "2026w30": Path("artifacts/monitoring/mvp_weekly/2026w30_predictions_meta_week.csv"),
    "2026w31": Path("artifacts/monitoring/mvp_weekly/2026w31_predictions_meta_week.csv"),
    "2026w32": Path("artifacts/monitoring/mvp_weekly/2026w32_predictions_meta_week.csv"),
}

LayerVariant = str  # raw_normalized | wf_default | eval_lomo_platt | weekly_csv_pred_proba


def _csv_gaps_by_race(path: Path, *, proba_col: str = "pred_proba") -> dict[str, float]:
    df = pd.read_csv(path)
    if proba_col not in df.columns:
        msg = f"{path} に {proba_col} が無い"
        raise ValueError(msg)
    out: dict[str, float] = {}
    for race_id, race_df in df.groupby(df["race_id"].astype(str)):
        probs = {
            int(hn): float(p)
            for hn, p in zip(
                pd.to_numeric(race_df["horse_number"], errors="coerce"),
                pd.to_numeric(race_df[proba_col], errors="coerce"),
                strict=True,
            )
            if pd.notna(hn) and pd.notna(p)
        }
        gap = confidence_gap(probs)
        if gap is not None:
            out[str(race_id)] = gap
    return out


def _analyze_race_layers(
    *,
    race_id: str,
    week_label: str,
    race_date: str,
    csv_gap: float | None,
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
            "gaps_by_variant": {"weekly_csv_pred_proba": csv_gap},
        }

    gaps: dict[str, float | None] = {
        "raw_normalized": confidence_gap(normalize_win_probs(layers.raw_proba_by_horse)),
        "wf_default": confidence_gap(normalize_win_probs(layers.calibrated_proba_by_horse)),
        "eval_lomo_platt": (
            confidence_gap(normalize_win_probs(layers.alternate_calibrated_proba_by_horse))
            if layers.alternate_calibrated_proba_by_horse
            else None
        ),
        "weekly_csv_pred_proba": csv_gap,
    }
    threshold_pass: dict[str, dict[str, bool]] = {}
    for variant, gap in gaps.items():
        if gap is None:
            threshold_pass[variant] = {key: False for key in THRESHOLD_VALUES}
            continue
        threshold_pass[variant] = {key: bool(gap >= value) for key, value in THRESHOLD_VALUES.items()}

    return {
        "race_id": race_id,
        "week_label": week_label,
        "race_date": race_date,
        "status": "ok",
        "active_calibration_layer_id": layers.active_calibration_layer_id,
        "wf_calibration_method": layers.calibration_method,
        "eval_lomo_calibration_method": layers.alternate_calibration_method,
        "gaps_by_variant": gaps,
        "threshold_pass": threshold_pass,
        "production_gap_threshold": production_gap_threshold,
        "eval_gap_gt_wf": (
            gaps["eval_lomo_platt"] is not None
            and gaps["wf_default"] is not None
            and float(gaps["eval_lomo_platt"]) > float(gaps["wf_default"]) + 1e-9
        ),
    }


def _row_gap(row: dict[str, Any], variant: str) -> float | None:
    gaps = row.get("gaps_by_variant")
    if not isinstance(gaps, dict):
        return None
    value = gaps.get(variant)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _aggregate(rows: list[dict[str, Any]], *, production_gap_threshold: float) -> dict[str, Any]:
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    variants = ("weekly_csv_pred_proba", "raw_normalized", "wf_default", "eval_lomo_platt")
    summary_by_variant: dict[str, Any] = {}
    for variant in variants:
        gaps = [gap for row in ok_rows if (gap := _row_gap(row, variant)) is not None]
        stats = summarize_gaps(gaps, threshold=production_gap_threshold)
        threshold_rates: dict[str, Any] = {}
        for key, value in THRESHOLD_VALUES.items():
            passes = 0
            for row in ok_rows:
                pass_map = row.get("threshold_pass")
                if not isinstance(pass_map, dict):
                    continue
                variant_pass = pass_map.get(variant)
                if isinstance(variant_pass, dict) and variant_pass.get(key) is True:
                    passes += 1
            threshold_rates[key] = {
                "pass_count": passes,
                "pass_rate": passes / max(len(ok_rows), 1),
                "threshold": value,
            }
        summary_by_variant[variant] = {
            **gap_stats_to_dict(stats),
            "threshold_pass_rates": threshold_rates,
        }

    eval_gt_wf = sum(1 for row in ok_rows if row.get("eval_gap_gt_wf") is True)
    return {
        "n_races_total": len(rows),
        "n_races_ok": len(ok_rows),
        "n_races_failed": sum(1 for row in rows if row.get("status") != "ok"),
        "summary_by_variant": summary_by_variant,
        "eval_lomo_gap_improved_vs_wf_count": eval_gt_wf,
        "eval_lomo_gap_improved_vs_wf_rate": eval_gt_wf / max(len(ok_rows), 1),
    }


def run_weekly_gap_layer_shadow_diag(
    *,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    out_dir: Path = DEFAULT_OUT_DIR,
    max_workers: int = 4,
) -> dict[str, Any]:
    """週次 CSV のレースを shadow_dual で再推論し、レイヤ別 gap を書き出す."""
    params = _load_portfolio_params()
    production_gap_threshold = float(params.no_bet.min_confidence_gap)

    jobs: list[tuple[str, str, str, float | None]] = []
    for week_label in week_labels:
        csv_path = WEEK_PREDICTION_CSV.get(week_label)
        if csv_path is None or not csv_path.exists():
            msg = f"週次予測 CSV が無い: {week_label}"
            raise FileNotFoundError(msg)
        csv_gaps = _csv_gaps_by_race(csv_path)
        meta = pd.read_csv(csv_path, usecols=["race_id", "race_date"]).drop_duplicates("race_id")
        for race_id_raw, race_date_raw in zip(
            meta["race_id"].astype(str).tolist(),
            meta["race_date"].astype(str).tolist(),
            strict=True,
        ):
            race_id = str(race_id_raw)
            jobs.append((race_id, week_label, str(race_date_raw), csv_gaps.get(race_id)))

    prior_layer = os.environ.get(ENV_CALIBRATION_LAYER)
    os.environ[ENV_CALIBRATION_LAYER] = SHADOW_LAYER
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
        if prior_layer is None:
            os.environ.pop(ENV_CALIBRATION_LAYER, None)
        else:
            os.environ[ENV_CALIBRATION_LAYER] = prior_layer
        invalidate_cache()

    overall = _aggregate(rows, production_gap_threshold=production_gap_threshold)
    by_week: dict[str, Any] = {}
    for week_label in week_labels:
        week_rows = [row for row in rows if row.get("week_label") == week_label]
        by_week[week_label] = _aggregate(week_rows, production_gap_threshold=production_gap_threshold)

    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "gap_layer_diag.json"
    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "calibration_layer_forced": SHADOW_LAYER,
        "production_toml_auto_apply": False,
        "production_min_confidence_gap": production_gap_threshold,
        "week_labels": list(week_labels),
        "n_jobs": len(jobs),
        "json_path": str(json_path),
        "summary": overall,
        "summary_by_week": by_week,
        "race_rows": rows,
        "note": ("影診断のみ。本番 .env / TOML は変更しない。shadow_dual では calibrated=wf · alternate=eval_lomo。"),
    }
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info(
        "weekly_gap_layer_shadow_diag_complete",
        json_path=str(json_path),
        n_ok=overall.get("n_races_ok"),
        eval_improve_rate=overall.get("eval_lomo_gap_improved_vs_wf_rate"),
    )
    return artifact
