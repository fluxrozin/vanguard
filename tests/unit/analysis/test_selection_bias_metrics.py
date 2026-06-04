"""選択バイアス指標の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.selection_bias_metrics import (
    compute_cscv_pbo,
    compute_deflated_sharpe_ratio,
    compute_selection_bias_metrics,
)


def test_deflated_sharpe_ratio_high_when_sr_strong() -> None:
    dsr = compute_deflated_sharpe_ratio(2.0, n_observations=200, n_trials=5)
    assert dsr > 0.9


def test_deflated_sharpe_ratio_low_when_many_trials() -> None:
    weak = compute_deflated_sharpe_ratio(0.1, n_observations=50, n_trials=100)
    strong = compute_deflated_sharpe_ratio(0.1, n_observations=50, n_trials=2)
    assert weak < strong


def test_cscv_pbo_range() -> None:
    profits = {
        "a": pd.Series([100, -50, 80, -20, 60, -10, 40, 5, 30, 10, 20, 15]),
        "b": pd.Series([-10, 5, -8, 3, -6, 2, -4, 1, -2, 0, -1, 0]),
    }
    pbo = compute_cscv_pbo(profits, n_blocks=6)
    assert 0.0 <= pbo <= 1.0


def test_selection_bias_metrics_available() -> None:
    idx = pd.date_range("2024-01-01", periods=30, freq="D")
    result = compute_selection_bias_metrics(
        {
            "standard": pd.Series(range(30), index=idx, dtype=float),
            "conservative": pd.Series(range(30, 0, -1), index=idx, dtype=float),
        },
        n_trials=2,
    )
    assert result["available"] is True
    assert result["best_preset_key"] in {"standard", "conservative"}
