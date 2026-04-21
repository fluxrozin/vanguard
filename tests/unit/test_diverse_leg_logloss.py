"""異種スタック脚別 logloss 集計の単体テスト."""

import numpy as np
import pytest
from sklearn.metrics import log_loss

from vanguard.analysis.model import (
    FoldResult,
    _diverse_leg_logloss_raw_dict,
    _diverse_stack_leg_names,
    mean_diverse_leg_logloss_over_folds,
    mean_diverse_meta_coef_by_layer,
    mean_diverse_meta_intercept,
)


def test_diverse_stack_leg_names_order() -> None:
    assert _diverse_stack_leg_names(("ridge", "extra_trees")) == ["lgbm", "ridge", "extra_trees"]


def test_diverse_leg_logloss_raw_dict_matches_sklearn() -> None:
    y = np.array([0, 1, 0, 1], dtype=np.int64)
    p = np.array(
        [
            [0.1, 0.2],
            [0.9, 0.8],
            [0.2, 0.3],
            [0.85, 0.75],
        ],
        dtype=np.float64,
    )
    names = ["lgbm", "ridge"]
    got = _diverse_leg_logloss_raw_dict(y, p, names)
    assert got["lgbm"] == pytest.approx(log_loss(y, np.clip(p[:, 0], 1e-7, 1 - 1e-7)))
    assert got["ridge"] == pytest.approx(log_loss(y, np.clip(p[:, 1], 1e-7, 1 - 1e-7)))


def test_diverse_leg_logloss_raw_dict_column_mismatch() -> None:
    with pytest.raises(ValueError, match="列数"):
        _diverse_leg_logloss_raw_dict(np.array([0, 1]), np.ones((2, 1)), ["a", "b"])


def test_mean_diverse_meta_coef_and_intercept() -> None:
    folds = [
        FoldResult(
            fold_id=0,
            train_start="a",
            train_end="b",
            test_start="c",
            test_end="d",
            n_train=1,
            n_test=2,
            logloss=0.5,
            diverse_meta_coef=[1.0, -0.5],
            diverse_meta_intercept=-0.1,
            diverse_meta_layers=("lgbm", "ridge"),
        ),
        FoldResult(
            fold_id=1,
            train_start="a",
            train_end="b",
            test_start="c",
            test_end="d",
            n_train=1,
            n_test=2,
            logloss=0.5,
            diverse_meta_coef=[3.0, 0.5],
            diverse_meta_intercept=0.1,
            diverse_meta_layers=("lgbm", "ridge"),
        ),
    ]
    assert mean_diverse_meta_intercept(folds) == pytest.approx(0.0)
    mcoef = mean_diverse_meta_coef_by_layer(folds)
    assert mcoef["lgbm"] == pytest.approx(2.0)
    assert mcoef["ridge"] == pytest.approx(0.0)


def test_mean_diverse_leg_logloss_over_folds() -> None:
    folds = [
        FoldResult(
            fold_id=0,
            train_start="a",
            train_end="b",
            test_start="c",
            test_end="d",
            n_train=1,
            n_test=2,
            logloss=0.5,
            diverse_leg_logloss_raw={"lgbm": 0.5, "ridge": 0.6},
        ),
        FoldResult(
            fold_id=1,
            train_start="a",
            train_end="b",
            test_start="c",
            test_end="d",
            n_train=1,
            n_test=2,
            logloss=0.5,
            diverse_leg_logloss_raw={"lgbm": 0.7},
        ),
    ]
    mean_map = mean_diverse_leg_logloss_over_folds(folds)
    assert mean_map["lgbm"] == pytest.approx((0.5 + 0.7) / 2)
    assert mean_map["ridge"] == pytest.approx(0.6)
