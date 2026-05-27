"""race-meta 層 Phase 1 学習パイプライン (Plan §5.9)."""

from __future__ import annotations

import pickle
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog
from sklearn.model_selection import GroupKFold

from vanguard.analysis.data_loader import load_courses, load_entry_stats, load_race_entries
from vanguard.analysis.features import build_features
from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS
from vanguard.analysis.race_meta_labels import (
    build_par_time_lookup,
    classify_pace_scenario,
    compute_race_pace_index,
    compute_track_bias_front_back,
    compute_track_bias_inner_outer,
    multiclass_brier_score,
    pace_scenario_to_index,
)

logger = structlog.get_logger()

RACE_META_FEATURE_COLUMNS: tuple[str, ...] = (
    "distance",
    "starter_count",
    "track_type",
    "track_condition_ord",
    "grade_ord",
    "weather_ord",
    "pace_pressure",
    "field_strength",
    "n_front_runners",
    "sum_stalker_prob",
    "sum_closer_prob",
    "straight_distance_norm",
    "elevation_diff_norm",
)


def _scaled_lgbm_params(base: dict[str, Any], n_rows: int) -> dict[str, Any]:
    """小規模データ(単体テスト)では木数を抑えてタイムアウトを避ける."""
    params = dict(base)
    if n_rows < 200:
        params["n_estimators"] = min(int(params.get("n_estimators", 200)), 20)
    return params


_PACE_LGBM_PARAMS: dict[str, Any] = {
    "objective": "multiclass",
    "num_class": len(PACE_SCENARIO_LABELS),
    "metric": "multi_logloss",
    "num_leaves": 31,
    "max_depth": 6,
    "min_child_samples": 30,
    "learning_rate": 0.05,
    "n_estimators": 300,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "verbose": -1,
}

_BIAS_LGBM_PARAMS: dict[str, Any] = {
    "objective": "regression",
    "metric": "l1",
    "num_leaves": 31,
    "max_depth": 5,
    "min_child_samples": 40,
    "learning_rate": 0.05,
    "n_estimators": 200,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "verbose": -1,
}


class RaceMetaTrainResult(TypedDict):
    """学習結果メタデータ."""

    generated_at: str
    phase: int
    status: str
    train_range: dict[str, str]
    n_races: int
    n_races_labeled: int
    feature_columns: list[str]
    models: dict[str, Any]
    oof_metrics: dict[str, float]
    pace_scenario_distribution: dict[str, int]


def load_race_meta_horse_frame(
    start_date: str,
    end_date: str,
    *,
    statement_timeout_ms: int = 600_000,
) -> pd.DataFrame:
    """PostgreSQL から race-meta 学習用 per-horse フレームを構築する.

    Layer1 学習用 ``build_backtest_dataframe`` より軽量な結合のみ行う
    (払戻・前走・拡張統計は不要)。
    """
    logger.info("race-meta 学習データをロード", start=start_date, end=end_date)
    horse_df = load_race_entries(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )
    if horse_df.empty:
        logger.warning("出走馬データが空", start=start_date, end=end_date)
        return horse_df

    entry_stats = load_entry_stats(
        start_date=start_date,
        end_date=end_date,
        statement_timeout_ms=statement_timeout_ms,
    )
    horse_df = horse_df.merge(entry_stats, on=["race_id", "horse_cd"], how="left")

    courses = load_courses(statement_timeout_ms=statement_timeout_ms)
    horse_df = horse_df.merge(courses, on=["course_cd", "track_cd", "distance"], how="left")

    horse_df["signed_weight_diff"] = horse_df["weight_diff"].fillna(0).astype(float)
    horse_df.loc[horse_df["weight_diff_sign"] == "-", "signed_weight_diff"] *= -1

    return build_features(horse_df)


def aggregate_race_meta_frame(horse_df: pd.DataFrame) -> pd.DataFrame:
    """per-horse フレームをレース単位に集約し、事後ラベルを付与する."""
    if horse_df.empty:
        return pd.DataFrame()

    work = horse_df.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    par_lookup = build_par_time_lookup(work)

    rows: list[dict[str, object]] = []
    for race_id, race_df in work.groupby("race_id", sort=False):
        first = race_df.iloc[0]
        pace_index = compute_race_pace_index(race_df, par_time_by_key=par_lookup)
        pace_label = classify_pace_scenario(pace_index)

        front_prob = pd.to_numeric(race_df.get("horse_front_runner_prob"), errors="coerce").fillna(0.0)
        stalk_prob = pd.to_numeric(race_df.get("horse_stalker_prob"), errors="coerce").fillna(0.0)
        closer_prob = pd.to_numeric(race_df.get("horse_closer_prob"), errors="coerce").fillna(0.0)
        pace_pressure_series = pd.to_numeric(race_df.get("pace_pressure"), errors="coerce")

        row: dict[str, object] = {
            "race_id": str(race_id),
            "race_date": first["race_date"],
            "distance": int(pd.to_numeric(first.get("distance"), errors="coerce")),
            "starter_count": int(pd.to_numeric(first.get("starter_count"), errors="coerce")),
            "track_type": int(pd.to_numeric(first.get("track_type"), errors="coerce")),
            "track_condition_ord": int(pd.to_numeric(first.get("track_condition_ord"), errors="coerce")),
            "grade_ord": int(pd.to_numeric(first.get("grade_ord"), errors="coerce")),
            "weather_ord": int(pd.to_numeric(first.get("weather_ord"), errors="coerce")),
            "pace_pressure": float(pace_pressure_series.iloc[0]) if pace_pressure_series.notna().any() else 0.0,
            "field_strength": float(pd.to_numeric(first.get("field_strength"), errors="coerce")),
            "n_front_runners": float(front_prob.sum()),
            "sum_stalker_prob": float(stalk_prob.sum()),
            "sum_closer_prob": float(closer_prob.sum()),
            "straight_distance_norm": float(pd.to_numeric(first.get("straight_distance_norm"), errors="coerce")),
            "elevation_diff_norm": float(pd.to_numeric(first.get("elevation_diff_norm"), errors="coerce")),
            "pace_index": pace_index,
            "pace_scenario": pace_label,
            "track_bias_inner_outer": compute_track_bias_inner_outer(race_df),
            "track_bias_front_back": compute_track_bias_front_back(race_df),
        }
        rows.append(row)

    out = pd.DataFrame(rows)
    out = out.dropna(subset=["pace_scenario", "track_bias_inner_outer", "track_bias_front_back"])
    logger.info("レース単位集約完了", n_races=len(out), n_horse_rows=len(work))
    return out


def _prepare_feature_matrix(race_df: pd.DataFrame) -> pd.DataFrame:
    x = pd.DataFrame(index=race_df.index)
    for col in RACE_META_FEATURE_COLUMNS:
        x[col] = pd.to_numeric(race_df.get(col), errors="coerce").fillna(0.0)
    return x


def train_race_meta_models(
    race_df: pd.DataFrame,
    *,
    n_splits: int = 5,
    random_state: int = 42,
    model_output_dir: Path | None = None,
) -> RaceMetaTrainResult:
    """race-meta LightGBM を time-ordered GroupKFold OOF で学習する."""
    if race_df.empty:
        msg = "学習対象レースが空である"
        raise ValueError(msg)

    labeled = race_df.dropna(subset=["pace_scenario"]).copy()
    if labeled.empty:
        msg = "pace_scenario ラベル付きレースが空である"
        raise ValueError(msg)

    labeled = labeled.sort_values("race_date").reset_index(drop=True)
    x = _prepare_feature_matrix(labeled)
    y_pace = labeled["pace_scenario"].map(pace_scenario_to_index).astype(int).to_numpy()
    y_inner = labeled["track_bias_inner_outer"].astype(float).to_numpy()
    y_front = labeled["track_bias_front_back"].astype(float).to_numpy()
    groups = labeled["race_date"].dt.to_period("M").astype(str).to_numpy()

    n_classes = len(PACE_SCENARIO_LABELS)
    oof_pace_prob = np.zeros((len(labeled), n_classes), dtype=float)
    oof_inner = np.full(len(labeled), np.nan, dtype=float)
    oof_front = np.full(len(labeled), np.nan, dtype=float)

    pace_params = _scaled_lgbm_params(_PACE_LGBM_PARAMS, len(labeled))
    bias_params = _scaled_lgbm_params(_BIAS_LGBM_PARAMS, len(labeled))

    splitter = GroupKFold(n_splits=min(n_splits, len(np.unique(groups))))
    for fold_idx, (train_idx, valid_idx) in enumerate(splitter.split(x, y_pace, groups)):
        x_train, x_valid = x.iloc[train_idx], x.iloc[valid_idx]

        pace_model = lgb.LGBMClassifier(**pace_params, random_state=random_state + fold_idx)
        pace_model.fit(x_train, y_pace[train_idx])
        fold_proba = pace_model.predict_proba(x_valid)
        aligned = np.zeros((len(valid_idx), n_classes), dtype=float)
        for col_idx, cls in enumerate(pace_model.classes_):
            aligned[:, int(cls)] = fold_proba[:, col_idx]
        oof_pace_prob[valid_idx] = aligned

        inner_model = lgb.LGBMRegressor(**bias_params, random_state=random_state + fold_idx)
        inner_model.fit(x_train, y_inner[train_idx])
        oof_inner[valid_idx] = inner_model.predict(x_valid)

        front_model = lgb.LGBMRegressor(**bias_params, random_state=random_state + fold_idx + 100)
        front_model.fit(x_train, y_front[train_idx])
        oof_front[valid_idx] = front_model.predict(x_valid)

        logger.info("race-meta OOF fold 完了", fold=fold_idx + 1, valid_rows=len(valid_idx))

    pace_brier = multiclass_brier_score(y_pace, oof_pace_prob, n_classes=n_classes)
    inner_mae = float(np.mean(np.abs(oof_inner - y_inner)))
    front_mae = float(np.mean(np.abs(oof_front - y_front)))

    final_pace = lgb.LGBMClassifier(**pace_params, random_state=random_state)
    final_pace.fit(x, y_pace)
    final_inner = lgb.LGBMRegressor(**bias_params, random_state=random_state)
    final_inner.fit(x, y_inner)
    final_front = lgb.LGBMRegressor(**bias_params, random_state=random_state + 1)
    final_front.fit(x, y_front)

    models: dict[str, Any] = {
        "pace_scenario": final_pace,
        "track_bias_inner_outer": final_inner,
        "track_bias_front_back": final_front,
    }
    if model_output_dir is not None:
        model_output_dir.mkdir(parents=True, exist_ok=True)
        for name, model in models.items():
            path = model_output_dir / f"{name}.pkl"
            path.write_bytes(pickle.dumps(model))
            logger.info("モデルを保存", name=name, path=str(path))

    dist = labeled["pace_scenario"].value_counts().to_dict()
    return RaceMetaTrainResult(
        generated_at=datetime.now(tz=UTC).isoformat(),
        phase=1,
        status="trained",
        train_range={
            "start": str(labeled["race_date"].min().date()),
            "end": str(labeled["race_date"].max().date()),
        },
        n_races=len(race_df),
        n_races_labeled=len(labeled),
        feature_columns=list(RACE_META_FEATURE_COLUMNS),
        models={
            "pace_scenario": {"type": "lightgbm_multiclass", "trained": True, "classes": list(PACE_SCENARIO_LABELS)},
            "track_bias_inner_outer": {"type": "lightgbm_regression", "trained": True},
            "track_bias_front_back": {"type": "lightgbm_regression", "trained": True},
        },
        oof_metrics={
            "pace_scenario_brier": pace_brier,
            "track_bias_inner_outer_mae": inner_mae,
            "track_bias_front_back_mae": front_mae,
        },
        pace_scenario_distribution={str(k): int(v) for k, v in dist.items()},
    )
