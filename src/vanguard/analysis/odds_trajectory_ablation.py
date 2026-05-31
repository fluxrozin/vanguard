"""OTP-E Sprint 3: 凍結 predictions に対する軌道特徴のプロキシ ablation."""

from __future__ import annotations

import math
from typing import Any, TypedDict

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from vanguard.analysis.odds_trajectory_features import (
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    ODDS_AT_TAU_NOW_COLUMN,
    POPULARITY_SHIFT_COLUMN,
)

ABLATION_FEATURE_COLUMNS: tuple[str, ...] = (
    ODDS_AT_TAU_NOW_COLUMN,
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    POPULARITY_SHIFT_COLUMN,
)


class ProxyAblationRow(TypedDict):
    feature: str
    auc_baseline: float
    auc_augmented: float
    delta_auc: float
    n_train: int
    n_test: int
    coefficient: float | None


def _prepare_xy(
    frame: pd.DataFrame,
    *,
    feature_cols: list[str],
    target_col: str = "target_win",
    baseline_col: str = "pred_proba",
) -> tuple[np.ndarray, np.ndarray] | None:
    cols = [baseline_col, *feature_cols, target_col]
    subset = frame[cols].copy()
    for col in cols:
        subset[col] = pd.to_numeric(subset[col], errors="coerce")
    subset = subset.dropna()
    if len(subset) < 50:
        return None
    y = subset[target_col].to_numpy(dtype=int)
    if len(np.unique(y)) < 2:
        return None
    x = subset[[baseline_col, *feature_cols]].to_numpy(dtype=float)
    return x, y


def _fit_auc(x: np.ndarray, y: np.ndarray) -> float:
    model = LogisticRegression(max_iter=500, class_weight="balanced")
    model.fit(x, y)
    proba = model.predict_proba(x)[:, 1]
    return float(roc_auc_score(y, proba))


def evaluate_proxy_ablation_holdout(
    joined: pd.DataFrame,
    *,
    train_week_labels: frozenset[str] = frozenset({"2026w19", "2026w20"}),
    test_week_labels: frozenset[str] = frozenset({"2026w21"}),
    week_col: str = "otp_e_week_label",
    target_col: str = "target_win",
    baseline_col: str = "pred_proba",
) -> list[ProxyAblationRow]:
    """週次ホールドアウトで ``pred_proba`` への軌道特徴の増分 AUC を測る.

    本番 Stage1 の再学習は行わない (Sprint 3 プロキシ ablation)。
    """
    if week_col not in joined.columns:
        msg = f"週ラベル列が無い: {week_col}"
        raise ValueError(msg)

    train = joined[joined[week_col].isin(sorted(train_week_labels))].copy()
    test = joined[joined[week_col].isin(sorted(test_week_labels))].copy()
    if train.empty or test.empty:
        msg = "train/test 週の行が空"
        raise ValueError(msg)

    train_xy = _prepare_xy(train, feature_cols=[], target_col=target_col, baseline_col=baseline_col)
    test_xy_baseline = _prepare_xy(test, feature_cols=[], target_col=target_col, baseline_col=baseline_col)
    if train_xy is None or test_xy_baseline is None:
        msg = "ベースライン用の有効行が不足"
        raise ValueError(msg)

    x_train_b, y_train = train_xy
    x_test_b, y_test = test_xy_baseline
    scaler_b = StandardScaler()
    x_train_b_scaled = scaler_b.fit_transform(x_train_b)
    x_test_b_scaled = scaler_b.transform(x_test_b)
    model_b = LogisticRegression(max_iter=500, class_weight="balanced")
    model_b.fit(x_train_b_scaled, y_train)
    auc_baseline_test = float(roc_auc_score(y_test, model_b.predict_proba(x_test_b_scaled)[:, 1]))

    rows: list[ProxyAblationRow] = []
    for feature in ABLATION_FEATURE_COLUMNS:
        train_xy_f = _prepare_xy(train, feature_cols=[feature], target_col=target_col, baseline_col=baseline_col)
        test_xy_f = _prepare_xy(test, feature_cols=[feature], target_col=target_col, baseline_col=baseline_col)
        if train_xy_f is None or test_xy_f is None:
            rows.append(
                ProxyAblationRow(
                    feature=feature,
                    auc_baseline=auc_baseline_test,
                    auc_augmented=float("nan"),
                    delta_auc=float("nan"),
                    n_train=int(len(train_xy_f[0]) if train_xy_f else 0),
                    n_test=int(len(test_xy_f[0]) if test_xy_f else 0),
                    coefficient=None,
                ),
            )
            continue

        x_train_f, _ = train_xy_f
        x_test_f, y_test_f = test_xy_f
        scaler_f = StandardScaler()
        x_train_f_scaled = scaler_f.fit_transform(x_train_f)
        x_test_f_scaled = scaler_f.transform(x_test_f)
        model_f = LogisticRegression(max_iter=500, class_weight="balanced")
        model_f.fit(x_train_f_scaled, y_train)
        auc_aug_test = float(roc_auc_score(y_test_f, model_f.predict_proba(x_test_f_scaled)[:, 1]))
        coef = float(model_f.coef_[0][1]) if model_f.coef_.shape[1] > 1 else None
        rows.append(
            ProxyAblationRow(
                feature=feature,
                auc_baseline=auc_baseline_test,
                auc_augmented=auc_aug_test,
                delta_auc=auc_aug_test - auc_baseline_test,
                n_train=len(x_train_f),
                n_test=len(x_test_f),
                coefficient=coef,
            ),
        )

    return rows


def proxy_ablation_summary(rows: list[ProxyAblationRow]) -> dict[str, Any]:
    """採否ゲート用の要約 (delta_auc の最大値等)."""
    finite = [r for r in rows if math.isfinite(r["delta_auc"])]
    best = max(finite, key=lambda r: r["delta_auc"]) if finite else None
    return {
        "n_features_evaluated": len(rows),
        "n_finite": len(finite),
        "best_feature": best["feature"] if best else None,
        "best_delta_auc_test": best["delta_auc"] if best else None,
        "adoption_proxy_threshold_delta_auc": 0.005,
        "proxy_pass": bool(best and best["delta_auc"] >= 0.005),
    }
