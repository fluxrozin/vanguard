"""Decision 学習用データセットの組み立て (`predictions.csv` 起点).

`pre_race_odds_snapshot` を渡した場合は ``load_odds_snapshot`` 相当の列
(``race_id``, ``horse_number``, ``odds_snapshot``、任意で ``minutes_before_snapshot``) を左結合し、
``odds_pre_race`` に採用する。欠損は任意で ``predictions.odds`` にフォールバックする。
スナップ由来の分は ``minutes_before_snapshot`` に入り、未結合・フォールバック行は NaN。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.data_loader import load_odds_snapshot
from vanguard.analysis.decision_contract import (
    CONFIDENCE_GAP_COLUMN,
    EXPECTED_VALUE_COLUMN,
    IMPLIED_PROB_PRE_RACE_COLUMN,
    LABEL_REALIZED_PROFIT_UNITS,
    LABEL_REALIZED_ROI,
    LAYER1_PROB_PLACEHOLDER,
    MINUTES_BEFORE_SNAPSHOT_COLUMN,
    N_RUNNERS_COLUMN,
    PRE_RACE_ODDS_SNAPSHOT_TAG_COLUMN,
    PRE_RACE_ODDS_VALUE_COLUMN,
    decision_dataset_v0_column_order,
)

_DEFAULT_STAKE_JPY = 100.0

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


def build_decision_dataset_from_predictions(
    predictions: pd.DataFrame,
    *,
    odds_snapshot_id: str = "predictions_csv_odds",
    pre_race_odds_snapshot: pd.DataFrame | None = None,
    snapshot_label: str = "t6",
    allow_predictions_odds_fallback: bool = True,
    stake_jpy: float = _DEFAULT_STAKE_JPY,
) -> pd.DataFrame:
    """``profitability_runner`` 互換の predictions から Decision v0 列を構築する.

    ``win_payout`` は 100 円あたり払戻(JRA 形式)とみなし、単勝 100 円の損益を
    ``realized_profit_units`` とする。

    ``pre_race_odds_snapshot`` 指定時: ``odds_snapshot`` 列を優先し、欠損は
    ``allow_predictions_odds_fallback`` が真なら ``predictions.odds`` で埋める。
    """
    base = _prepare_predictions_subset(predictions)
    tw = pd.to_numeric(base["target_win"], errors="coerce").fillna(0).astype(int).eq(1)
    wp = pd.to_numeric(base["win_payout"], errors="coerce")
    profit = np.where(tw.to_numpy(), (wp - stake_jpy).to_numpy(dtype=np.float64), -stake_jpy)
    roi = profit / float(stake_jpy)

    if pre_race_odds_snapshot is None:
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

    out = pd.DataFrame(
        {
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
    )
    ordered = decision_dataset_v0_column_order()
    return out[ordered].copy()
