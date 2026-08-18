"""GAP-BODY-1 二重 KPI: 影 models で週次 pred_proba を差し替え、ROI 影まで評価する."""

from __future__ import annotations

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.stage1_gap_body_temp_roi_shadow import _sum_metrics
from vanguard.analysis.stage1_ranking_aux_gap_shadow import verdict_from_eval_stats
from vanguard.services.inference_engine import (
    RealtimeMlEngineResult,
    invalidate_cache,
    predict_race_score_layers,
)
from vanguard.services.stage1_calibration_layer import ENV_CALIBRATION_LAYER

logger = structlog.get_logger()

APPROACH = "stage1_gap_body_dual_kpi_lgbm_cap"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_body_dual_kpi_lgbm_cap_20260815")
DEFAULT_MODELS_DIR = Path("artifacts/monitoring/stage1_gap_body_objective_shadow_20260815/obj_lgbm_cap/models")
DEFAULT_GAP_RESULT = Path("artifacts/monitoring/stage1_gap_body_objective_shadow_20260815/obj_lgbm_cap/gap_result.json")
MVP_WEEKLY = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_PORTFOLIO_CONFIG = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
ENV_MODELS_DIR = "VANGUARD_MODELS_DIR"
VARIANT = "shadow_dual_lgbm_cap"


def _proba_from_layers(layers: Any) -> dict[int, float] | None:
    alt = getattr(layers, "alternate_calibrated_proba_by_horse", None)
    if isinstance(alt, dict) and alt:
        return {int(k): float(v) for k, v in alt.items()}
    cal = getattr(layers, "calibrated_proba_by_horse", None)
    if isinstance(cal, dict) and cal:
        return {int(k): float(v) for k, v in cal.items()}
    return None


def regenerate_week_predictions_with_models(
    *,
    week_label: str,
    models_dir: Path,
    out_csv: Path,
    max_workers: int = 4,
) -> dict[str, Any]:
    """週次 CSV の race 集合を保ち、pred_proba だけ影 models で差し替える."""
    src = MVP_WEEKLY / f"{week_label}_predictions_meta_week.csv"
    if not src.is_file():
        msg = f"予測 CSV が無い: {src}"
        raise FileNotFoundError(msg)
    base = pd.read_csv(src)
    race_ids = sorted(base["race_id"].astype(str).unique().tolist())

    prior_models = os.environ.get(ENV_MODELS_DIR)
    prior_layer = os.environ.get(ENV_CALIBRATION_LAYER)
    os.environ[ENV_MODELS_DIR] = str(models_dir.resolve())
    os.environ[ENV_CALIBRATION_LAYER] = "shadow_dual"
    invalidate_cache()

    proba_by_race: dict[str, dict[int, float]] = {}
    failed: list[str] = []
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(predict_race_score_layers, rid): rid for rid in race_ids}
            for fut, rid in futures.items():
                layers = fut.result()
                if isinstance(layers, RealtimeMlEngineResult):
                    failed.append(rid)
                    continue
                probs = _proba_from_layers(layers)
                if not probs:
                    failed.append(rid)
                    continue
                proba_by_race[rid] = probs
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

    out = base.copy()
    new_proba = out["pred_proba"].astype(float).copy()
    for idx, rid, hn_raw in zip(
        out.index,
        out["race_id"].astype(str),
        pd.to_numeric(out["horse_number"], errors="coerce"),
        strict=True,
    ):
        if rid not in proba_by_race or pd.isna(hn_raw):
            continue
        hn = int(hn_raw)
        if hn in proba_by_race[rid]:
            new_proba.loc[idx] = proba_by_race[rid][hn]
    out["pred_proba"] = new_proba
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_csv, index=False)
    return {
        "week_label": week_label,
        "n_races": len(race_ids),
        "n_ok": len(proba_by_race),
        "n_failed": len(failed),
        "failed_sample": failed[:10],
        "out_csv": str(out_csv),
    }


def _roi_dual_verdict(
    *,
    weeks: dict[str, Any],
    aggregate: dict[str, Any],
) -> dict[str, Any]:
    primary = aggregate["primary"]
    shadow = aggregate["shadow"]
    week_ok = []
    week_worse = 0
    for week_label, block in weeks.items():
        p = float(block["primary"]["roi"])
        s = float(block["shadow"]["roi"])
        ok = s + 1e-12 >= p
        week_ok.append({"week_label": week_label, "primary_roi": p, "shadow_roi": s, "non_inferior": ok})
        if not ok:
            week_worse += 1
    strict = all(row["non_inferior"] for row in week_ok)
    relaxed = float(shadow["roi"]) + 1e-12 >= float(primary["roi"]) and week_worse <= 1
    return {
        "strict_all_weeks_non_inferior": strict,
        "relaxed_aggregate_and_le1_week_worse": relaxed,
        "weeks_worse_count": week_worse,
        "week_rows": week_ok,
        "roi_pass": bool(strict or relaxed),
    }


def run_dual_kpi_lgbm_cap(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    models_dir: Path = DEFAULT_MODELS_DIR,
    gap_result_path: Path = DEFAULT_GAP_RESULT,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    portfolio_config_path: Path = DEFAULT_PORTFOLIO_CONFIG,
    max_workers: int = 4,
) -> dict[str, Any]:
    """差 KPI(既存) + 影予測 ROI を二重判定する."""
    out_root.mkdir(parents=True, exist_ok=True)
    if not models_dir.is_dir():
        msg = f"影 models が無い: {models_dir}"
        raise FileNotFoundError(msg)
    if not gap_result_path.is_file():
        msg = f"gap_result が無い: {gap_result_path}"
        raise FileNotFoundError(msg)

    gap_payload = json.loads(gap_result_path.read_text(encoding="utf-8"))
    gap_verdict = gap_payload.get("verdict") if isinstance(gap_payload.get("verdict"), dict) else {}
    # 念のため stats から再判定
    eval_stats = (((gap_payload.get("gap") or {}).get("summary") or {}).get("summary_by_variant") or {}).get(
        "eval_lomo_platt"
    ) or {}
    if isinstance(eval_stats, dict) and eval_stats:
        gap_verdict = verdict_from_eval_stats(
            {
                "gap_p50": eval_stats.get("gap_p50"),
                "gap_zero_rate": eval_stats.get("gap_zero_rate"),
                "threshold_pass_rates": eval_stats.get("threshold_pass_rates"),
            }
        )

    week_results: dict[str, Any] = {}
    regen_meta: dict[str, Any] = {}
    for week_label in week_labels:
        pred_out = out_root / f"{week_label}_predictions_dual_lgbm_cap.csv"
        regen_meta[week_label] = regenerate_week_predictions_with_models(
            week_label=week_label,
            models_dir=models_dir,
            out_csv=pred_out,
            max_workers=max_workers,
        )
        week_json = json.loads((MVP_WEEKLY / f"{week_label}.json").read_text(encoding="utf-8"))
        run_meta_path = Path(str(week_json["run_meta_path"]))
        cmd = [
            "uv",
            "run",
            "task",
            "analysis:rerun-portfolio-audit-week",
            "--",
            "--week-label",
            week_label,
            "--run-meta-path",
            str(run_meta_path),
            "--predictions-week-path",
            str(pred_out),
            "--portfolio-config-path",
            str(portfolio_config_path),
            "--variant-label",
            VARIANT,
            "--no-sync-run-meta",
        ]
        logger.info("dual_kpi_audit_start", week_label=week_label)
        subprocess.run(cmd, check=True)
        metrics_path = MVP_WEEKLY / f"{week_label}_{VARIANT}_metrics_by_bet_type.json"
        shadow_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        (out_root / metrics_path.name).write_text(
            json.dumps(shadow_metrics, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        primary_path = MVP_WEEKLY / f"{week_label}_metrics_by_bet_type.json"
        primary_metrics = json.loads(primary_path.read_text(encoding="utf-8"))
        week_results[week_label] = {
            "primary": _sum_metrics(primary_metrics),
            "shadow": _sum_metrics(shadow_metrics),
            "regen": regen_meta[week_label],
        }

    def _agg(side: str) -> dict[str, float]:
        bet = sum(float(week_results[w][side]["total_bet"]) for w in week_labels)
        ret = sum(float(week_results[w][side]["total_return"]) for w in week_labels)
        nb = sum(float(week_results[w][side]["n_bets"]) for w in week_labels)
        return {
            "n_bets": nb,
            "total_bet": bet,
            "total_return": ret,
            "roi": (ret / bet) if bet > 0 else 0.0,
        }

    aggregate = {
        "primary": _agg("primary"),
        "shadow": _agg("shadow"),
    }
    aggregate["delta_roi"] = aggregate["shadow"]["roi"] - aggregate["primary"]["roi"]
    aggregate["delta_n_bets"] = aggregate["shadow"]["n_bets"] - aggregate["primary"]["n_bets"]
    roi_verdict = _roi_dual_verdict(weeks=week_results, aggregate=aggregate)

    gap_pass = str(gap_verdict.get("decision") or "") in {"go", "conditional_go"}
    roi_pass = bool(roi_verdict.get("roi_pass"))
    dual_decision = "conditional_go" if gap_pass and roi_pass else "no_go"

    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-BODY-1",
        "work_package": "GB-DKPI",
        "models_dir": str(models_dir),
        "gap_result_path": str(gap_result_path),
        "gap_verdict": gap_verdict,
        "gap_pass": gap_pass,
        "roi_verdict": roi_verdict,
        "roi_pass": roi_pass,
        "dual_decision": dual_decision,
        "weeks": week_results,
        "aggregate": aggregate,
        "regen_meta": regen_meta,
        "production_toml_auto_apply": False,
        "threshold_relaxation": False,
    }
    (out_root / "dual_kpi_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "dual_kpi_complete",
        dual_decision=dual_decision,
        gap_pass=gap_pass,
        roi_pass=roi_pass,
    )
    return result
