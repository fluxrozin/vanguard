"""Phase I Layer1 t6 モジュールのユニットテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.layer1_t6_market_features import (
    I2_RACE_RELATIVE_COLUMNS,
    append_layer1_t6_market_features_by_stage,
    build_t6_market_features,
    summarize_t6_odds_scale,
)
from vanguard.analysis.layer1_t6_odds_drift import analyze_odds_drift, estimate_expected_settlement_odds


def test_append_layer1_t6_market_features_i2_1() -> None:
    """I2-1 race-relative 4 列が implied_prob から生成されること."""
    df = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "implied_prob": [0.5, 0.2, 0.4, 0.1],
            "odds": [2.0, 5.0, 2.5, 10.0],
        }
    )
    out = append_layer1_t6_market_features_by_stage(df, stage="i2_1")
    for col in I2_RACE_RELATIVE_COLUMNS:
        assert col in out.columns
    assert out["field_relative_implied_prob_t6"].iloc[0] == pytest.approx(0.5 / 0.7)
    assert out["t6_favorite_gap"].iloc[0] == pytest.approx(0.4)


def test_build_t6_market_features_smoke() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["R1", "R1", "R2", "R2"],
            "pre_race_odds_t6": [2.0, 5.0, 3.0, 8.0],
            "pre_race_popularity_t6": [1, 2, 1, 3],
            "horse_show_rate": [0.2, 0.15, 0.1, 0.05],
        }
    )
    out = build_t6_market_features(df)
    assert "log_odds_t6" in out.columns
    assert "implied_prob_t6" in out.columns
    assert "t6_market_entropy" in out.columns
    assert out["implied_prob_t6"].iloc[0] == pytest.approx(0.5)


def test_analyze_odds_drift_smoke() -> None:
    df = pd.DataFrame(
        {
            "pre_race_odds_t6": [2.0, 5.0, 10.0, 3.0],
            "settlement_odds": [2.2, 4.8, 12.0, 3.5],
            "pre_race_popularity_t6": [1, 2, 5, 1],
        }
    )
    result = analyze_odds_drift(df)
    assert result["available"] is True
    reg = result["global_regression"]
    assert isinstance(reg, dict)
    assert reg.get("slope") is not None
    expected = estimate_expected_settlement_odds(df, global_fit=reg)  # type: ignore[arg-type]
    assert len(expected) == len(df)


def test_summarize_t6_odds_scale() -> None:
    df = pd.DataFrame(
        {
            "pre_race_odds_t6": [2.0, 8.0, 15.0],
            "settlement_odds": [2.5, 7.0, 20.0],
        }
    )
    summary = summarize_t6_odds_scale(df)
    assert summary["available"] is True
    assert summary["n_rows"] == 3
