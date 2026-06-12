"""meta_model_runner の確定オッズ proxy 行除外のユニットテスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.meta_model_runner import _exclude_confirmed_odds_leak_rows


def test_exclude_confirmed_odds_leak_rows_drops_predictions_odds() -> None:
    """odds_t30_source=predictions_odds の行が除外されること."""
    df = pd.DataFrame(
        {
            "race_id": ["r1", "r2"],
            "horse_number": [1, 2],
            "race_date": ["2024-01-01", "2024-01-02"],
            "odds_t30_source": ["snapshot", "predictions_odds"],
            "pred_proba": [0.1, 0.2],
        }
    )
    filtered, n_excluded = _exclude_confirmed_odds_leak_rows(df)
    assert n_excluded == 1
    assert len(filtered) == 1
    assert filtered.iloc[0]["odds_t30_source"] == "snapshot"


def test_exclude_confirmed_odds_leak_rows_noop_without_column() -> None:
    """strict=false のとき odds_t30_source 列が無くても通過すること."""
    df = pd.DataFrame({"race_id": ["r1"], "pred_proba": [0.1]})
    filtered, n_excluded = _exclude_confirmed_odds_leak_rows(df, strict_odds_t30_source=False)
    assert n_excluded == 0
    assert len(filtered) == 1
