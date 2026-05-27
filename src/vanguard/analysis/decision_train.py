"""Decision 層の LightGBM 学習・評価 (`decision_stub_train` の発展版).

``decision_stub_train`` のロジスティック回帰を LightGBM に置き換え、
非線形の相互作用 (EV 閾値判定など) を拾えるようにする。
race_id 単位の GroupShuffleSplit を維持し、学習・検証の情報漏洩を防ぐ。
"""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any, Literal

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    CONFIDENCE_GAP_COLUMN,
    DECISION_ROW_KEYS,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_NORMALIZED_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    KL_ZONE_MULTIPLIER_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LAYER1_PROB_PLACEHOLDER,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
    RANK_RATIO_COLUMN,
    SIGNED_KL_COLUMN,
    ZONE_LABEL_COLUMN,
    decision_dataset_v0_1_column_order,
    decision_dataset_v0_2_column_order,
    decision_dataset_v0_2_pre_off_column_order,
    decision_dataset_v0_2_race_meta_column_order,
    decision_dataset_v0_2_race_meta_pre_off_column_order,
    decision_dataset_v0_column_order,
)
from vanguard.analysis.decision_race_meta_wiring import decision_race_meta_column_names

SplitMode = Literal["stratified_row", "group_race_id"]
FeatureSet = Literal["v0", "v0_1", "v0_2", "v0_2_race_meta", "v0_2_pre_off", "v0_2_race_meta_pre_off"]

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

FEATURE_COLUMNS_V0_2: tuple[str, ...] = (
    *FEATURE_COLUMNS_V0_1,
    RANK_RATIO_COLUMN,
    "zone_ord",
    IMPLIED_PROB_NORMALIZED_COLUMN,
    SIGNED_KL_COLUMN,
    KL_ZONE_MULTIPLIER_COLUMN,
)

FEATURE_COLUMNS_V0_2_RACE_META: tuple[str, ...] = (
    *FEATURE_COLUMNS_V0_2,
    *tuple(decision_race_meta_column_names()),
)

FEATURE_COLUMNS_V0_2_PRE_OFF: tuple[str, ...] = (
    *FEATURE_COLUMNS_V0_2,
    BODY_WEIGHT_TODAY_Z_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
)

FEATURE_COLUMNS_V0_2_RACE_META_PRE_OFF: tuple[str, ...] = (
    *FEATURE_COLUMNS_V0_2_RACE_META,
    BODY_WEIGHT_TODAY_Z_COLUMN,
    ODDS_FLOW_SIGNED_COLUMN,
)

_ZONE_ORD_MAP: dict[str, float] = {"A": 0.0, "B": 1.0, "C": 2.0}


def _columns_for_feature_set(feature_set: FeatureSet) -> tuple[str, ...]:
    if feature_set == "v0":
        return FEATURE_COLUMNS
    if feature_set == "v0_1":
        return FEATURE_COLUMNS_V0_1
    if feature_set == "v0_2":
        return FEATURE_COLUMNS_V0_2
    if feature_set == "v0_2_race_meta":
        return FEATURE_COLUMNS_V0_2_RACE_META
    if feature_set == "v0_2_pre_off":
        return FEATURE_COLUMNS_V0_2_PRE_OFF
    if feature_set == "v0_2_race_meta_pre_off":
        return FEATURE_COLUMNS_V0_2_RACE_META_PRE_OFF
    msg = f"未知の feature_set: {feature_set!r}"
    raise ValueError(msg)


def _required_columns_for_feature_set(feature_set: FeatureSet) -> list[str]:
    if feature_set == "v0":
        return decision_dataset_v0_column_order()
    if feature_set == "v0_1":
        return decision_dataset_v0_1_column_order()
    if feature_set == "v0_2":
        return decision_dataset_v0_2_column_order()
    if feature_set == "v0_2_pre_off":
        return decision_dataset_v0_2_pre_off_column_order()
    if feature_set == "v0_2_race_meta":
        return decision_dataset_v0_2_race_meta_column_order()
    return decision_dataset_v0_2_race_meta_pre_off_column_order()


_DEFAULT_LGB_PARAMS: dict[str, Any] = {
    "objective": "binary",
    "metric": "binary_logloss",
    "num_leaves": 31,
    "max_depth": 5,
    "min_child_samples": 40,
    "learning_rate": 0.05,
    "n_estimators": 200,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "verbose": -1,
}


def validate_decision_frame(df: pd.DataFrame, *, feature_set: FeatureSet = "v0") -> None:
    """Decision 学習 CSV の必須列 (v0 / v0.1 / v0.2) を確認する."""
    required = _required_columns_for_feature_set(feature_set)
    missing = [c for c in required if c not in df.columns]
    if missing:
        msg = f"必須列が欠ける: {missing}"
        raise ValueError(msg)


def _prepare_feature_matrix(df: pd.DataFrame, *, feature_set: FeatureSet) -> pd.DataFrame:
    """特徴量行列を構築する (NaN 処理含む)."""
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
        x[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = pd.to_numeric(
            df[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN], errors="coerce"
        ).fillna(0.0)
    if feature_set in ("v0_2", "v0_2_race_meta", "v0_2_pre_off", "v0_2_race_meta_pre_off"):
        x[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = pd.to_numeric(
            df[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN], errors="coerce"
        ).fillna(0.0)
        x[RANK_RATIO_COLUMN] = pd.to_numeric(df[RANK_RATIO_COLUMN], errors="coerce").fillna(1.0)
        zone_raw = df[ZONE_LABEL_COLUMN].astype(str).str.strip().str.upper()
        x["zone_ord"] = zone_raw.map(_ZONE_ORD_MAP).fillna(2.0)
        x[IMPLIED_PROB_NORMALIZED_COLUMN] = pd.to_numeric(df[IMPLIED_PROB_NORMALIZED_COLUMN], errors="coerce").fillna(
            0.0
        )
        x[SIGNED_KL_COLUMN] = pd.to_numeric(df[SIGNED_KL_COLUMN], errors="coerce").fillna(0.0)
        x[KL_ZONE_MULTIPLIER_COLUMN] = pd.to_numeric(df[KL_ZONE_MULTIPLIER_COLUMN], errors="coerce").fillna(1.0)
    if feature_set in ("v0_2_pre_off", "v0_2_race_meta_pre_off"):
        x[BODY_WEIGHT_TODAY_Z_COLUMN] = pd.to_numeric(df[BODY_WEIGHT_TODAY_Z_COLUMN], errors="coerce").fillna(0.0)
        x[ODDS_FLOW_SIGNED_COLUMN] = pd.to_numeric(df[ODDS_FLOW_SIGNED_COLUMN], errors="coerce").fillna(0.0)
    if feature_set in ("v0_2_race_meta", "v0_2_race_meta_pre_off"):
        for col in decision_race_meta_column_names():
            x[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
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
    """``race_id`` 単位でホールドアウトし、学習側に 2 クラスが載る分割を探す."""
    for trial in range(max_trials):
        rs = int(random_state) + trial
        splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=rs)
        train_idx, test_idx = next(splitter.split(np.zeros(len(groups)), y, groups=groups))
        y_tr = y.iloc[train_idx]
        if int(y_tr.nunique()) >= 2:
            return train_idx, test_idx, trial
    msg = "グループ分割で学習側に 2 クラスが現れなかった (race 数・正例率を増やすか --split-mode stratified_row を試す)"
    raise ValueError(msg)


def train_decision_lgbm(
    df: pd.DataFrame,
    *,
    test_size: float = 0.25,
    random_state: int = 42,
    min_rows: int = 8,
    split_mode: SplitMode = "group_race_id",
    lgb_params: dict[str, Any] | None = None,
    model_output_path: Path | None = None,
    feature_set: FeatureSet = "v0",
) -> dict[str, Any]:
    """``realized_profit_units > 0`` を正ラベルとする LightGBM 二値分類で評価する.

    Args:
        df: ``decision_dataset_v0_column_order`` または v0.1 列付きの DataFrame.
        test_size: テスト比率.
        random_state: 乱数シード.
        min_rows: 最小行数.
        split_mode: ``group_race_id`` (既定) は同一 ``race_id`` が学習・検証に跨がらない.
        lgb_params: LightGBM パラメータの上書き.
        model_output_path: 指定時に学習済みモデルを pickle 保存する.
        feature_set: ``v0_1`` / ``v0_2`` のとき拡張列を特徴に加える.

    Returns:
        ステータス・メトリクス・特徴量重要度を含む辞書.
    """
    feat_cols = _columns_for_feature_set(feature_set)
    validate_decision_frame(df, feature_set=feature_set)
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
    x_mat = _prepare_feature_matrix(df, feature_set=feature_set)
    race_counts: dict[str, int] | None = None

    if split_mode == "stratified_row":
        x_train, x_test, y_train, y_test = train_test_split(
            x_mat, y, test_size=test_size, random_state=random_state, stratify=y
        )
        split_trial = 0
    elif split_mode == "group_race_id":
        ri = _race_id_group_series(df)
        n_race = int(ri.nunique())
        if n_race < 2:
            msg = "group_race_id 分割には race_id が 2 種類以上必要"
            raise ValueError(msg)
        groups = ri.to_numpy()
        train_idx, test_idx, split_trial = _group_train_test_indices(
            groups, y, test_size=test_size, random_state=random_state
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

    params = {**_DEFAULT_LGB_PARAMS, **(lgb_params or {})}
    n_estimators = int(params.pop("n_estimators", 200))
    clf = lgb.LGBMClassifier(n_estimators=n_estimators, random_state=random_state, **params)
    clf.fit(x_train, y_train)

    if model_output_path is not None:
        model_output_path.parent.mkdir(parents=True, exist_ok=True)
        with model_output_path.open("wb") as f:
            pickle.dump(clf, f)

    proba = clf.predict_proba(x_test)[:, 1]
    pred = (proba >= 0.5).astype(int)

    importance_gain = dict(
        zip(
            [str(c) for c in feat_cols],
            clf.booster_.feature_importance(importance_type="gain").tolist(),
            strict=True,
        )
    )

    clipped_proba = np.clip(proba, 1.0e-15, 1.0 - 1.0e-15)
    out: dict[str, Any] = {
        "status": "ok",
        "model": "lightgbm",
        "feature_set": feature_set,
        "split_mode": split_mode,
        "split_trial": split_trial,
        "n_rows": n,
        "n_train": len(x_train),
        "n_test": len(x_test),
        "accuracy": float(accuracy_score(y_test, pred)),
        "log_loss": float(log_loss(y_test, clipped_proba)),
        "brier_score": float(brier_score_loss(y_test, clipped_proba)),
        "feature_columns": list(feat_cols),
        "feature_importance_gain": importance_gain,
        "n_estimators_actual": clf.n_estimators,
        "model_output_path": str(model_output_path) if model_output_path else None,
    }
    if race_counts is not None:
        out.update(race_counts)
    try:
        out["roc_auc"] = float(roc_auc_score(y_test, proba))
    except ValueError:
        out["roc_auc"] = None
    return out
