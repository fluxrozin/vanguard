"""Walk-Forward 外の参照用特徴量スクリーニング: 本採否の補助。

L1 正則化ロジスティック、RFE (RandomForest 基準)、Permutation Importance
(sklearn.inspection) を実行する。

採否の拒否権には使わず、単列 ablation 等の優先順位付け・証跡裏取りに限定する。
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import RFE
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def _drop_zero_variance(arr: np.ndarray, names: list[str]) -> tuple[np.ndarray, list[str]]:
    """分散ゼロ列を除く."""
    if arr.size == 0:
        return arr, names
    variances = np.nanvar(arr, axis=0)
    keep = variances > 1e-12
    idx = np.flatnonzero(keep)
    return arr[:, idx], [names[i] for i in idx]


def compute_reference_selection_table(
    x_matrix: np.ndarray,
    y: np.ndarray,
    feature_names: list[str],
    *,
    seed: int,
    l1_c: float = 1.0,
    rfe_n_features: int = 40,
    rf_n_estimators: int = 200,
    perm_n_repeats: int = 10,
) -> pd.DataFrame:
    """参照用の列ごと真偽と投票数を返す.

    Args:
        x_matrix: 形状 (n_samples, n_features)。欠損可 (中央値補完する)。
        y: 形状 (n_samples,) の二値ラベル。
        feature_names: 列名。x_matrix の列数と一致すること。
        seed: 乱数シード。
        l1_c: L1 ロジスティックの C (逆正則化)。
        rfe_n_features: RFE で最終的に残す特徴数の目標 (実列数を上回らないようクリップ)。
        rf_n_estimators: RFE および Permutation Importance 用 RandomForest の n_estimators。
        perm_n_repeats: Permutation Importance のシャッフル反復回数。

    Returns:
        列: feature_name, lasso_l1_logistic, rfe_rf, perm_imp_selected, vote_count, vote_all_three
    """
    if x_matrix.ndim != 2:
        msg = "x_matrix は2次元配列である必要がある"
        raise ValueError(msg)
    if len(feature_names) != x_matrix.shape[1]:
        msg = "feature_names の長さは x_matrix の列数と一致させること"
        raise ValueError(msg)
    if y.shape[0] != x_matrix.shape[0]:
        msg = "y の長さは x_matrix の行数と一致させること"
        raise ValueError(msg)

    y_int = np.asarray(y).astype(np.int32, copy=False)
    uniq_y = np.unique(y_int)
    if len(uniq_y) < 2:
        msg = "y は2クラスを含む必要がある"
        raise ValueError(msg)
    if not set(uniq_y.tolist()).issubset({0, 1}):
        msg = "y は 0/1 二値である必要がある"
        raise ValueError(msg)

    imputer = SimpleImputer(strategy="median")
    x_imputed = imputer.fit_transform(x_matrix)
    x_imputed = np.asarray(x_imputed, dtype=np.float64)
    names = list(feature_names)
    x_use, names_use = _drop_zero_variance(x_imputed, names)
    n_feat = x_use.shape[1]
    if n_feat == 0:
        return pd.DataFrame(
            columns=[
                "feature_name",
                "lasso_l1_logistic",
                "rfe_rf",
                "perm_imp_selected",
                "vote_count",
                "vote_all_three",
            ],
        )

    # --- L1 ロジスティック: 係数非ゼロ = 選択 ---
    n_features_l1 = min(n_feat, x_use.shape[0] - 1) if x_use.shape[0] > 1 else 1
    l1_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                LogisticRegression(
                    solver="saga",
                    l1_ratio=1.0,
                    C=float(l1_c),
                    max_iter=5000,
                    random_state=seed,
                    tol=1e-3,
                    class_weight="balanced",
                ),
            ),
        ],
    )
    l1_pipe.fit(x_use, y_int)
    coef = np.asarray(l1_pipe.named_steps["clf"].coef_).ravel()
    if coef.shape[0] != n_feat:
        msg = "L1 係数次元が特徴数と一致しない"
        raise RuntimeError(msg)
    l1_sel = np.abs(coef) > 1e-8
    # 完全分離等で全ゼロになり得るため、上位 n_features_l1 をフォールバック採用
    if not np.any(l1_sel) and n_feat > 0:
        top = min(n_features_l1, n_feat)
        order = np.argsort(-np.abs(coef))[:top]
        l1_sel = np.zeros(n_feat, dtype=bool)
        l1_sel[order] = True

    # --- RFE (RandomForest) ---
    target_k = max(1, min(int(rfe_n_features), n_feat))
    step = max(1, min(10, n_feat // 10 or 1))
    rf_base = RandomForestClassifier(
        n_estimators=int(rf_n_estimators),
        random_state=seed,
        n_jobs=-1,
        class_weight="balanced_subsample",
    )
    rfe = RFE(estimator=rf_base, n_features_to_select=target_k, step=step)
    rfe.fit(x_use, y_int)
    rfe_sel = rfe.support_

    # --- Permutation Importance (sklearn): 平均重要度 > 0 を選択 ---
    rf_perm = RandomForestClassifier(
        n_estimators=int(rf_n_estimators),
        max_depth=7,
        random_state=seed + 2,
        n_jobs=-1,
        class_weight="balanced_subsample",
    )
    rf_perm.fit(x_use, y_int)
    perm_result = permutation_importance(
        rf_perm,
        x_use,
        y_int,
        n_repeats=int(perm_n_repeats),
        random_state=seed + 2,
        n_jobs=-1,
        scoring="accuracy",
    )
    perm_mean = np.asarray(perm_result.importances_mean)
    perm_sel = perm_mean > 0

    votes = l1_sel.astype(np.int8) + rfe_sel.astype(np.int8) + perm_sel.astype(np.int8)
    all_three = votes == 3

    return pd.DataFrame(
        {
            "feature_name": names_use,
            "lasso_l1_logistic": l1_sel,
            "rfe_rf": rfe_sel,
            "perm_imp_selected": perm_sel,
            "vote_count": votes.astype(np.int8),
            "vote_all_three": all_three,
        },
    )
