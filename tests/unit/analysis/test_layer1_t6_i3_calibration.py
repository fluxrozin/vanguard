"""Phase I3 calibration ユニットテスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.layer1_t6_i3_calibration import (
    I3_CALIBRATION_METHODS,
    apply_i3_calibration,
    compute_ev_band_diagnostics,
)


def _sample_pool() -> pd.DataFrame:
    rows = []
    for race_idx in range(3):
        race_id = f"R{race_idx}"
        for horse in range(1, 5):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2025-08-01",
                    "target_win": 1 if horse == 1 else 0,
                    "target_show": 0,
                    "pre_race_odds_t6": float(horse * 2),
                    "pre_race_popularity_t6": horse,
                    "popularity": horse,
                    "win_payout": 300.0 if horse == 1 else 0.0,
                    "pred_proba_raw": 0.4 / horse,
                    "pred_proba_platt": 0.35 / horse,
                    "pred_proba": 0.35 / horse,
                    "window": "eval_2025H2",
                    "oof_source": "i2_0",
                }
            )
    return pd.DataFrame(rows)


def test_apply_i3_all_methods() -> None:
    """全 calibration method が有限確率を返すこと."""
    pool = _sample_pool()
    for method_id in I3_CALIBRATION_METHODS:
        out = apply_i3_calibration(pool, method_id)
        assert len(out) == len(pool)
        assert np.all(np.isfinite(out))
        assert np.all(out >= 0.0)
        assert np.all(out <= 1.0)


def test_race_wise_normalization_sums_to_one() -> None:
    """race-wise normalization でレース内合計が 1 になること."""
    pool = _sample_pool()
    out = apply_i3_calibration(pool, "c4_race_wise")
    frame = pool.copy()
    frame["p"] = out
    for _, grp in frame.groupby("race_id"):
        assert abs(float(grp["p"].sum()) - 1.0) < 1e-5


def test_ev_band_diagnostics_available() -> None:
    """EV 帯診断が生成できること."""
    pool = _sample_pool()
    proba = apply_i3_calibration(pool, "c0_raw")
    diag = compute_ev_band_diagnostics(pool, proba)
    assert diag.get("available") is True
    assert isinstance(diag.get("by_ev_band"), list)
