"""tactic_preset_v3_o2_drift_analysis のユニットテスト."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import cast

from vanguard.analysis.performance_dashboard_preset_backtest import PresetMetrics
from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import (
    classify_drift,
    compare_cross_preset_drift,
    evaluate_gamble_rerun_reproducibility,
)


def _artifact(*presets: tuple[str, int, float, float]) -> dict[str, object]:
    return {
        "presets": [
            {
                "key": key,
                "n_bets": n_bets,
                "n_races": n_bets,
                "hit_rate": hit,
                "roi": roi,
            }
            for key, n_bets, hit, roi in presets
        ]
    }


def test_compare_cross_preset_drift_maps_aggressive_to_gamble() -> None:
    v2 = _artifact(
        ("standard", 1000, 0.03, 0.80),
        ("conservative", 800, 0.10, 0.70),
        ("diversified", 1200, 0.09, 0.75),
        ("aggressive", 900, 0.06, 0.79),
    )
    v3 = _artifact(
        ("standard", 500, 0.04, 0.82),
        ("conservative", 700, 0.12, 0.83),
        ("diversified", 900, 0.11, 0.76),
        ("aggressive", 950, 0.17, 0.81),
        ("gamble", 850, 0.10, 0.92),
    )
    rows = compare_cross_preset_drift(v2_raw=v2, v3_raw=v3)  # type: ignore[arg-type]
    h2_row = next(row for row in rows if row["v2_key"] == "aggressive")
    assert h2_row["v3_key"] == "gamble"
    assert h2_row["v3_n_bets"] == 850
    assert h2_row["n_bets_rel_delta_pct"] == -50 / 9


def test_classify_drift_pipeline_wide_when_conservative_shifts() -> None:
    cross = compare_cross_preset_drift(
        v2_raw=_artifact(("standard", 5393, 0.03, 0.82), ("conservative", 3580, 0.11, 0.69)),  # type: ignore[arg-type]
        v3_raw=_artifact(("standard", 1778, 0.05, 0.84), ("conservative", 2938, 0.16, 0.84)),  # type: ignore[arg-type]
    )
    result = classify_drift(cross_preset_drift=cross, v2_meta=None, v3_meta=None)
    assert result["primary_cause"] in {"pipeline_wide", "mixed"}
    assert any("conservative" in item for item in result["pipeline_wide_evidence"])


def test_evaluate_gamble_rerun_reproducibility_exact_match() -> None:
    rerun = {
        "key": "gamble",
        "label": "勝負",
        "n_bets": 100,
        "n_races": 90,
        "hit_rate": 0.104,
        "roi": 0.92,
    }
    v3_raw = _artifact(("gamble", 100, 0.104, 0.92))

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "v3.json"
        path.write_text(json.dumps(v3_raw), encoding="utf-8")
        checks = evaluate_gamble_rerun_reproducibility(
            v3_artifact_path=path,
            rerun_metrics=cast(PresetMetrics, rerun),
        )
    assert all(check["matches"] for check in checks)
