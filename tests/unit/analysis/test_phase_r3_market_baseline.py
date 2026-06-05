"""Phase R3 市場 baseline の単体テスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.phase_r3_market_baseline import (
    compute_market_baselines,
    evaluate_g_r3,
    load_oof,
)


def _sample_oof() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "race_id": ["r1", "r1", "r2", "r2"],
            "horse_number": [1, 2, 1, 2],
            "odds": [2.0, 5.0, 3.0, 4.0],
            "popularity": [1, 2, 1, 2],
            "target_win": [1, 0, 0, 1],
            "win_payout": [200.0, 0.0, 0.0, 400.0],
        }
    )


def test_compute_market_baselines_returns_three_strategies() -> None:
    baselines = compute_market_baselines(_sample_oof())
    assert set(baselines.keys()) == {"fav1_win", "implied_top1_win", "implied_top3_win"}
    assert baselines["fav1_win"]["n_races"] == 2


def test_fav1_win_roi_on_sample() -> None:
    baselines = compute_market_baselines(_sample_oof())
    fav1 = baselines["fav1_win"]
    assert fav1["n_bets"] == 2
    assert fav1["roi"] == 1.0


def test_g_r3_pass_with_complete_tables() -> None:
    comparison: list[dict[str, object]] = [
        {"role": "eval", "baseline_key": "fav1_win", "baseline_roi_pct": 80.0, "model_roi_pct": 90.0},
        {"role": "eval", "baseline_key": "implied_top1_win", "baseline_roi_pct": 85.0, "model_roi_pct": 90.0},
        {"role": "diagnostic_only", "baseline_key": "fav1_win", "baseline_roi_pct": 75.0, "model_roi_pct": 68.0},
    ]
    bands: list[dict[str, object]] = [
        {"popularity_band": "1", "market_win_roi_pct": 70.0},
        {"popularity_band": "2-3", "market_win_roi_pct": 80.0},
        {"popularity_band": "4-6", "market_win_roi_pct": 90.0},
    ]
    result = evaluate_g_r3(comparison_rows=comparison, band_rows=bands)
    assert result["verdict"] == "PASS"


def test_load_oof_requires_columns(tmp_path) -> None:
    path = tmp_path / "oof.csv"
    pd.DataFrame({"race_id": ["r1"], "horse_number": [1]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="odds"):
        load_oof(path)
