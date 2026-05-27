"""Decision 学習用データセットの組み立て (`predictions.csv` 起点).

`pre_race_odds_snapshot` を渡した場合は ``load_odds_snapshot`` 相当の列
(``race_id``, ``horse_number``, ``odds_snapshot``、任意で ``minutes_before_snapshot``) を左結合し、
``odds_pre_race`` に採用する。欠損は任意で ``predictions.odds`` にフォールバックする。
スナップ由来の分は ``minutes_before_snapshot`` に入り、未結合・フォールバック行は NaN。

``pre_race_odds_snapshot`` が未指定で ``predictions`` に ``db_pre_race_odds`` 等がある場合 (Phase A 同梱列)、
**CLI の DB 再結合なし**で同値を使う。``--join-odds-snapshot`` を併用する場合は **明示 DataFrame 側を優先**し、
同梱列は使われない (二重結合を避ける。outline §3.1 注に整合).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from vanguard.analysis.data_loader import _validate_snapshot_key, load_odds_snapshot
from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_NORMALIZED_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    KL_ZONE_MULTIPLIER_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LABEL_REALIZED_ROI,
    LAYER1_PROB_PLACEHOLDER,
    LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    ODDS_LAYER1_BACKTEST_COLUMN,
    PACE_CONTROLLER_STRENGTH_COLUMN,
    PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN,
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
from vanguard.analysis.decision_race_meta_wiring import (
    decision_race_meta_column_names,
    flatten_race_meta_for_decision_row,
)
from vanguard.analysis.pre_off_features import compute_pre_off_columns_from_predictions
from vanguard.analysis.race_meta_constants import RACE_META_FEATURE_COLUMNS
from vanguard.analysis.race_meta_inference import DEFAULT_RACE_META_MODEL_DIR
from vanguard.analysis.zone import implied_probability, kl_zone_multiplier, resolve_rank_ratio, signed_kl

_DEFAULT_STAKE_JPY = 100.0

_RACE_LEVEL_SOURCE_COLUMNS: tuple[str, ...] = (
    "distance",
    "starter_count",
    "track_type",
    "track_condition_ord",
    "grade_ord",
    "weather_ord",
    "pace_pressure",
    "field_strength",
    "straight_distance_norm",
    "elevation_diff_norm",
    "horse_front_runner_prob",
    "horse_stalker_prob",
    "horse_closer_prob",
)

_REQUIRED_PREDICTION_COLS: tuple[str, ...] = (
    "race_id",
    "horse_number",
    "pred_proba",
    "odds",
    "target_win",
    "win_payout",
)


def _validate_predictions_columns(df: pd.DataFrame) -> None:
    missing = [c for c in _REQUIRED_PREDICTION_COLS if c not in df.columns]
    if missing:
        msg = f"predictions に Decision v0 必須列が不足: {missing}"
        raise ValueError(msg)


def _prepare_predictions_subset(predictions: pd.DataFrame) -> pd.DataFrame:
    _validate_predictions_columns(predictions)
    df = predictions.copy()
    df["race_id"] = df["race_id"].astype(str)
    df["horse_number"] = pd.to_numeric(df["horse_number"], errors="coerce").astype("Int64")
    df = df.dropna(subset=["horse_number"]).copy()
    df["horse_number"] = df["horse_number"].astype(int)
    return df


def _race_date_bounds_from_predictions(predictions: pd.DataFrame) -> tuple[str, str]:
    if "race_date" not in predictions.columns:
        msg = "オッズスナップショット結合には predictions に race_date が必要"
        raise ValueError(msg)
    rd = pd.to_datetime(predictions["race_date"], errors="coerce")
    if bool(rd.isna().all()):
        msg = "race_date がすべて欠損のためスナップショット範囲を切れない"
        raise ValueError(msg)
    return str(rd.min().date()), str(rd.max().date())


def load_pre_race_odds_snapshot_for_predictions(
    predictions: pd.DataFrame,
    *,
    snapshot_key: str = "t6",
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """``predictions`` の ``race_date`` 範囲で ``load_odds_snapshot`` を呼び、結合用に正規化する."""
    _validate_predictions_columns(predictions)
    start_date, end_date = _race_date_bounds_from_predictions(predictions)
    raw = load_odds_snapshot(
        start_date=start_date,
        end_date=end_date,
        snapshot_key=snapshot_key,
        statement_timeout_ms=statement_timeout_ms,
    )
    out = raw.copy()
    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["horse_number"]).copy()
    out["horse_number"] = out["horse_number"].astype(int)
    out["odds_snapshot"] = pd.to_numeric(out["odds_snapshot"], errors="coerce")
    return out[["race_id", "horse_number", "odds_snapshot", "minutes_before_snapshot"]].copy()


def merge_db_pre_race_odds_snapshot_into_predictions(
    predictions: pd.DataFrame,
    *,
    snapshot_key: str = "t6",
    statement_timeout_ms: int | None = None,
) -> pd.DataFrame:
    """研究 Run の ``predictions`` に DB 発走前スナップ列 (``db_*``) を左結合する.

    ``race_entries.odds_anomaly`` 由来。学習用 ``get_feature_columns`` には入れない export 専用。
    """
    normalized = _validate_snapshot_key(snapshot_key)
    snap = load_pre_race_odds_snapshot_for_predictions(
        predictions,
        snapshot_key=normalized,
        statement_timeout_ms=statement_timeout_ms,
    )
    snap = snap.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
    snap = snap.rename(
        columns={
            "odds_snapshot": "db_pre_race_odds",
            "minutes_before_snapshot": "db_minutes_before_snapshot",
        }
    )
    out = predictions.copy()
    for c in ("db_pre_race_odds", "db_minutes_before_snapshot", "db_odds_snapshot_key"):
        if c in out.columns:
            out = out.drop(columns=[c])
    out["race_id"] = out["race_id"].astype(str)
    snap["race_id"] = snap["race_id"].astype(str)
    out = out.merge(
        snap,
        on=["race_id", "horse_number"],
        how="left",
    )
    out["db_odds_snapshot_key"] = normalized
    return out


def aggregate_race_features_from_predictions(predictions: pd.DataFrame) -> dict[str, dict[str, object]]:
    """predictions を race_id 単位に集約し race-meta 推論入力 dict を返す."""
    base = predictions.copy()
    base["race_id"] = base["race_id"].astype(str)
    out: dict[str, dict[str, object]] = {}
    for race_id, race_df in base.groupby("race_id", sort=False):
        first = race_df.iloc[0]
        starter_raw = pd.to_numeric(first.get("starter_count"), errors="coerce")
        starter_count = int(starter_raw) if pd.notna(starter_raw) else len(race_df)
        front_prob = (
            pd.to_numeric(race_df["horse_front_runner_prob"], errors="coerce").fillna(0.0)
            if "horse_front_runner_prob" in race_df.columns
            else pd.Series(0.0, index=race_df.index)
        )
        stalk_prob = (
            pd.to_numeric(race_df["horse_stalker_prob"], errors="coerce").fillna(0.0)
            if "horse_stalker_prob" in race_df.columns
            else pd.Series(0.0, index=race_df.index)
        )
        closer_prob = (
            pd.to_numeric(race_df["horse_closer_prob"], errors="coerce").fillna(0.0)
            if "horse_closer_prob" in race_df.columns
            else pd.Series(0.0, index=race_df.index)
        )
        row: dict[str, object] = {
            "race_id": str(race_id),
            "starter_count": starter_count,
            "n_horses": starter_count,
            "n_front_runners": float(front_prob.sum()),
            "sum_stalker_prob": float(stalk_prob.sum()),
            "sum_closer_prob": float(closer_prob.sum()),
        }
        for col in _RACE_LEVEL_SOURCE_COLUMNS:
            if col in race_df.columns and col not in row:
                raw = first.get(col)
                if col.endswith("_prob"):
                    continue
                row[col] = raw
        for col in RACE_META_FEATURE_COLUMNS:
            row.setdefault(col, 0.0)
        out[str(race_id)] = row
    return out


def _resolve_popularity_series(predictions: pd.DataFrame) -> pd.Series:
    """人気順 (1=最人気) を返す。欠損時は同一レース内 odds 順位で近似する."""
    if "popularity" in predictions.columns:
        pop = pd.to_numeric(predictions["popularity"], errors="coerce")
        if pop.notna().any():
            race_ids = predictions["race_id"].astype(str)
            fallback = (
                pd.to_numeric(predictions["odds"], errors="coerce")
                .groupby(race_ids)
                .rank(method="first", ascending=True)
            )
            return pop.fillna(fallback).clip(lower=1)
    odds = pd.to_numeric(predictions["odds"], errors="coerce")
    race_ids = predictions["race_id"].astype(str)
    return odds.groupby(race_ids).rank(method="first", ascending=True)


def compute_v0_2_doctrine_columns(
    predictions: pd.DataFrame,
    *,
    layer1_p: np.ndarray,
    odds_pre_race: np.ndarray,
    n_runners: pd.Series,
) -> dict[str, object]:
    """Vol.II Zone/signed KL 列を per-horse で計算する (Plan §5.5.2)."""
    base = predictions.copy()
    base["race_id"] = base["race_id"].astype(str)
    popularity = _resolve_popularity_series(base)
    n = len(base)
    rank_ratios = np.full(n, np.nan, dtype=np.float64)
    zone_labels = np.array(["C"] * n, dtype=object)
    implied_norm = np.full(n, np.nan, dtype=np.float64)
    skl_vals = np.full(n, 0.0, dtype=np.float64)
    mult_vals = np.full(n, 1.0, dtype=np.float64)

    race_ids = base["race_id"].astype(str)
    for race_id in race_ids.unique():
        mask = race_ids == race_id
        idx = np.where(mask.to_numpy())[0]
        n_horses = int(n_runners.iloc[idx[0]])
        race_odds = odds_pre_race[idx]
        valid_odds = race_odds[np.isfinite(race_odds) & (race_odds > 0.0)]
        for i in idx:
            pop_val = int(popularity.iloc[i])
            ratio, zone = resolve_rank_ratio(pop_val, n_horses)
            rank_ratios[i] = ratio
            zone_labels[i] = zone
            odds_i = float(odds_pre_race[i])
            if odds_i <= 0.0 or not np.isfinite(odds_i):
                continue
            others = [float(o) for o in valid_odds if float(o) != odds_i and float(o) > 0.0]
            p_impl = implied_probability(odds_i, others if others else None)
            implied_norm[i] = p_impl
            p_pred = float(layer1_p[i])
            skl = signed_kl(p_pred, p_impl)
            skl_vals[i] = skl
            mult_vals[i] = kl_zone_multiplier(zone, skl)
    return {
        RANK_RATIO_COLUMN: rank_ratios,
        ZONE_LABEL_COLUMN: zone_labels,
        IMPLIED_PROB_NORMALIZED_COLUMN: implied_norm,
        SIGNED_KL_COLUMN: skl_vals,
        KL_ZONE_MULTIPLIER_COLUMN: mult_vals,
    }


def attach_v0_2_doctrine_columns_to_decision_dataset(
    decision_df: pd.DataFrame,
    predictions: pd.DataFrame,
) -> pd.DataFrame:
    """Decision 行へ v0.2 doctrine 列を付与し列順を v0.2 に揃える."""
    if decision_df.empty:
        return decision_df.copy()
    layer1_p = pd.to_numeric(decision_df[LAYER1_PROB_PLACEHOLDER], errors="coerce").to_numpy(dtype=np.float64)
    odds_pre = pd.to_numeric(decision_df[PRE_RACE_ODDS_VALUE_COLUMN], errors="coerce").to_numpy(dtype=np.float64)
    n_runners = pd.to_numeric(decision_df[N_RUNNERS_COLUMN], errors="coerce").fillna(1).astype(int)
    doctrine_cols = compute_v0_2_doctrine_columns(
        predictions,
        layer1_p=layer1_p,
        odds_pre_race=odds_pre,
        n_runners=n_runners,
    )
    work = decision_df.copy()
    for col, values in doctrine_cols.items():
        work[col] = values
    ordered = decision_dataset_v0_2_column_order()
    return work[ordered].copy()


def join_race_meta_columns_to_decision_dataset(
    decision_df: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    race_features_by_race: dict[str, dict[str, object]] | None = None,
    model_dir: Path | None = None,
) -> pd.DataFrame:
    """Decision 行へ race-meta 列を race 単位 broadcast する (Plan §5.9 Phase 2)."""
    if decision_df.empty:
        return decision_df.copy()

    features_by_race = race_features_by_race or aggregate_race_features_from_predictions(predictions)
    race_meta_cols = decision_race_meta_column_names()
    base_cols = list(decision_df.columns)
    insert_at = base_cols.index(LABEL_REALIZED_PROFIT_UNITS)
    if RANK_RATIO_COLUMN in decision_df.columns:
        ordered = decision_dataset_v0_2_race_meta_column_order()
    else:
        ordered = [*base_cols[:insert_at], *race_meta_cols, *base_cols[insert_at:]]
    work = decision_df.reindex(columns=ordered)
    for col in race_meta_cols:
        work[col] = np.nan

    race_ids = work["race_id"].astype(str)
    for race_id in race_ids.unique():
        features = features_by_race.get(str(race_id), {"n_horses": 1})
        cols = flatten_race_meta_for_decision_row(features, model_dir=model_dir)
        mask = race_ids == str(race_id)
        for col, value in cols.items():
            work.loc[mask, col] = pd.to_numeric(value, errors="coerce")
    extra = [c for c in decision_df.columns if c not in ordered]
    return work[[*ordered, *extra]].copy()


def attach_pre_off_columns_to_decision_dataset(
    decision_df: pd.DataFrame,
    predictions: pd.DataFrame,
) -> pd.DataFrame:
    """Decision 行へ Pre-Off 列を付与し列順を v0.2+pre_off に揃える (Plan §5.11 / P8 Phase 8.D)."""
    if decision_df.empty:
        return decision_df.copy()
    pre_race = pd.to_numeric(decision_df[PRE_RACE_ODDS_VALUE_COLUMN], errors="coerce").to_numpy(dtype=np.float64)
    pre_off_cols = compute_pre_off_columns_from_predictions(predictions, pre_race_odds=pre_race)
    work = decision_df.copy()
    for col, values in pre_off_cols.items():
        work[col] = values
    if RANK_RATIO_COLUMN in work.columns:
        if PACE_CONTROLLER_STRENGTH_COLUMN in work.columns:
            ordered = decision_dataset_v0_2_race_meta_pre_off_column_order()
        else:
            ordered = decision_dataset_v0_2_pre_off_column_order()
    else:
        ordered = list(work.columns)
    extra = [c for c in work.columns if c not in ordered]
    return work[[*ordered, *extra]].copy()


def build_decision_dataset_from_predictions(
    predictions: pd.DataFrame,
    *,
    odds_snapshot_id: str = "predictions_csv_odds",
    pre_race_odds_snapshot: pd.DataFrame | None = None,
    snapshot_label: str = "t6",
    allow_predictions_odds_fallback: bool = True,
    stake_jpy: float = _DEFAULT_STAKE_JPY,
    include_v0_1_extras: bool = False,
    include_v0_2_extras: bool = False,
    include_race_meta: bool = False,
    include_pre_off_extras: bool = False,
    race_meta_model_dir: Path | None = None,
) -> pd.DataFrame:
    """``profitability_runner`` 互換の predictions から Decision v0 列を構築する.

    ``win_payout`` は 100 円あたり払戻(JRA 形式)とみなし、単勝 100 円の損益を
    ``realized_profit_units`` とする。

    ``pre_race_odds_snapshot`` 指定時: ``odds_snapshot`` 列を優先し、欠損は
    ``allow_predictions_odds_fallback`` が真なら ``predictions.odds`` で埋める。

    ``pre_race_odds_snapshot`` が未指定で ``db_pre_race_odds`` 列がある場合: 同梱列を発走前オッズ
    として扱い、タグは ``predictions_bundled_{db_odds_snapshot_key}`` (列が無いときは ``snapshot_label``).

    ``include_v0_1_extras=True`` のとき、v0.1 列 (``odds_layer1_backtest`` および
    ``log_odds_layer1_over_pre_race_db``) を同梱する。後者は ``log(predictions.odds) - log(odds_pre_race)``
    (両方とも正のとき) で、同値フォールバック行は 0.0 になる。

    ``include_v0_2_extras=True`` のとき v0.1 を含む v0.2 列 (Zone/signed KL) を付与する (Plan §5.5.2)。

    ``include_race_meta=True`` のとき、race-meta 列を race 単位で broadcast する (Plan §5.9 Phase 2)。

    ``include_pre_off_extras=True`` のとき Pre-Off 列 (``body_weight_today_z`` / ``odds_flow_signed``) を付与する。
    v0.2 列が前提 (``include_v0_2_extras`` を内包)。
    """
    if include_pre_off_extras:
        include_v0_2_extras = True
    if include_v0_2_extras:
        include_v0_1_extras = True
    base = _prepare_predictions_subset(predictions)
    tw = pd.to_numeric(base["target_win"], errors="coerce").fillna(0).astype(int).eq(1)
    wp = pd.to_numeric(base["win_payout"], errors="coerce")
    profit = np.where(tw.to_numpy(), (wp - stake_jpy).to_numpy(dtype=np.float64), -stake_jpy)
    roi = profit / float(stake_jpy)

    if pre_race_odds_snapshot is None and "db_pre_race_odds" in base.columns:
        n = len(base)
        dbv = pd.to_numeric(base["db_pre_race_odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        po = pd.to_numeric(base["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        has_db = np.isfinite(dbv) & (dbv > 0.0)
        if not allow_predictions_odds_fallback and np.any(~has_db):
            msg = "db_pre_race_odds の欠損/無効行がある (allow_predictions_odds_fallback=false)"
            raise ValueError(msg)
        if "db_odds_snapshot_key" in base.columns:
            keys_low = base["db_odds_snapshot_key"].astype(str).str.strip().str.lower()
            keys_arr = keys_low.to_numpy(dtype=object, copy=False)
        else:
            k = str(_validate_snapshot_key(snapshot_label))
            keys_arr = np.array([k] * n, dtype=object)
        if allow_predictions_odds_fallback:
            pre_race = np.where(has_db, dbv, po)
            tag_present = np.array(
                [f"predictions_bundled_{keys_arr[i]}" if has_db[i] else "predictions_odds_fallback" for i in range(n)],
                dtype=object,
            )
        else:
            pre_race = dbv
            tag_present = np.array(
                [f"predictions_bundled_{keys_arr[i]}" for i in range(n)],
                dtype=object,
            )
        pre_race = np.clip(pre_race, 1.0e-6, np.inf)
        tags = tag_present
        if "db_minutes_before_snapshot" in base.columns:
            mins_src = pd.to_numeric(base["db_minutes_before_snapshot"], errors="coerce").to_numpy(
                dtype=np.float64, copy=False
            )
            minutes_out = np.where(has_db, mins_src, np.nan).astype(np.float64)
        else:
            minutes_out = np.full(n, np.nan, dtype=np.float64)
    elif pre_race_odds_snapshot is None:
        pre_race = np.clip(
            pd.to_numeric(base["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False),
            1.0e-6,
            np.inf,
        )
        tags = np.array([odds_snapshot_id] * len(base), dtype=object)
        minutes_out = np.full(len(base), np.nan, dtype=np.float64)
    else:
        snap = pre_race_odds_snapshot.copy()
        snap["race_id"] = snap["race_id"].astype(str)
        snap["horse_number"] = pd.to_numeric(snap["horse_number"], errors="coerce").astype("Int64")
        snap = snap.dropna(subset=["horse_number"]).copy()
        snap["horse_number"] = snap["horse_number"].astype(int)
        if "odds_snapshot" not in snap.columns:
            msg = "pre_race_odds_snapshot に odds_snapshot 列が必要"
            raise ValueError(msg)
        snap["odds_snapshot"] = pd.to_numeric(snap["odds_snapshot"], errors="coerce")
        snap_cols: list[str] = ["race_id", "horse_number", "odds_snapshot"]
        if "minutes_before_snapshot" in snap.columns:
            snap_cols.append("minutes_before_snapshot")
        merged = base.merge(
            snap[snap_cols],
            on=["race_id", "horse_number"],
            how="left",
        )
        so = pd.to_numeric(merged["odds_snapshot"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        po = pd.to_numeric(merged["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        has_snap = np.isfinite(so) & (so > 0.0)
        if not allow_predictions_odds_fallback and np.any(~has_snap):
            msg = "スナップショット欠損行がある (allow_predictions_odds_fallback=false)"
            raise ValueError(msg)
        if allow_predictions_odds_fallback:
            pre_race = np.where(has_snap, so, po)
            tags = np.where(has_snap, f"snapshot_{snapshot_label}", "predictions_odds_fallback").astype(object)
        else:
            pre_race = so
            tags = np.full(len(merged), f"snapshot_{snapshot_label}", dtype=object)
        pre_race = np.clip(pre_race, 1.0e-6, np.inf)
        if "minutes_before_snapshot" in merged.columns:
            mins_src = pd.to_numeric(merged["minutes_before_snapshot"], errors="coerce").to_numpy(
                dtype=np.float64, copy=False
            )
        else:
            mins_src = np.full(len(merged), np.nan, dtype=np.float64)
        minutes_out = np.where(has_snap, mins_src, np.nan).astype(np.float64)

    layer1_p = pd.to_numeric(base["pred_proba"], errors="coerce").clip(0.0, 1.0).to_numpy(dtype=np.float64)
    odds_f = pre_race.astype(np.float64)

    implied_prob = np.where(odds_f > 0.0, 1.0 / odds_f, np.nan)
    confidence_gap = layer1_p - np.nan_to_num(implied_prob, nan=0.0)
    ev = layer1_p * odds_f - 1.0

    race_ids_str = base["race_id"].astype(str)
    n_runners_map = race_ids_str.groupby(race_ids_str).transform("count")

    rows: dict[str, object] = {
        "race_id": race_ids_str,
        "horse_number": base["horse_number"].astype(int),
        LAYER1_PROB_PLACEHOLDER: layer1_p,
        PRE_RACE_ODDS_VALUE_COLUMN: odds_f,
        PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN: tags,
        MINUTES_BEFORE_SNAPSHOT_COLUMN: minutes_out,
        IMPLIED_PROB_PRE_RACE_COLUMN: implied_prob,
        CONFIDENCE_GAP_COLUMN: confidence_gap,
        EXPECTED_VALUE_COLUMN: ev,
        N_RUNNERS_COLUMN: n_runners_map.astype(int),
        LABEL_REALIZED_PROFIT_UNITS: profit.astype(np.float64),
        LABEL_REALIZED_ROI: roi.astype(np.float64),
    }
    if include_v0_1_extras:
        o1 = pd.to_numeric(base["odds"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        valid = np.isfinite(o1) & (o1 > 0) & np.isfinite(odds_f) & (odds_f > 0.0)
        log_ratio = np.full(len(base), np.nan, dtype=np.float64)
        log_ratio[valid] = np.log(o1[valid]) - np.log(odds_f[valid])
        rows[ODDS_LAYER1_BACKTEST_COLUMN] = o1
        rows[LOG_ODDS_LAYER1_OVER_PRE_RACE_COLUMN] = log_ratio
        ordered = decision_dataset_v0_1_column_order()
    else:
        ordered = decision_dataset_v0_column_order()
    out = pd.DataFrame(rows)
    out = out[ordered].copy()
    if include_v0_2_extras:
        out = attach_v0_2_doctrine_columns_to_decision_dataset(out, predictions)
    if include_race_meta:
        resolved_model_dir = race_meta_model_dir or DEFAULT_RACE_META_MODEL_DIR
        out = join_race_meta_columns_to_decision_dataset(
            out,
            predictions,
            model_dir=resolved_model_dir,
        )
    if include_pre_off_extras:
        out = attach_pre_off_columns_to_decision_dataset(out, predictions)
    return out
