"""Decision LightGBM 学習・評価."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
    decision_dataset_v0_1_column_order,
    decision_dataset_v0_2_pre_off_column_order,
    decision_dataset_v0_column_order,
)
from vanguard.analysis.decision_train import (
    FEATURE_COLUMNS,
    FEATURE_COLUMNS_V0_1,
    FEATURE_COLUMNS_V0_2_PRE_OFF,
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


def _sample_v0_1_frame(n: int, *, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = _sample_frame(n, seed=seed)
    o_pre = base["odds_pre_race"].to_numpy(dtype=np.float64)
    o_l1 = o_pre * rng.uniform(0.92, 1.12, size=n)
    z = (o_l1 > 0.0) & (o_pre > 0.0)
    log_d = np.full(n, np.nan, dtype=np.float64)
    log_d[z] = np.log(o_l1[z]) - np.log(o_pre[z])
    base["odds_layer1_backtest"] = o_l1
    base[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = log_d
    return base[decision_dataset_v0_1_column_order()]


def _sample_v0_2_pre_off_frame(n: int, *, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base = _sample_v0_1_frame(n, seed=seed)
    base["rank_ratio"] = rng.uniform(0.05, 0.95, size=n)
    base["zone_label"] = rng.choice(["A", "B", "C"], size=n)
    base["implied_prob_normalized"] = rng.uniform(0.05, 0.4, size=n)
    base["signed_kl"] = rng.uniform(-0.2, 0.2, size=n)
    base["kl_zone_multiplier"] = rng.uniform(0.8, 1.2, size=n)
    base[BODY_WEIGHT_TODAY_Z_COLUMN] = rng.uniform(-1.5, 1.5, size=n)
    base[ODDS_FLOW_SIGNED_COLUMN] = rng.uniform(-0.3, 0.3, size=n)
    return base[decision_dataset_v0_2_pre_off_column_order()]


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
    assert out.get("feature_set", "v0") == "v0"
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


def test_train_decision_lgbm_v0_1_feature_set() -> None:
    """v0.1 列付き DataFrame を feature_set=v0_1 で学習できること."""
    df = _sample_v0_1_frame(50, seed=4)
    validate_decision_frame(df, feature_set="v0_1")
    out = train_decision_lgbm(df, min_rows=8, random_state=1, split_mode="group_race_id", feature_set="v0_1")
    assert out["status"] == "ok"
    assert out["feature_set"] == "v0_1"
    assert set(out["feature_importance_gain"]) == set(FEATURE_COLUMNS_V0_1)
    assert out["n_estimators_actual"] == 200


def test_train_decision_lgbm_v0_2_pre_off_feature_set() -> None:
    """v0.2+Pre-Off 列付き DataFrame を feature_set=v0_2_pre_off で学習できること."""
    df = _sample_v0_2_pre_off_frame(50, seed=5)
    validate_decision_frame(df, feature_set="v0_2_pre_off")
    out = train_decision_lgbm(df, min_rows=8, random_state=1, split_mode="group_race_id", feature_set="v0_2_pre_off")
    assert out["status"] == "ok"
    assert out["feature_set"] == "v0_2_pre_off"
    assert set(out["feature_importance_gain"]) == set(FEATURE_COLUMNS_V0_2_PRE_OFF)
