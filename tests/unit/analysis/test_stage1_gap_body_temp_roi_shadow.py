"""stage1_gap_body_temp_roi_shadow のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.stage1_gap_body_temp_roi_shadow import apply_temperature_to_predictions


def test_apply_temperature_increases_within_race_gap() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r1"],
            "horse_number": [1, 2, 3],
            "pred_proba": [0.40, 0.35, 0.25],
        }
    )
    out = apply_temperature_to_predictions(df, temperature=0.8)
    base_gap = 0.40 - 0.35
    sharp = out.set_index("horse_number")["pred_proba"]
    sharp_gap = float(sharp.loc[1] - sharp.loc[2])
    assert sharp_gap > base_gap
    assert abs(float(out["pred_proba"].sum()) - 1.0) < 1e-6
