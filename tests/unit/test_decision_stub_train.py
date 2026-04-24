"""Decision 学習スタブ."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.decision_contract import decision_dataset_v0_column_order
from vanguard.analysis.decision_stub_train import (
    FEATURE_COLUMNS,
    train_decision_logistic_stub,
    validate_decision_v0_frame,
)


def _sample_frame(n: int, *, seed: int = 0) -> pd.DataFrame:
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


def test_validate_decision_v0_frame_ok() -> None:
    df = _sample_frame(12)
    validate_decision_v0_frame(df)


def test_validate_decision_v0_frame_missing_column() -> None:
    df = _sample_frame(10).drop(columns=["realized_roi"])
    with pytest.raises(ValueError, match="必須列"):
        validate_decision_v0_frame(df)


def test_train_decision_logistic_stub_ok_group_race() -> None:
    df = _sample_frame(60, seed=1)
    out = train_decision_logistic_stub(df, min_rows=8, random_state=1, split_mode="group_race_id")
    assert out["status"] == "ok"
    assert out["split_mode"] == "group_race_id"
    assert out["n_test"] >= 1
    assert out["n_races_train"] + out["n_races_test"] == out["n_races_total"]
    assert "accuracy" in out
    assert "coef" in out
    assert set(out["coef"]) == set(FEATURE_COLUMNS)


def test_train_decision_logistic_stub_stratified_row() -> None:
    df = _sample_frame(40, seed=2)
    out = train_decision_logistic_stub(df, min_rows=8, random_state=2, split_mode="stratified_row")
    assert out["status"] == "ok"
    assert out["split_mode"] == "stratified_row"
    assert "n_races_total" not in out


def test_train_decision_logistic_stub_single_class() -> None:
    df = _sample_frame(20, seed=2)
    df["realized_profit_units"] = -100.0
    out = train_decision_logistic_stub(df)
    assert out["status"] == "single_class"
    assert out["positive_rate"] == 0.0


def test_train_decision_logistic_stub_too_few_rows() -> None:
    df = _sample_frame(4)
    with pytest.raises(ValueError, match="行数が少なすぎる"):
        train_decision_logistic_stub(df, min_rows=8)


def test_group_race_id_requires_distinct_races() -> None:
    df = _sample_frame(12, seed=0)
    df["race_id"] = "only_one"
    with pytest.raises(ValueError, match="2種類以上"):
        train_decision_logistic_stub(df, split_mode="group_race_id")


def test_train_decision_logistic_stub_matches_contract_columns() -> None:
    df = _sample_frame(30)
    assert list(df.columns) == decision_dataset_v0_column_order()
