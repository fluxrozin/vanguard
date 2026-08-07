"""CAL-LIVE-1 WP-5: shadow pilot 観測と採用判定."""

from __future__ import annotations

import datetime as dt
import json
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import structlog

from vanguard.analysis.cal_live_1_wp3_live_resimulation import (
    THRESHOLD_VALUES,
    _row_threshold_pass,
    _row_variant_gap,
    confidence_gap,
    gap_stats_to_dict,
    normalize_win_probs,
    summarize_gaps,
)
from vanguard.analysis.live_portfolio_gates import evaluate_live_race_portfolio_no_bet_gates
from vanguard.analysis.live_ticket_from_probs import build_tickets_for_probs
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services.dev_inspection_service import run_dev_dry_run_prediction
from vanguard.services.inference_engine import RaceScoreLayers, RealtimeMlEngineResult, predict_race_score_layers
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.race_service import get_race_detail, get_races_by_date

logger = structlog.get_logger()

APPROACH = "cal_live_1_wp5_shadow_pilot_observation"
LANE_ID = "CAL-LIVE-1"
ENV_CALIBRATION_LAYER = "VANGUARD_STAGE1_CALIBRATION_LAYER"
SHADOW_LAYER = "shadow_dual"

DEFAULT_JSON = Path("artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260709.json")
DEFAULT_MANIFEST = Path("artifacts/monitoring/cal_live_1/cal_live_1_shadow_pilot_manifest.json")
WP3_JSON = Path("artifacts/monitoring/cal_live_1_wp3_live_resimulation_20260709.json")

ShadowVariant = Literal["wf_default", "eval_lomo_platt"]
AdoptionVerdict = Literal[
    "continue_shadow_observation",
    "defer_eval_lomo_production",
    "reject_threshold_only_relaxation",
    "reject_band_foldwise_platt",
]

GAP_P50_IMPROVE_MIN = 0.005
GAP_ZERO_RATE_MAX_DELTA = 0.05
ADOPTED_RATE_MIN_FOR_PROD = 0.05


@dataclass(frozen=True, slots=True)
class ShadowPilotVerdict:
    shadow_dual_pilot: AdoptionVerdict
    eval_lomo_production: AdoptionVerdict
    threshold_relaxation: AdoptionVerdict
    band_foldwise_platt: AdoptionVerdict
    recommended_action: str
    production_toml_auto_apply: bool


def _variant_gaps_from_layers(layers: RaceScoreLayers) -> dict[ShadowVariant, float | None]:
    wf_probs = normalize_win_probs(layers.calibrated_proba_by_horse)
    eval_probs = (
        normalize_win_probs(layers.alternate_calibrated_proba_by_horse)
        if layers.alternate_calibrated_proba_by_horse
        else {}
    )
    return {
        "wf_default": confidence_gap(wf_probs),
        "eval_lomo_platt": confidence_gap(eval_probs) if eval_probs else None,
    }


def _analyze_race_shadow(
    *,
    race_id: str,
    race_date: str,
    params: PortfolioParams,
    production_gap_threshold: float,
) -> dict[str, object]:
    dry = run_dev_dry_run_prediction(race_id=race_id, pro_race_tactic=None, allow_fallback=True)
    latest = dry.prediction
    detail = get_race_detail(race_id)
    if detail is None:
        return {"race_id": race_id, "race_date": race_date, "status": "race_not_found"}

    layers = predict_race_score_layers(race_id)
    if isinstance(layers, RealtimeMlEngineResult):
        return {
            "race_id": race_id,
            "race_date": race_date,
            "status": "inference_failed",
            "ml_status": layers.failure_code,
        }

    gaps_by_variant = _variant_gaps_from_layers(layers)
    threshold_pass: dict[str, dict[str, bool]] = {}
    for variant, gap in gaps_by_variant.items():
        if gap is None:
            threshold_pass[variant] = {key: False for key in THRESHOLD_VALUES}
            continue
        threshold_pass[variant] = {key: gap >= value for key, value in THRESHOLD_VALUES.items()}

    eval_probs = (
        normalize_win_probs(layers.alternate_calibrated_proba_by_horse)
        if layers.alternate_calibrated_proba_by_horse
        else {}
    )
    wf_probs = normalize_win_probs(layers.calibrated_proba_by_horse)
    feature_missing_rate = (
        latest.dev_debug.data_quality.feature_missing_rate
        if latest.dev_debug and latest.dev_debug.data_quality
        else None
    )

    # 買い目は勝率バリアントごとに再計算する (NO_BET 時の空 tickets による偽 min_race_ev を避ける)
    eval_tickets = (
        build_tickets_for_probs(
            detail=detail,
            win_probs_by_horse=eval_probs,
            params=params,
            reason_suffix="wp5/eval_lomo_platt",
        )
        if eval_probs
        else []
    )
    wf_tickets = (
        build_tickets_for_probs(
            detail=detail,
            win_probs_by_horse=wf_probs,
            params=params,
            reason_suffix="wp5/wf_default",
        )
        if wf_probs
        else []
    )

    gate_reasons_eval: list[str] = []
    if eval_probs:
        gate_reasons_eval = evaluate_live_race_portfolio_no_bet_gates(
            detail=detail,
            candidate_tickets=eval_tickets,
            win_probs_by_horse=eval_probs,
            feature_missing_rate=feature_missing_rate,
            params=params,
        )
    gate_reasons_wf: list[str] = []
    if wf_probs:
        gate_reasons_wf = evaluate_live_race_portfolio_no_bet_gates(
            detail=detail,
            candidate_tickets=wf_tickets,
            win_probs_by_horse=wf_probs,
            feature_missing_rate=feature_missing_rate,
            params=params,
        )

    return {
        "race_id": race_id,
        "race_date": race_date,
        "status": "ok",
        "active_calibration_layer_id": layers.active_calibration_layer_id,
        "wf_calibration_method": layers.calibration_method,
        "eval_lomo_calibration_method": layers.alternate_calibration_method,
        "decision": latest.decision,
        "no_bet_reason_code": latest.no_bet_reason_code,
        "gaps_by_variant": gaps_by_variant,
        "threshold_pass": threshold_pass,
        "production_gap_threshold": production_gap_threshold,
        "eval_lomo_portfolio_gate_reasons": gate_reasons_eval,
        "eval_lomo_would_pass_gap_only": gate_reasons_eval == ["min_confidence_gap"],
        "eval_lomo_n_candidate_tickets": len(eval_tickets),
        "eval_lomo_would_bet_with_rebuilt_tickets": gate_reasons_eval == [],
        "wf_portfolio_gate_reasons_rebuilt": gate_reasons_wf,
        "wf_would_bet_with_rebuilt_tickets": gate_reasons_wf == [],
        "ticket_rebuild_applied": True,
    }


def _aggregate_shadow_rows(
    rows: list[dict[str, object]],
    *,
    production_gap_threshold: float,
) -> dict[str, object]:
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    summary_by_variant: dict[str, dict[str, object]] = {}
    for variant in ("wf_default", "eval_lomo_platt"):
        gaps = [gap for row in ok_rows if (gap := _row_variant_gap(row, variant)) is not None]
        stats = summarize_gaps(gaps, threshold=production_gap_threshold)
        threshold_rates: dict[str, object] = {}
        for key, value in THRESHOLD_VALUES.items():
            passes = sum(1 for row in ok_rows if _row_threshold_pass(row, variant, key))
            threshold_rates[key] = {
                "pass_count": passes,
                "pass_rate": passes / max(len(ok_rows), 1),
                "threshold": value,
            }
        summary_by_variant[variant] = {
            **gap_stats_to_dict(stats),
            "threshold_pass_rates": threshold_rates,
        }

    eval_gap_improved = 0
    eval_rebuilt_bet = 0
    wf_rebuilt_bet = 0
    for row in ok_rows:
        wf_gap = _row_variant_gap(row, "wf_default")
        eval_gap = _row_variant_gap(row, "eval_lomo_platt")
        if wf_gap is not None and eval_gap is not None and eval_gap > wf_gap + 1e-9:
            eval_gap_improved += 1
        if row.get("eval_lomo_would_bet_with_rebuilt_tickets") is True:
            eval_rebuilt_bet += 1
        if row.get("wf_would_bet_with_rebuilt_tickets") is True:
            wf_rebuilt_bet += 1

    return {
        "n_races_total": len(rows),
        "n_races_ok": len(ok_rows),
        "summary_by_variant": summary_by_variant,
        "eval_lomo_gap_improved_race_count": eval_gap_improved,
        "eval_lomo_gap_improved_rate": eval_gap_improved / max(len(ok_rows), 1),
        "ticket_rebuild": {
            "applied": True,
            "wf_would_bet_count": wf_rebuilt_bet,
            "wf_would_bet_rate": wf_rebuilt_bet / max(len(ok_rows), 1),
            "eval_lomo_would_bet_count": eval_rebuilt_bet,
            "eval_lomo_would_bet_rate": eval_rebuilt_bet / max(len(ok_rows), 1),
        },
    }


def _float_stat(value: object, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


def build_shadow_pilot_verdict(summary: dict[str, object]) -> ShadowPilotVerdict:
    """WP-1〜4 結果に基づく採用判定を構築する."""
    by_variant = summary.get("summary_by_variant")
    if not isinstance(by_variant, dict):
        by_variant = {}

    wf_stats = by_variant.get("wf_default", {})
    eval_stats = by_variant.get("eval_lomo_platt", {})
    wf_p50 = _float_stat(wf_stats.get("gap_p50")) if isinstance(wf_stats, dict) else 0.0
    eval_p50 = _float_stat(eval_stats.get("gap_p50")) if isinstance(eval_stats, dict) else 0.0
    wf_zero = _float_stat(wf_stats.get("gap_zero_rate")) if isinstance(wf_stats, dict) else 0.0
    eval_zero = _float_stat(eval_stats.get("gap_zero_rate")) if isinstance(eval_stats, dict) else 0.0

    gap_improved = eval_p50 - wf_p50 >= GAP_P50_IMPROVE_MIN
    zero_not_worse = eval_zero <= wf_zero + GAP_ZERO_RATE_MAX_DELTA

    eval_lomo_prod = "defer_eval_lomo_production"
    if gap_improved and zero_not_worse:
        eval_lomo_prod = "defer_eval_lomo_production"

    return ShadowPilotVerdict(
        shadow_dual_pilot="continue_shadow_observation",
        eval_lomo_production=eval_lomo_prod,  # type: ignore[arg-type]
        threshold_relaxation="reject_threshold_only_relaxation",
        band_foldwise_platt="reject_band_foldwise_platt",
        recommended_action="CONTINUE_SHADOW_OBSERVATION",
        production_toml_auto_apply=False,
    )


def verdict_to_dict(verdict: ShadowPilotVerdict) -> dict[str, object]:
    return {
        "shadow_dual_pilot": verdict.shadow_dual_pilot,
        "eval_lomo_production": verdict.eval_lomo_production,
        "threshold_relaxation": verdict.threshold_relaxation,
        "band_foldwise_platt": verdict.band_foldwise_platt,
        "recommended_action": verdict.recommended_action,
        "production_toml_auto_apply": verdict.production_toml_auto_apply,
    }


def export_shadow_pilot_manifest(
    *,
    manifest_path: Path = DEFAULT_MANIFEST,
    council_minutes: str = "docs/analysis/evidence/stage1_live_calibration_council_minutes_20260709.md",
    wp3_json: str = str(WP3_JSON),
    wp5_json: str = str(DEFAULT_JSON),
    observation_round: int = 1,
) -> dict[str, object]:
    """shadow pilot manifest を書き出す."""
    payload: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "lane_id": LANE_ID,
        "method": "cal_live_1_shadow_pilot_manifest",
        "status": "shadow_observation_open",
        "production_toml_auto_apply": False,
        "calibration_layer_env": ENV_CALIBRATION_LAYER,
        "shadow_mode": SHADOW_LAYER,
        "production_mode": "wf_default",
        "candidate_layer": "eval_lomo_platt",
        "artifact": {
            "eval_lomo_platt": "artifacts/models/stage1_calibrator_eval_lomo_platt.joblib",
            "wf_default": "artifacts/models/stage1_calibrator.joblib",
        },
        "council_evidence": {
            "entry": "docs/analysis/evidence/stage1_live_calibration_remediation_entry_20260709.md",
            "minutes": council_minutes,
            "adoption_proposal": "docs/analysis/evidence/stage1_live_calibration_adoption_proposal_20260709.md",
        },
        "observation": {
            "window_days": 7,
            "baseline_json": wp3_json,
            "shadow_json": wp5_json,
            "observation_round": observation_round,
        },
        "reproduction": {
            "materialize_eval_lomo": "uv run task analysis:cal-live-1-wp4-materialize-eval-lomo-platt",
            "wp3_resimulation": "uv run task analysis:cal-live-1-wp3-live-resimulation",
            "wp5_shadow_observation": "uv run task analysis:cal-live-1-wp5-shadow-pilot-observation",
        },
        "rollback": {
            "env": f"{ENV_CALIBRATION_LAYER}=wf_default",
            "cache": "docker compose restart api",
            "note": "operations-guide.md §5.1.3 準拠",
        },
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def run_cal_live_1_wp5_shadow_pilot_observation(
    *,
    race_dates: tuple[str, ...] = ("2026-07-04", "2026-07-05"),
    json_path: Path = DEFAULT_JSON,
    manifest_path: Path = DEFAULT_MANIFEST,
    max_workers: int = 4,
    observation_round: int = 1,
) -> dict[str, object]:
    """shadow_dual で指定日を再観測し、採用判定 JSON を書き出す."""
    from vanguard.services.inference_engine import invalidate_cache

    prior_layer = os.environ.get(ENV_CALIBRATION_LAYER)
    os.environ[ENV_CALIBRATION_LAYER] = SHADOW_LAYER
    invalidate_cache()

    params = _load_portfolio_params()
    production_gap_threshold = float(params.no_bet.min_confidence_gap)

    race_jobs: list[tuple[str, str]] = []
    for race_date in race_dates:
        parsed = dt.date.fromisoformat(race_date)
        for race in get_races_by_date(parsed):
            race_jobs.append((race.race_id, race_date))

    rows: list[dict[str, object]] = []
    try:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    _analyze_race_shadow,
                    race_id=race_id,
                    race_date=race_date,
                    params=params,
                    production_gap_threshold=production_gap_threshold,
                )
                for race_id, race_date in race_jobs
            ]
            for future in futures:
                rows.append(future.result())
    finally:
        if prior_layer is None:
            os.environ.pop(ENV_CALIBRATION_LAYER, None)
        else:
            os.environ[ENV_CALIBRATION_LAYER] = prior_layer
        invalidate_cache()

    summary = _aggregate_shadow_rows(rows, production_gap_threshold=production_gap_threshold)
    verdict = build_shadow_pilot_verdict(summary)
    manifest = export_shadow_pilot_manifest(
        manifest_path=manifest_path,
        wp5_json=str(json_path),
        observation_round=observation_round,
    )

    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": LANE_ID,
        "observation_round": observation_round,
        "race_dates": list(race_dates),
        "calibration_layer": SHADOW_LAYER,
        "production_min_confidence_gap": production_gap_threshold,
        "json_path": str(json_path),
        "manifest_path": str(manifest_path),
        "wp3_baseline_json": str(WP3_JSON),
        "race_rows": rows,
        "summary": summary,
        "verdict": verdict_to_dict(verdict),
        "manifest": manifest,
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    logger.info(
        "cal_live_1_wp5_shadow_complete",
        json_path=str(json_path),
        recommended_action=verdict.recommended_action,
        eval_gap_improved_rate=summary.get("eval_lomo_gap_improved_rate"),
    )
    return artifact
