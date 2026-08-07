"""confidence_gap_monitoring の単体テスト."""

from __future__ import annotations

import csv
from pathlib import Path

from vanguard.analysis.confidence_gap_monitoring import (
    build_confidence_gap_monitoring,
    compute_race_confidence_gaps_from_predictions,
)


def test_compute_race_confidence_gaps(tmp_path: Path) -> None:
    """レースごとの top1-top2 差を計算すること."""
    path = tmp_path / "pred.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["race_id", "pred_proba"])
        writer.writeheader()
        writer.writerow({"race_id": "r1", "pred_proba": "0.40"})
        writer.writerow({"race_id": "r1", "pred_proba": "0.30"})
        writer.writerow({"race_id": "r1", "pred_proba": "0.20"})
        writer.writerow({"race_id": "r2", "pred_proba": "0.55"})
        writer.writerow({"race_id": "r2", "pred_proba": "0.45"})
    gaps = compute_race_confidence_gaps_from_predictions(predictions_path=path)
    assert len(gaps) == 2
    assert all(abs(g - 0.10) < 1e-9 for g in gaps)


def test_build_confidence_gap_monitoring_pass_rate(tmp_path: Path) -> None:
    """閾値通過率を返すこと."""
    path = tmp_path / "pred.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["race_id", "pred_proba"])
        writer.writeheader()
        writer.writerow({"race_id": "r1", "pred_proba": "0.40"})
        writer.writerow({"race_id": "r1", "pred_proba": "0.25"})  # gap 0.15
        writer.writerow({"race_id": "r2", "pred_proba": "0.40"})
        writer.writerow({"race_id": "r2", "pred_proba": "0.35"})  # gap 0.05
    monitoring = build_confidence_gap_monitoring(predictions_path=path, min_confidence_gap=0.10)
    assert monitoring["monitoring_status"] == "ok"
    assert int(monitoring["n_races"]) == 2
    assert float(monitoring["pass_rate_at_threshold"]) == 0.5
    assert abs(float(monitoring["gap_p50"]) - 0.10) < 1e-9
