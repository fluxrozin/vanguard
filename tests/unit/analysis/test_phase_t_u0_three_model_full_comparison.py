"""Phase T U0 三モデル比較の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_t5_v2c_calibration import CALIBRATED_SCORE_COL
from vanguard.analysis.phase_t_u0_three_model_full_comparison import (
    EVAL_SET_FULL,
    EVAL_SET_OVERLAP,
    align_oof_to_race_ids,
    evaluate_decision,
    intersect_population,
    prepare_pro_quint_oof,
)


def _synthetic_oof(race_dates: list[str], race_ids: list[str]) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for rd, rid in zip(race_dates, race_ids, strict=True):
        for horse in (1, 2, 3):
            rows.append(
                {
                    "race_id": rid,
                    "race_date": rd,
                    "horse_number": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "target_show": 1 if horse <= 2 else 0,
                    "odds": 5.0 + horse,
                    "popularity": horse,
                    "implied_prob_norm": 0.1,
                    "win_payout": 500 if horse == 1 else 0,
                    "place_payout": 150,
                    "post_final_position": horse,
                    CALIBRATED_SCORE_COL: 0.2 + horse * 0.05,
                    "pred_score": 0.3 + horse * 0.1,
                }
            )
    return pd.DataFrame(rows)


def test_intersect_population_full_window() -> None:
    oof_a = _synthetic_oof(
        ["2025-01-05", "2025-02-01", "2026-01-01"],
        ["r1", "r2", "r3"],
    )
    oof_b = _synthetic_oof(
        ["2025-01-05", "2025-02-01", "2026-06-01"],
        ["r1", "r2", "r4"],
    )
    aligned, summary = intersect_population({"a": oof_a, "b": oof_b}, EVAL_SET_FULL)
    assert summary["race_count"] == 2
    assert len(aligned["a"]) == 6
    assert set(aligned["a"]["race_id"].astype(str)) == {"r1", "r2"}


def test_overlap_legacy_subset_of_full() -> None:
    oof = _synthetic_oof(["2025-01-05", "2025-03-01"], ["r1", "r2"])
    aligned_full, full_summary = intersect_population({"m": oof}, EVAL_SET_FULL)
    aligned_overlap, overlap_summary = intersect_population({"m": oof}, EVAL_SET_OVERLAP)
    assert overlap_summary["race_count"] <= full_summary["race_count"]
    assert len(aligned_overlap["m"]) <= len(aligned_full["m"])


def test_prepare_pro_quint_oof_sets_window() -> None:
    frame = _synthetic_oof(["2025-01-05"], ["r1"])
    out = prepare_pro_quint_oof(frame, window_key="full_202501_202602")
    assert out["window"].iloc[0] == "full_202501_202602"
    assert "pred_proba" in out.columns


def test_evaluate_decision_maintain_v2c() -> None:
    metrics: dict[str, object] = {
        "v2c_baseline": {"ece": 0.014},
        "v2e_baseline": {"ece": 0.016},
        "L1-1": {"ece": 0.015},
    }
    preset_roi: dict[str, object] = {
        "v2c_baseline": {"standard": 1.15, "conservative": 1.02},
        "v2e_baseline": {"standard": 1.10, "conservative": 0.95},
        "L1-1": {"standard": 1.05, "conservative": 0.98},
    }
    decision = evaluate_decision(
        full_metrics=metrics,
        full_preset_roi=preset_roi,
        full_conservative={},
    )
    assert decision["recommendation"] == "maintain_v2c_primary"
    assert decision["maintain_v2c_primary"] is True


def test_align_oof_to_race_ids() -> None:
    frame = _synthetic_oof(["2025-01-05", "2025-02-01"], ["r1", "r2"])
    out = align_oof_to_race_ids(frame, {"r1"})
    assert out["race_id"].nunique() == 1
