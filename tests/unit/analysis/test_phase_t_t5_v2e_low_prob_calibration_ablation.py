"""Phase T T5 v2e 低確率帯局所校正 ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import numpy as np
import pandas as pd
from tests.unit.analysis.phase_t_artifact_support import skip_unless_preflight_ok

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2c_calibration import CALIBRATED_SCORE_COL, DETECTION_SCORE_COL
from vanguard.analysis.phase_t_t5_v2e_low_prob_calibration_ablation import (
    CALIBRATION_METHODS,
    _low_bin_mean_gap_pt,
    _quantile_bin_table,
    apply_low_prob_local_correction,
    evaluate_low_prob_method,
    run_v2e_preflight,
)


def _synthetic_raw_oof(*, n_races: int = 80) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        month = "2023-08" if r < n_races // 2 else "2024-04"
        for horse in range(1, 8):
            pop = horse
            odds = 2.0 + horse * 3.0
            prob = 0.35 if horse == 1 else 0.02 + horse * 0.005
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": f"{month}-15",
                    "odds": odds,
                    "popularity": pop,
                    "post_final_position": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "implied_prob_norm": 0.12 + horse * 0.02,
                    "pred_score": 0.9 if horse == 1 else 0.05 + horse * 0.01,
                    "pred_proba": prob,
                    "fold_id": r % 5,
                }
            )
    return pd.DataFrame(rows)


def test_preflight_ok_when_raw_oof_exists() -> None:
    """show/top3 raw OOF があれば preflight が通ること."""
    result = run_v2e_preflight()
    skip_unless_preflight_ok(result)
    assert result["ok"] is True


def test_apply_low_prob_methods_preserve_detection_score() -> None:
    """各方式で detection_score_raw が pred_score と一致すること."""
    raw = _synthetic_raw_oof(n_races=100)
    for method in CALIBRATION_METHODS:
        out = apply_low_prob_local_correction(raw, method)
        assert DETECTION_SCORE_COL in out.columns
        assert CALIBRATED_SCORE_COL in out.columns
        det = pd.to_numeric(out[DETECTION_SCORE_COL], errors="coerce").fillna(0.0)
        score = pd.to_numeric(out["pred_score"], errors="coerce").fillna(0.0)
        assert np.allclose(det.to_numpy(), score.to_numpy(), rtol=0, atol=1e-9)


def test_quantile_bin_table_returns_bins() -> None:
    """quantile bin 表が返ること."""
    frame = _synthetic_raw_oof(n_races=60)
    rows = _quantile_bin_table(frame, score_col="pred_proba")
    assert len(rows) == 5
    gap = _low_bin_mean_gap_pt(rows)
    assert gap is not None


def test_evaluate_low_prob_method_baseline_passes() -> None:
    """baseline 方式は method_pass になること."""
    raw = _synthetic_raw_oof(n_races=120)
    cal = apply_low_prob_local_correction(raw, "v2c_foldwise_platt")
    result = evaluate_low_prob_method(cal, method="v2c_foldwise_platt")
    assert bool(as_dict(result.get("gates")).get("method_pass"))


def test_pick_best_prefers_low_bin_improvement() -> None:
    """low_bin 改善が gates に含まれること."""
    raw = _synthetic_raw_oof(n_races=120)
    baseline = apply_low_prob_local_correction(raw, "v2c_foldwise_platt")
    base_eval = evaluate_low_prob_method(baseline, method="v2c_foldwise_platt")
    base_metrics = cast(dict[str, object], base_eval.get("calibrated_metrics_eval"))
    alt = apply_low_prob_local_correction(raw, "low_prob_global_scale")
    alt_eval = evaluate_low_prob_method(
        alt,
        method="low_prob_global_scale",
        baseline_metrics=base_metrics,
        baseline_top2=cast(dict[str, object], base_eval.get("top2_policy_eval")),
    )
    assert "low_bin_gap_improved" in as_dict(alt_eval.get("gates"))
