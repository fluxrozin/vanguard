"""Decision LightGBM 学習・評価."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.decision_contract import decision_dataset_v0_column_order
from vanguard.analysis.decision_train import (
    FEATURE_COLUMNS,
    train_decision_lgbm,
    validate_decision_frame,
)


def _sample_frame(n: int, *, seed: int = 0) -> pd.DataFrame:
    """テスト用の Decision CSV 相当の DataFrame を生成する."""
    rng = np.random.default_rng(seed)
    race_ids = [f"R{i // 3}" for i in range(n)]
    hn = list(range(1, n + 1))
    p = rng.uniform(0.05, 0.95, size=n)
    odds = rng.uniform(1.5, 40.0, size=n)
    mins = rng.choice([np.nan, 25.0, 30.0], size=n)
    implied = 1.0 / odds
    confidence_gap = p - implied
    ev = p * odds - 1.0
    race_series = pd.Series(race_ids)
    n_runners = race_series.groupby(race_series).transform("count").to_numpy(dtype=int)
    win = rng.integers(0, 2, size=n)
    payout = np.where(win, odds * 100.0 - 10.0, -100.0)
    return pd.DataFrame(
        {
            "race_id": race_ids,
            "horse_number": hn,
            "layer1_p_win": p,
            "odds_pre_race": odds,
            "odds_snapshot_id": ["snap"] * n,
            "minutes_before_snapshot": mins,
            "implied_prob_pre_race": implied,
            "confidence_gap": confidence_gap,
            "expected_value": ev,
            "n_runners": n_runners,
            "realized_profit_units": payout,
            "realized_roi": payout / 100.0,
        }
    )


def test_validate_decision_frame_ok() -> None:
    """必須列がすべて揃う場合にエラーが出ないこと."""
    df = _sample_frame(12)
    validate_decision_frame(df)


def test_validate_decision_frame_missing() -> None:
    """必須列が欠けた場合に ValueError を送出すること."""
    df = _sample_frame(10).drop(columns=["realized_roi"])
    with pytest.raises(ValueError, match="必須列"):
        validate_decision_frame(df)


def test_train_decision_lgbm_ok_group_race() -> None:
    """race_id 単位の分割で学習・評価が正常に完了すること."""
    df = _sample_frame(60, seed=1)
    out = train_decision_lgbm(df, min_rows=8, random_state=1, split_mode="group_race_id")
    assert out["status"] == "ok"
    assert out["model"] == "lightgbm"
    assert out["split_mode"] == "group_race_id"
    assert out["n_test"] >= 1
    assert out["n_races_train"] + out["n_races_test"] == out["n_races_total"]
    assert "accuracy" in out
    assert "log_loss" in out
    assert "roc_auc" in out
    assert set(out["feature_importance_gain"]) == set(FEATURE_COLUMNS)


def test_train_decision_lgbm_stratified_row() -> None:
    """行単位の層化分割で正常に動作すること."""
    df = _sample_frame(40, seed=2)
    out = train_decision_lgbm(df, min_rows=8, random_state=2, split_mode="stratified_row")
    assert out["status"] == "ok"
    assert out["split_mode"] == "stratified_row"
    assert "n_races_total" not in out


def test_train_decision_lgbm_single_class() -> None:
    """単一クラスの場合に single_class ステータスを返すこと."""
    df = _sample_frame(20, seed=2)
    df["realized_profit_units"] = -100.0
    out = train_decision_lgbm(df)
    assert out["status"] == "single_class"
    assert out["positive_rate"] == 0.0


def test_train_decision_lgbm_too_few_rows() -> None:
    """行数が少なすぎる場合に ValueError を送出すること."""
    df = _sample_frame(4)
    with pytest.raises(ValueError, match="行数が少なすぎる"):
        train_decision_lgbm(df, min_rows=8)


def test_train_decision_lgbm_matches_contract_columns() -> None:
    """生成した DataFrame の列が contract と一致すること."""
    df = _sample_frame(30)
    assert list(df.columns) == decision_dataset_v0_column_order()


def test_train_decision_lgbm_custom_params() -> None:
    """カスタム LightGBM パラメータを渡せること."""
    df = _sample_frame(60, seed=3)
    out = train_decision_lgbm(
        df,
        min_rows=8,
        lgb_params={"num_leaves": 8, "max_depth": 3, "n_estimators": 50},
    )
    assert out["status"] == "ok"
    assert out["n_estimators_actual"] == 50
