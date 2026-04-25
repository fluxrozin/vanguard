"""Decision v0 CSV 向けの最小ロジスティック学習スタブ (ベースライン用).

本番の買い判断パイプラインの代替ではない。契約列を検証し、単純な二値分類の
メトリクスを JSON に載せるための骨格である。
"""

from __future__ import annotations

from typing import Any, Literal

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    DECISION_ROW_KEYS,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LAYER1_PROB_PLACEHOLDER,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
    decision_dataset_v0_1_column_order,
    decision_dataset_v0_column_order,
)

SplitMode = Literal["stratified_row", "group_race_id"]
FeatureSet = Literal["v0", "v0_1"]

FEATURE_COLUMNS: tuple[str, ...] = (
    LAYER1_PROB_PLACEHOLDER,
    PRE_RACE_ODDS_VALUE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    N_RUNNERS_COLUMN,
)

FEATURE_COLUMNS_V0_1: tuple[str, ...] = (*FEATURE_COLUMNS, LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN)


def _columns_for_feature_set(feature_set: FeatureSet) -> tuple[str, ...]:
    if feature_set == "v0":
        return FEATURE_COLUMNS
    if feature_set == "v0_1":
        return FEATURE_COLUMNS_V0_1
    msg = f"未知の feature_set: {feature_set!r}"
    raise ValueError(msg)


def validate_decision_v0_frame(df: pd.DataFrame, *, feature_set: FeatureSet = "v0") -> None:
    """Decision 学習 CSV の必須列 (v0 または v0.1) を確認する."""
    if feature_set == "v0":
        required = decision_dataset_v0_column_order()
    else:
        required = decision_dataset_v0_1_column_order()
    missing = [c for c in required if c not in df.columns]
    if missing:
        msg = f"必須列が欠ける: {missing}"
        raise ValueError(msg)


def _prepare_feature_matrix(df: pd.DataFrame, *, feature_set: FeatureSet) -> pd.DataFrame:
    x = pd.DataFrame(index=df.index)
    x[LAYER1_PROB_PLACEHOLDER] = pd.to_numeric(df[LAYER1_PROB_PLACEHOLDER], errors="coerce").clip(1.0e-6, 1.0 - 1.0e-6)

    odds = pd.to_numeric(df[PRE_RACE_ODDS_VALUE_COLUMN], errors="coerce")
    med_o = float(odds.median())
    if not np.isfinite(med_o) or med_o <= 0.0:
        msg = "odds_pre_race に有効な中央値がない"
        raise ValueError(msg)
    odds = odds.replace(0.0, np.nan).fillna(med_o).clip(lower=1.0e-6)
    x[PRE_RACE_ODDS_VALUE_COLUMN] = odds

    x[MINUTES_BEFORE_SNAPSHOT_COLUMN] = pd.to_numeric(df[MINUTES_BEFORE_SNAPSHOT_COLUMN], errors="coerce").fillna(0.0)
    x[IMPLIED_PROB_PRE_RACE_COLUMN] = pd.to_numeric(df[IMPLIED_PROB_PRE_RACE_COLUMN], errors="coerce").fillna(0.0)
    x[CONFIDENCE_GAP_COLUMN] = pd.to_numeric(df[CONFIDENCE_GAP_COLUMN], errors="coerce").fillna(0.0)
    x[EXPECTED_VALUE_COLUMN] = pd.to_numeric(df[EXPECTED_VALUE_COLUMN], errors="coerce").fillna(0.0)

    n_raw = pd.to_numeric(df[N_RUNNERS_COLUMN], errors="coerce")
    med_n = float(n_raw.median())
    x[N_RUNNERS_COLUMN] = n_raw.fillna(med_n if np.isfinite(med_n) else 12.0)
    if feature_set == "v0_1":
        x[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = (
            pd.to_numeric(df[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN], errors="coerce").fillna(0.0)
        )
    keys = _columns_for_feature_set(feature_set)
    return x[list(keys)]


def _race_id_group_series(df: pd.DataFrame) -> pd.Series:
    col = DECISION_ROW_KEYS[0]
    return df[col].astype(str)


def _group_train_test_indices(
    groups: np.ndarray,
    y: pd.Series,
    *,
    test_size: float,
    random_state: int,
    max_trials: int = 64,
) -> tuple[np.ndarray, np.ndarray, int]:
    """``race_id`` 単位でホールドアウトし、学習側に2クラスが載る分割を探す."""
    for trial in range(max_trials):
        rs = int(random_state) + trial
        splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=rs)
        train_idx, test_idx = next(splitter.split(np.zeros(len(groups)), y, groups=groups))
        y_tr = y.iloc[train_idx]
        if int(y_tr.nunique()) >= 2:
            return train_idx, test_idx, trial
    msg = "グループ分割で学習側に2クラスが現れなかった (race 数・正例率を増やすか --split-mode stratified_row を試す)"
    raise ValueError(msg)


def train_decision_logistic_stub(
    df: pd.DataFrame,
    *,
    test_size: float = 0.25,
    random_state: int = 42,
    min_rows: int = 8,
    split_mode: SplitMode = "group_race_id",
    feature_set: FeatureSet = "v0",
) -> dict[str, Any]:
    """``realized_profit_units > 0`` を正ラベルとするロジスティック回帰の簡易評価を返す.

    ``split_mode=group_race_id`` (既定) は同一 ``race_id`` が学習・検証の両方に
    跨がらない ``GroupShuffleSplit`` である。学習側が単一クラスになる分割は
    乱数シードを繰り上げて最大64回再試行する。

    ``feature_set=v0_1`` では v0.1 データセットの特徴列 (``log_odds_layer1_over_pre_race_db`` 追加) を用いる。
    """
    validate_decision_v0_frame(df, feature_set=feature_set)
    n = len(df)
    if n < min_rows:
        msg = f"行数が少なすぎる (min_rows={min_rows}, n={n})"
        raise ValueError(msg)
    profit = pd.to_numeric(df[LABEL_REALIZED_PROFIT_UNITS], errors="coerce")
    y = (profit > 0.0).astype(int)
    if int(y.nunique()) < 2:
        return {
            "status": "single_class",
            "n_rows": n,
            "positive_rate": float(y.mean()),
        }
    feat_cols = _columns_for_feature_set(feature_set)
    x_mat = _prepare_feature_matrix(df, feature_set=feature_set)
    race_counts: dict[str, int] | None = None
    if split_mode == "stratified_row":
        x_train, x_test, y_train, y_test = train_test_split(
            x_mat,
            y,
            test_size=test_size,
            random_state=random_state,
            stratify=y,
        )
        split_trial = 0
    elif split_mode == "group_race_id":
        ri = _race_id_group_series(df)
        n_race = int(ri.nunique())
        if n_race < 2:
            msg = "group_race_id 分割には race_id が2種類以上必要"
            raise ValueError(msg)
        groups = ri.to_numpy()
        train_idx, test_idx, split_trial = _group_train_test_indices(
            groups,
            y,
            test_size=test_size,
            random_state=random_state,
        )
        x_train = x_mat.iloc[train_idx]
        x_test = x_mat.iloc[test_idx]
        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]
        race_counts = {
            "n_races_total": int(ri.nunique()),
            "n_races_train": int(ri.iloc[train_idx].nunique()),
            "n_races_test": int(ri.iloc[test_idx].nunique()),
        }
    else:
        msg = f"未知の split_mode: {split_mode!r}"
        raise ValueError(msg)
    clf = LogisticRegression(max_iter=400, random_state=random_state)
    clf.fit(x_train, y_train)
    proba = clf.predict_proba(x_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    out: dict[str, Any] = {
        "status": "ok",
        "feature_set": feature_set,
        "split_mode": split_mode,
        "split_trial": split_trial,
        "n_rows": n,
        "n_train": len(x_train),
        "n_test": len(x_test),
        "accuracy": float(accuracy_score(y_test, pred)),
        "log_loss": float(log_loss(y_test, np.clip(proba, 1.0e-15, 1.0 - 1.0e-15))),
        "feature_columns": list(feat_cols),
        "coef": {
            name: float(c)
            for name, c in zip(feat_cols, np.asarray(clf.coef_, dtype=float).reshape(-1), strict=True)
        },
        "intercept": float(clf.intercept_[0]),
    }
    if race_counts is not None:
        out.update(race_counts)
    try:
        out["roc_auc"] = float(roc_auc_score(y_test, proba))
    except ValueError:
        out["roc_auc"] = None
    return out
