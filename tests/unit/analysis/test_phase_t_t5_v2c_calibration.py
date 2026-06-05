"""Phase T T5 v2c calibration の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    UNDERPRICED_R_THRESHOLD,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    DETECTION_SCORE_COL,
    apply_foldwise_oof_calibration,
    evaluate_v2c_calibration,
    evaluate_v2c_verdict,
)


def _synthetic_oof(*, n_races: int = 30) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for r in range(n_races):
        race_id = f"r{r:04d}"
        for horse in range(1, 6):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2023-08-01",
                    "odds": 2.0 + horse,
                    "popularity": horse,
                    "post_final_position": horse,
                    "target_win": 1 if horse == 1 else 0,
                    "implied_prob_norm": 0.15,
                    "residual_win": 0.08 if horse == 1 else -0.02,
                    "pred_score": 0.8 if horse == 1 else 0.2,
                    "pred_proba": 0.3 if horse == 1 else 0.1,
                    "fold_id": r % 3,
                }
            )
    return attach_positive_residual_flag(pd.DataFrame(rows), threshold=UNDERPRICED_R_THRESHOLD)


def test_apply_foldwise_oof_calibration_adds_columns() -> None:
    """校正後に detection_score_raw と calibrated_score が付くこと."""
    out = apply_foldwise_oof_calibration(_synthetic_oof())
    assert DETECTION_SCORE_COL in out.columns
    assert CALIBRATED_SCORE_COL in out.columns
    assert out[DETECTION_SCORE_COL].equals(pd.to_numeric(out["pred_score"], errors="coerce").fillna(0.0))


def test_evaluate_v2c_calibration_returns_metrics() -> None:
    """校正評価ブロックが返ること."""
    cal = apply_foldwise_oof_calibration(_synthetic_oof(n_races=50))
    result = evaluate_v2c_calibration(cal)
    assert "calibrated_metrics" in result
    assert "top2_policy_raw_detection" in result


def test_evaluate_v2c_verdict_structure() -> None:
    """verdict に t_x1_re_eval が含まれること."""
    cal = apply_foldwise_oof_calibration(_synthetic_oof(n_races=50))
    evaluation = evaluate_v2c_calibration(cal)
    verdict = evaluate_v2c_verdict(evaluation)
    assert "t_x1_re_eval" in verdict
    assert "next_actions" in verdict
