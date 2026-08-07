"""週次 predictions から 1位-2位勝率ギャップ監視を算出する."""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    rank = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = math.floor(rank)
    hi = math.ceil(rank)
    if lo == hi:
        return float(sorted_vals[lo])
    weight = rank - lo
    return float(sorted_vals[lo] * (1.0 - weight) + sorted_vals[hi] * weight)


def compute_race_confidence_gaps_from_predictions(
    *,
    predictions_path: Path,
    proba_column: str = "pred_proba",
) -> list[float]:
    """レースごとの top1-top2 pred_proba 差を返す."""
    if not predictions_path.is_file():
        return []
    by_race: dict[str, list[float]] = {}
    with predictions_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or proba_column not in reader.fieldnames or "race_id" not in reader.fieldnames:
            return []
        for row in reader:
            race_id = str(row.get("race_id", "")).strip()
            if not race_id:
                continue
            try:
                proba = float(row.get(proba_column, "") or "nan")
            except ValueError:
                continue
            if not math.isfinite(proba):
                continue
            by_race.setdefault(race_id, []).append(proba)

    gaps: list[float] = []
    for probs in by_race.values():
        if len(probs) < 2:
            continue
        ordered = sorted(probs, reverse=True)
        gaps.append(float(ordered[0] - ordered[1]))
    return gaps


def build_confidence_gap_monitoring(
    *,
    predictions_path: Path | None,
    min_confidence_gap: float,
) -> dict[str, Any]:
    """週次 JSON 向け confidence_gap_monitoring を構築する."""
    if predictions_path is None:
        return {
            "monitoring_status": "unavailable",
            "monitoring_status_reason": "predictions_path_missing",
            "min_confidence_gap_threshold": float(min_confidence_gap),
            "n_races": 0,
            "gap_p50": 0.0,
            "gap_p90": 0.0,
            "pass_rate_at_threshold": 0.0,
        }
    gaps = compute_race_confidence_gaps_from_predictions(predictions_path=predictions_path)
    if not gaps:
        return {
            "monitoring_status": "unavailable",
            "monitoring_status_reason": "no_race_gaps",
            "predictions_path": str(predictions_path),
            "min_confidence_gap_threshold": float(min_confidence_gap),
            "n_races": 0,
            "gap_p50": 0.0,
            "gap_p90": 0.0,
            "pass_rate_at_threshold": 0.0,
        }
    ordered = sorted(gaps)
    n = len(ordered)
    passed = sum(1 for g in ordered if g >= float(min_confidence_gap))
    return {
        "monitoring_status": "ok",
        "monitoring_status_reason": "available",
        "predictions_path": str(predictions_path),
        "min_confidence_gap_threshold": float(min_confidence_gap),
        "n_races": int(n),
        "gap_p50": _percentile(ordered, 50.0),
        "gap_p90": _percentile(ordered, 90.0),
        "pass_rate_at_threshold": float(passed / n) if n else 0.0,
        "note": "レース単位の top1-top2 pred_proba 差。見送り理由の最終判定は portfolio ゲート合成結果を正本とする。",
    }
