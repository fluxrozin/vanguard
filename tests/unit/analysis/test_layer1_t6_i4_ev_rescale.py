"""Phase I4 odds drift / EV 再スケール ユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.layer1_t6_i3b_calibration import EVAL_WINDOWS, _fit_pool_for_target
from vanguard.analysis.layer1_t6_odds_drift import (
    apply_loo_expected_settlement_odds,
    assess_drift_leak_risk,
    fit_drift_model_bundle,
    predict_expected_settlement_odds,
)


def _two_window_odds_pool() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for window in EVAL_WINDOWS:
        for race_idx in range(3):
            race_id = f"{window}_R{race_idx}"
            for horse in range(1, 6):
                t6 = float(horse * 3)
                settle = t6 * (1.1 if horse <= 2 else 0.9)
                rows.append(
                    {
                        "race_id": race_id,
                        "horse_number": horse,
                        "race_date": "2025-08-01" if window == "eval_2025H2" else "2026-02-01",
                        "target_win": 1 if horse == 1 else 0,
                        "pre_race_odds_t6": t6,
                        "pre_race_popularity_t6": horse,
                        "popularity": horse,
                        "settlement_odds": settle,
                        "win_payout": 300.0 if horse == 1 else 0.0,
                        "window": window,
                    }
                )
    return pd.DataFrame(rows)


def test_loo_drift_fit_excludes_target_window() -> None:
    pool = _two_window_odds_pool()
    predicted, meta = apply_loo_expected_settlement_odds(
        pool,
        version="v1",
        eval_windows=EVAL_WINDOWS,
        fit_pool_for_target=_fit_pool_for_target,
    )
    assert predicted.notna().all()
    holdout = meta["holdout_by_window"]
    assert isinstance(holdout, dict)
    for window in EVAL_WINDOWS:
        fit = _fit_pool_for_target(pool, window)
        assert (fit["window"] == window).sum() == 0


def test_drift_v2_uses_band_models_when_available() -> None:
    pool = _two_window_odds_pool()
    fit_pool = pool[pool["window"] == "eval_2025H2"]
    bundle = fit_drift_model_bundle(fit_pool, version="v2")
    predicted = predict_expected_settlement_odds(fit_pool, bundle)
    assert predicted.notna().all()
    assert predicted.min() > 0


def test_leak_risk_assessment_runs() -> None:
    pool = _two_window_odds_pool()
    bundle = fit_drift_model_bundle(pool, version="v1")
    predicted = predict_expected_settlement_odds(pool, bundle)
    risk = assess_drift_leak_risk(pool, predicted)
    assert risk.get("available") is True
    assert "leak_risk_level" in risk
