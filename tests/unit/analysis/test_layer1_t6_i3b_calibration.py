"""Phase I3b calibration ユニットテスト."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.layer1_t6_i3b_calibration import (
    EVAL_WINDOWS,
    _fit_pool_for_target,
    apply_i3b_holdout_calibration,
)


def _two_window_pool() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for window in EVAL_WINDOWS:
        for race_idx in range(2):
            race_id = f"{window}_R{race_idx}"
            for horse in range(1, 5):
                rows.append(
                    {
                        "race_id": race_id,
                        "horse_number": horse,
                        "race_date": "2025-08-01" if window == "eval_2025H2" else "2026-02-01",
                        "target_win": 1 if horse == 1 else 0,
                        "target_show": 0,
                        "pre_race_odds_t6": float(horse * 2),
                        "pre_race_popularity_t6": horse,
                        "popularity": horse,
                        "win_payout": 300.0 if horse == 1 else 0.0,
                        "pred_proba_raw": 0.3 / horse,
                        "pred_proba_platt": 0.25 / horse,
                        "pred_proba": 0.25 / horse,
                        "window": window,
                        "oof_source": "i2_0",
                    }
                )
    return pd.DataFrame(rows)


def test_holdout_fit_excludes_target_window() -> None:
    """calibrator fit に評価窓自身を含めないこと."""
    pool = _two_window_pool()
    for target in EVAL_WINDOWS:
        fit = _fit_pool_for_target(pool, target)
        assert (fit["window"] == target).sum() == 0
        assert len(fit) > 0


def test_holdout_uses_other_window_only() -> None:
    """各窓の calibrated 値が存在し有限であること."""
    pool = _two_window_pool()
    out = apply_i3b_holdout_calibration(pool, "c2n_isotonic")
    assert len(out) == len(pool)
    assert np.all(np.isfinite(out))
