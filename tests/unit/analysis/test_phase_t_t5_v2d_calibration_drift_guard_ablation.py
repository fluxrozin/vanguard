"""Phase T T5 v2d calibration drift guard ablation の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
from tests.unit.analysis.phase_t_artifact_support import skip_unless_preflight_ok

from vanguard.analysis.phase_t_t5_v2c_calibration import apply_foldwise_oof_calibration
from vanguard.analysis.phase_t_t5_v2d_calibration_drift_guard_ablation import (
    CALIBRATION_METHODS,
    _eval_mask,
    _monthly_ece_rows,
    _pick_best_method,
    apply_eval_lomo_platt,
    evaluate_drift_guard_verdict,
    run_drift_guard_preflight,
)


def _synthetic_raw_oof(*, n_races: int = 40) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        month = "2023-08" if r < n_races // 2 else "2024-04"
        for horse in range(1, 6):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": f"{month}-15",
                    "odds": 2.0 + horse * 2,
                    "popularity": horse,
                    "post_final_position": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "implied_prob_norm": 0.12 + horse * 0.02,
                    "pred_score": 0.8 if horse == 1 else 0.1,
                    "pred_proba": 0.5 if horse == 1 else 0.1,
                    "fold_id": r % 4,
                }
            )
    return pd.DataFrame(rows)


def test_preflight_ok_when_show_top3_artifacts_exist() -> None:
    """show/top3 promoted 後なら preflight が通ること."""
    result = run_drift_guard_preflight()
    skip_unless_preflight_ok(result)
    assert result["ok"] is True


def test_eval_lomo_platt_produces_calibrated_column() -> None:
    """eval LOMO Platt が calibrated_score を付与すること."""
    raw = _synthetic_raw_oof(n_races=60)
    out = apply_eval_lomo_platt(raw)
    assert "calibrated_score" in out.columns
    assert out["calibrated_score"].notna().all()


def test_monthly_ece_rows_returns_months() -> None:
    """月次 ECE 行が返ること."""
    frame = _synthetic_raw_oof(n_races=20)
    cal = apply_foldwise_oof_calibration(frame)
    rows = _monthly_ece_rows(cal, score_col="calibrated_score")
    assert len(rows) >= 1


def test_pick_best_method_prefers_lower_ece() -> None:
    """ECE が低い方式が選ばれること."""
    results = [
        {
            "method": "foldwise_platt",
            "gates": {"method_pass": True, "ece_improved_vs_baseline": False},
            "calibrated_metrics_eval": {"ece": 0.02},
        },
        {
            "method": "eval_lomo_platt",
            "gates": {"method_pass": True, "ece_improved_vs_baseline": True},
            "calibrated_metrics_eval": {"ece": 0.01},
        },
    ]
    best = _pick_best_method(cast(list[dict[str, object]], results))
    assert best["method"] == "eval_lomo_platt"


def test_drift_guard_verdict_promotes_on_improvement() -> None:
    """ECE 改善かつ baseline 超えなら drift_guard promoted になること."""
    results = [
        {"method": "foldwise_platt", "gates": {"method_pass": True, "ece_improved_vs_baseline": False}},
        {"method": "eval_lomo_platt", "gates": {"method_pass": True, "ece_improved_vs_baseline": True}},
    ]
    verdict = evaluate_drift_guard_verdict(
        results=cast(list[dict[str, object]], results),
        best=cast(dict[str, object], results[1]),
    )
    assert verdict["verdict"] == "drift_guard_promoted"
    assert verdict["promoted_calibration_method"] == "eval_lomo_platt"


def test_calibration_methods_cover_three_variants() -> None:
    """3 方式が定義されていること."""
    assert len(CALIBRATION_METHODS) == 3
    assert _eval_mask(_synthetic_raw_oof()).any()
