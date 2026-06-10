"""Phase T U4 v2c OOF 延伸ユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.phase_t_t5_v2c_calibration import CALIBRATED_SCORE_COL, DETECTION_SCORE_COL
from vanguard.analysis.phase_t_u4_v2c_oof_extension import (
    calibrate_new_folds_only,
    merge_raw_oof_extension,
)


def test_merge_raw_oof_extension_prefers_extension_rows() -> None:
    existing = pd.DataFrame(
        {
            "race_id": ["r1", "r2"],
            "horse_number": [1, 2],
            "pred_proba": [0.2, 0.3],
            "fold_id": [0, 1],
        }
    )
    extension = pd.DataFrame(
        {
            "race_id": ["r2", "r3"],
            "horse_number": [2, 3],
            "pred_proba": [0.9, 0.4],
            "fold_id": [5, 5],
        }
    )
    merged = merge_raw_oof_extension(existing, extension)
    assert len(merged) == 3
    r2 = merged.loc[merged["race_id"] == "r2", "pred_proba"].iloc[0]
    assert float(r2) == 0.9


def test_calibrate_new_folds_only_preserves_prior_rows() -> None:
    existing_cal = pd.DataFrame(
        {
            "race_id": ["r1", "r2"],
            "horse_number": [1, 2],
            CALIBRATED_SCORE_COL: [0.11, 0.22],
        }
    )
    merged_raw = pd.DataFrame(
        {
            "race_id": ["r1", "r2", "r3"],
            "horse_number": [1, 2, 3],
            "pred_score": [0.1, 0.2, 0.5],
            "pred_proba": [0.15, 0.25, 0.55],
            "target_win": [0, 1, 0],
            "fold_id": [0, 1, 5],
        }
    )
    out = calibrate_new_folds_only(merged_raw, existing_cal, new_fold_ids={5})
    r1 = float(out.loc[out["race_id"] == "r1", CALIBRATED_SCORE_COL].iloc[0])
    r2 = float(out.loc[out["race_id"] == "r2", CALIBRATED_SCORE_COL].iloc[0])
    r3 = float(out.loc[out["race_id"] == "r3", CALIBRATED_SCORE_COL].iloc[0])
    assert r1 == 0.11
    assert r2 == 0.22
    assert pd.notna(r3)
    assert DETECTION_SCORE_COL in out.columns
    assert float(out.loc[out["race_id"] == "r3", "pred_score"].iloc[0]) == 0.5
