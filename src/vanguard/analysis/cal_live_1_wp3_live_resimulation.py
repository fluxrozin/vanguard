"""CAL-LIVE-1 WP-3: ライブ窓 (07/04-05) の gap / 閾値感度再シミュレーション."""

from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

import structlog

from vanguard.analysis.live_portfolio_gates import evaluate_live_race_portfolio_no_bet_gates
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import LatestPredictionResponse
from vanguard.services.dev_inspection_service import run_dev_dry_run_prediction
from vanguard.services.inference_engine import RealtimeMlEngineResult, predict_race_score_layers
from vanguard.services.prediction_service import _load_portfolio_params
from vanguard.services.race_service import get_race_detail, get_races_by_date

logger = structlog.get_logger()

APPROACH = "cal_live_1_wp3_live_resimulation"
DEFAULT_JSON = Path("artifacts/monitoring/cal_live_1_wp3_live_resimulation_20260709.json")

CalibrationVariant = Literal[
    "raw_normalized",
    "live_calibrated_normalized",
    "live_entry_metrics",
]
ThresholdKey = Literal["0.10", "0.07", "0.05"]

THRESHOLD_VALUES: dict[ThresholdKey, float] = {
    "0.10": 0.10,
    "0.07": 0.07,
    "0.05": 0.05,
}


@dataclass(frozen=True, slots=True)
class GapStats:
    n_races: int
    gap_p50: float
    gap_p90: float
    gap_mean: float
    gap_zero_rate: float
    min_confidence_gap_fire_rate: float


def normalize_win_probs(probs_by_horse: dict[int, float]) -> dict[int, float]:
    """馬番 -> 勝率辞書をレース内合計 1 に正規化する."""
    total = sum(max(v, 0.0) for v in probs_by_horse.values())
    if total <= 0:
        return {}
    return {hn: max(v, 0.0) / total for hn, v in probs_by_horse.items()}


def confidence_gap(probs_by_horse: dict[int, float]) -> float | None:
    """1位と2位の勝率差。2頭未満なら None."""
    if len(probs_by_horse) < 2:
        return None
    ordered = sorted(probs_by_horse.values(), reverse=True)
    return float(ordered[0] - ordered[1])


def summarize_gaps(gaps: list[float], *, threshold: float) -> GapStats:
    """gap リストから分布統計を算出する."""
    if not gaps:
        return GapStats(
            n_races=0,
            gap_p50=0.0,
            gap_p90=0.0,
            gap_mean=0.0,
            gap_zero_rate=0.0,
            min_confidence_gap_fire_rate=0.0,
        )
    import numpy as np

    arr = np.asarray(gaps, dtype=float)
    return GapStats(
        n_races=len(arr),
        gap_p50=float(np.quantile(arr, 0.5)),
        gap_p90=float(np.quantile(arr, 0.9)),
        gap_mean=float(arr.mean()),
        gap_zero_rate=float((arr <= 1e-9).mean()),
        min_confidence_gap_fire_rate=float((arr < threshold).mean()),
    )


def gap_stats_to_dict(stats: GapStats) -> dict[str, float | int]:
    return {
        "n_races": stats.n_races,
        "gap_p50": stats.gap_p50,
        "gap_p90": stats.gap_p90,
        "gap_mean": stats.gap_mean,
        "gap_zero_rate": stats.gap_zero_rate,
        "min_confidence_gap_fire_rate": stats.min_confidence_gap_fire_rate,
    }


def _row_variant_gap(row: dict[str, object], variant: str) -> float | None:
    gaps = row.get("gaps_by_variant")
    if not isinstance(gaps, dict):
        return None
    value = gaps.get(variant)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _row_threshold_pass(row: dict[str, object], variant: str, key: str) -> bool:
    threshold_pass = row.get("threshold_pass")
    if not isinstance(threshold_pass, dict):
        return False
    variant_pass = threshold_pass.get(variant)
    if not isinstance(variant_pass, dict):
        return False
    return variant_pass.get(key) is True


def _entry_metrics_win_probs(latest: LatestPredictionResponse) -> dict[int, float]:
    if not latest.entry_metrics_by_horse:
        return {}
    extracted = {
        int(hn): float(metrics.win_probability)
        for hn, metrics in latest.entry_metrics_by_horse.items()
        if metrics.win_probability is not None
    }
    return extracted


def _analyze_race(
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
    variant_probs: dict[CalibrationVariant, dict[int, float]] = {}
    ml_status = "ok"
    calibration_method = "unknown"
    if isinstance(layers, RealtimeMlEngineResult):
        ml_status = layers.failure_code or "inference_failed"
    else:
        calibration_method = layers.calibration_method
        variant_probs["raw_normalized"] = normalize_win_probs(layers.raw_proba_by_horse)
        variant_probs["live_calibrated_normalized"] = normalize_win_probs(layers.calibrated_proba_by_horse)

    entry_probs = _entry_metrics_win_probs(latest)
    if entry_probs:
        variant_probs["live_entry_metrics"] = entry_probs

    gaps_by_variant: dict[str, float | None] = {
        variant: confidence_gap(probs) for variant, probs in variant_probs.items()
    }

    threshold_pass: dict[str, dict[str, bool]] = {}
    for variant, gap in gaps_by_variant.items():
        if gap is None:
            threshold_pass[variant] = {key: False for key in THRESHOLD_VALUES}
            continue
        threshold_pass[variant] = {key: gap >= value for key, value in THRESHOLD_VALUES.items()}

    gate_win_probs = entry_probs or variant_probs.get("live_calibrated_normalized")
    gate_reasons: list[str] = []
    if gate_win_probs:
        gate_reasons = evaluate_live_race_portfolio_no_bet_gates(
            detail=detail,
            candidate_tickets=latest.tickets,
            win_probs_by_horse=gate_win_probs,
            feature_missing_rate=(
                latest.dev_debug.data_quality.feature_missing_rate
                if latest.dev_debug and latest.dev_debug.data_quality
                else None
            ),
            params=params,
        )

    return {
        "race_id": race_id,
        "race_date": race_date,
        "status": "ok",
        "ml_status": ml_status,
        "calibration_method": calibration_method,
        "decision": latest.decision,
        "no_bet_reason_code": latest.no_bet_reason_code,
        "adopted_ticket_count": len(latest.tickets),
        "reference_ticket_count": len(latest.reference_tickets or []),
        "portfolio_gate_reasons": gate_reasons,
        "gaps_by_variant": gaps_by_variant,
        "threshold_pass": threshold_pass,
        "production_gap_threshold": production_gap_threshold,
        "only_min_confidence_gap_blocker": gate_reasons == ["min_confidence_gap"],
    }


def _aggregate_rows(
    rows: list[dict[str, object]],
    *,
    production_gap_threshold: float,
) -> dict[str, object]:
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    by_date: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in ok_rows:
        by_date[str(row["race_date"])].append(row)

    summary_by_variant: dict[str, dict[str, object]] = {}
    for variant in ("raw_normalized", "live_calibrated_normalized", "live_entry_metrics"):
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

    decision_counts: dict[str, int] = defaultdict(int)
    reason_counts: dict[str, int] = defaultdict(int)
    for row in ok_rows:
        decision_counts[str(row.get("decision", "unknown"))] += 1
        code = row.get("no_bet_reason_code")
        if code:
            reason_counts[str(code)] += 1

    gap_only_rows = [row for row in ok_rows if row.get("only_min_confidence_gap_blocker") is True]
    counterfactual_bet_rate: dict[str, float] = {}
    for key, value in THRESHOLD_VALUES.items():
        would_pass = sum(
            1
            for row in gap_only_rows
            if (gap := _row_variant_gap(row, "live_entry_metrics")) is not None and gap >= value
        )
        counterfactual_bet_rate[key] = would_pass / max(len(ok_rows), 1)

    return {
        "n_races_total": len(rows),
        "n_races_ok": len(ok_rows),
        "by_race_date": {date: len(items) for date, items in by_date.items()},
        "decision_counts": dict(decision_counts),
        "no_bet_reason_counts": dict(reason_counts),
        "adopted_ticket_rate": decision_counts.get("BET", 0) / max(len(ok_rows), 1),
        "summary_by_variant": summary_by_variant,
        "gap_only_blocker_count": len(gap_only_rows),
        "counterfactual_bet_rate_if_only_gap": counterfactual_bet_rate,
    }


def run_cal_live_1_wp3_live_resimulation(
    *,
    race_dates: tuple[str, ...] = ("2026-07-04", "2026-07-05"),
    json_path: Path = DEFAULT_JSON,
    max_workers: int = 4,
) -> dict[str, object]:
    """07/04-05 のライブ再シミュレーションを実行する."""
    params = _load_portfolio_params()
    production_gap_threshold = float(params.no_bet.min_confidence_gap)

    race_jobs: list[tuple[str, str]] = []
    for race_date in race_dates:
        parsed = dt.date.fromisoformat(race_date)
        for race in get_races_by_date(parsed):
            race_jobs.append((race.race_id, race_date))

    rows: list[dict[str, object]] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(
                _analyze_race,
                race_id=race_id,
                race_date=race_date,
                params=params,
                production_gap_threshold=production_gap_threshold,
            )
            for race_id, race_date in race_jobs
        ]
        for future in futures:
            rows.append(future.result())

    summary = _aggregate_rows(rows, production_gap_threshold=production_gap_threshold)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "CAL-LIVE-1",
        "race_dates": list(race_dates),
        "production_min_confidence_gap": production_gap_threshold,
        "production_min_race_ev": float(params.no_bet.min_race_ev),
        "json_path": str(json_path),
        "race_rows": rows,
        "summary": summary,
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    logger.info(
        "cal_live_1_wp3_complete",
        json_path=str(json_path),
        n_races=summary.get("n_races_ok"),
        adopted_rate=summary.get("adopted_ticket_rate"),
    )
    return artifact
