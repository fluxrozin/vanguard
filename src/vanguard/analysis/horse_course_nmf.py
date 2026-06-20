"""競走馬xコース複勝率行列の NMF コース適性特徴量生成.

AlphaImpact 型の NMF 潜在因子から、馬と当該コースの内積適性スコアを算出する。
発走前時点(当該レース成績を含まない)の as-of スナップショットのみを特徴に使う。
"""

from __future__ import annotations

import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

import numpy as np
import pandas as pd
import structlog
from sklearn.decomposition import NMF
from sklearn.exceptions import ConvergenceWarning

from vanguard.analysis.horse_pagerank import filter_finishes_before
from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()

COURSE_HISTORY_COLUMNS: tuple[str, ...] = (
    "race_id",
    "race_date",
    "horse_cd",
    "course_cd",
    "track_cd",
    "distance",
    "post_final_position",
)

DEFAULT_N_COMPONENTS = 5
DEFAULT_SMOOTH_ALPHA = 1.0
DEFAULT_SMOOTH_BETA = 2.0
DEFAULT_MIN_COURSE_STARTS = 30
DEFAULT_MIN_HORSE_STARTS = 3
DEFAULT_NMF_MAX_ITER = 400
DEFAULT_NMF_TOL = 1e-4
DEFAULT_RANDOM_STATE = 42

TURF_FLAT_TRACK_CD_MIN = 10
TURF_FLAT_TRACK_CD_MAX = 22

HORSE_NMF_COURSE_APTITUDE_COLUMN = "horse_nmf_course_aptitude"
HORSE_NMF_FEATURE_COLUMNS: tuple[str, ...] = (HORSE_NMF_COURSE_APTITUDE_COLUMN,)


@dataclass(frozen=True)
class NmfSnapshot:
    """1 時点の NMF 分解結果."""

    horse_index: dict[str, int]
    course_index: dict[str, int]
    w_matrix: np.ndarray
    h_matrix: np.ndarray
    global_mean: float

    def aptitude(self, horse_cd: str, course_key: str) -> float:
        """馬 h · コース c の NMF 内積適性."""
        hi = self.horse_index.get(horse_cd)
        ci = self.course_index.get(course_key)
        if hi is None or ci is None:
            return self.global_mean
        return float(self.w_matrix[hi] @ self.h_matrix[ci])


def _validate_course_history(df: pd.DataFrame) -> None:
    missing = [col for col in COURSE_HISTORY_COLUMNS if col not in df.columns]
    if missing:
        msg = f"course history に必須列が無い: {missing}"
        raise ValueError(msg)


def build_course_key(course_cd: object, track_cd: object, distance: object) -> str:
    """NMF 列 ID を `(course_cd, track_cd, distance)` から生成する."""
    dist = int(pd.to_numeric(distance, errors="raise"))
    return f"{course_cd}_{track_cd}_{dist}"


def is_turf_flat_track(track_cd: object) -> bool:
    """平地芝系 track_cd (10-22) かどうか."""
    try:
        code = int(str(track_cd).strip())
    except ValueError:
        return False
    return TURF_FLAT_TRACK_CD_MIN <= code <= TURF_FLAT_TRACK_CD_MAX


def filter_turf_flat_history(df: pd.DataFrame, *, track_cd_col: str = "track_cd") -> pd.DataFrame:
    """平地芝系レース行のみ残す."""
    mask = df[track_cd_col].map(is_turf_flat_track)
    return df.loc[mask].copy()


def smooth_show_rate(shows: int, starts: int, *, alpha: float, beta: float) -> float:
    """ベイズ平滑化した複勝率."""
    if starts <= 0:
        return alpha / (alpha + beta)
    return (shows + alpha) / (starts + alpha + beta)


def aggregate_horse_course_show_rates(
    finishes: pd.DataFrame,
    *,
    horse_cd_col: str = "horse_cd",
    course_cd_col: str = "course_cd",
    track_cd_col: str = "track_cd",
    distance_col: str = "distance",
    position_col: str = "post_final_position",
    alpha: float = DEFAULT_SMOOTH_ALPHA,
    beta: float = DEFAULT_SMOOTH_BETA,
) -> pd.DataFrame:
    """馬xコースキーごとの複勝率(平滑化)を集計する."""
    work = finishes.copy()
    work["course_key"] = [
        build_course_key(c, t, d)
        for c, t, d in zip(
            work[course_cd_col],
            work[track_cd_col],
            work[distance_col],
            strict=True,
        )
    ]
    positions = pd.to_numeric(work[position_col], errors="coerce")
    work["_show"] = (positions > 0) & (positions <= 3)
    grouped = work.groupby([horse_cd_col, "course_key"], observed=True).agg(
        starts=(position_col, "count"),
        shows=("_show", "sum"),
    )
    grouped = grouped.reset_index()
    grouped["show_rate_smooth"] = grouped.apply(
        lambda row: smooth_show_rate(int(row["shows"]), int(row["starts"]), alpha=alpha, beta=beta),
        axis=1,
    )
    return grouped


def _course_total_starts(stats: pd.DataFrame) -> pd.Series:
    return stats.groupby("course_key", observed=True)["starts"].sum()


def build_nmf_snapshot(
    finishes: pd.DataFrame,
    as_of_date: date | pd.Timestamp | str,
    *,
    race_date_col: str = "race_date",
    n_components: int = DEFAULT_N_COMPONENTS,
    alpha: float = DEFAULT_SMOOTH_ALPHA,
    beta: float = DEFAULT_SMOOTH_BETA,
    min_course_starts: int = DEFAULT_MIN_COURSE_STARTS,
    min_horse_starts: int = DEFAULT_MIN_HORSE_STARTS,
    max_iter: int = DEFAULT_NMF_MAX_ITER,
    tol: float = DEFAULT_NMF_TOL,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> NmfSnapshot:
    """as_of_date より前の成績のみで NMF スナップショットを構築する."""
    _validate_course_history(finishes)
    hist = filter_finishes_before(finishes, as_of_date, race_date_col=race_date_col)
    hist = filter_turf_flat_history(hist)
    prior_mean = alpha / (alpha + beta)
    empty = NmfSnapshot({}, {}, np.empty((0, n_components)), np.empty((0, n_components)), prior_mean)
    if hist.empty:
        return empty

    stats = aggregate_horse_course_show_rates(hist, alpha=alpha, beta=beta)
    if stats.empty:
        return empty

    global_mean = float(stats["show_rate_smooth"].mean())
    course_totals = _course_total_starts(stats)
    valid_courses = course_totals[course_totals >= min_course_starts].index.tolist()
    if not valid_courses:
        return NmfSnapshot({}, {}, np.empty((0, n_components)), np.empty((0, n_components)), global_mean)

    stats = stats[stats["course_key"].isin(valid_courses)].copy()
    horse_totals = stats.groupby("horse_cd", observed=True)["starts"].sum()
    valid_horses = horse_totals[horse_totals >= min_horse_starts].index.astype(str).tolist()
    if not valid_horses:
        return NmfSnapshot({}, {}, np.empty((0, n_components)), np.empty((0, n_components)), global_mean)

    horse_index = {horse: idx for idx, horse in enumerate(sorted(valid_horses))}
    course_index = {course: idx for idx, course in enumerate(sorted(valid_courses))}
    matrix = np.full((len(valid_horses), len(valid_courses)), global_mean, dtype=np.float64)
    for horse_cd_val, course_key_val, rate in zip(
        stats["horse_cd"].astype(str),
        stats["course_key"].astype(str),
        stats["show_rate_smooth"].astype(float),
        strict=True,
    ):
        if horse_cd_val not in horse_index or course_key_val not in course_index:
            continue
        matrix[horse_index[horse_cd_val], course_index[course_key_val]] = rate

    n_comp = min(n_components, matrix.shape[0], matrix.shape[1])
    if n_comp < 1:
        return NmfSnapshot(horse_index, course_index, np.empty((0, 0)), np.empty((0, 0)), global_mean)

    model = NMF(
        n_components=n_comp,
        init="nndsvda",
        max_iter=max_iter,
        tol=tol,
        random_state=random_state,
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        w_matrix = model.fit_transform(matrix)
    h_matrix = model.components_.T
    return NmfSnapshot(
        horse_index=horse_index,
        course_index=course_index,
        w_matrix=w_matrix,
        h_matrix=h_matrix,
        global_mean=global_mean,
    )


def month_start_on_or_before(value: pd.Timestamp) -> pd.Timestamp:
    """value が属する月の 1 日 00:00 を返す."""
    ts = as_normalized_timestamp(value)
    return ts.replace(day=1)


def unique_month_starts(dates: pd.Series) -> list[pd.Timestamp]:
    """日付系列からユニークな月初リスト(昇順)を返す."""
    normalized = pd.to_datetime(dates, errors="coerce").dt.normalize()
    month_starts = {month_start_on_or_before(ts) for ts in normalized if not pd.isna(ts)}
    return sorted(month_starts)


def latest_month_start_on_or_before(value: pd.Timestamp, month_starts: Sequence[pd.Timestamp]) -> pd.Timestamp | None:
    """value 以前で最新の月初を返す."""
    ts = as_normalized_timestamp(value)
    candidates = [m for m in month_starts if m <= ts]
    return candidates[-1] if candidates else None


def attach_horse_nmf_features(
    df: pd.DataFrame,
    history_df: pd.DataFrame,
    *,
    race_date_col: str = "race_date",
    horse_cd_col: str = "horse_cd",
    course_cd_col: str = "course_cd",
    track_cd_col: str = "track_cd",
    distance_col: str = "distance",
    aptitude_col: str = HORSE_NMF_COURSE_APTITUDE_COLUMN,
    n_components: int = DEFAULT_N_COMPONENTS,
    alpha: float = DEFAULT_SMOOTH_ALPHA,
    beta: float = DEFAULT_SMOOTH_BETA,
    min_course_starts: int = DEFAULT_MIN_COURSE_STARTS,
    min_horse_starts: int = DEFAULT_MIN_HORSE_STARTS,
    max_iter: int = DEFAULT_NMF_MAX_ITER,
    tol: float = DEFAULT_NMF_TOL,
    random_state: int = DEFAULT_RANDOM_STATE,
) -> pd.DataFrame:
    """各行に as-of NMF コース適性(内積)を付与する.

    月次 as-of (T-3): 各行の race_date 以前の最新月初 snap を使う。
    """
    required = [horse_cd_col, race_date_col, course_cd_col, track_cd_col, distance_col]
    missing = [col for col in required if col not in df.columns]
    if missing:
        msg = f"df に必須列が無い: {missing}"
        raise ValueError(msg)
    _validate_course_history(history_df)

    out = df.copy()
    all_dates = pd.concat(
        [
            pd.to_datetime(out[race_date_col], errors="coerce"),
            pd.to_datetime(history_df[race_date_col], errors="coerce"),
        ],
        ignore_index=True,
    )
    month_starts = unique_month_starts(all_dates)
    snapshot_by_month: dict[pd.Timestamp, NmfSnapshot] = {}
    for month_start in month_starts:
        snapshot_by_month[month_start] = build_nmf_snapshot(
            history_df,
            month_start,
            race_date_col=race_date_col,
            n_components=n_components,
            alpha=alpha,
            beta=beta,
            min_course_starts=min_course_starts,
            min_horse_starts=min_horse_starts,
            max_iter=max_iter,
            tol=tol,
            random_state=random_state,
        )

    aptitudes: list[float] = []
    row_dates = pd.to_datetime(out[race_date_col], errors="coerce").dt.normalize()
    course_keys = [
        build_course_key(c, t, d)
        for c, t, d in zip(
            out[course_cd_col],
            out[track_cd_col],
            out[distance_col],
            strict=True,
        )
    ]
    prior_mean = alpha / (alpha + beta)
    for row_date, horse_cd, course_key in zip(row_dates, out[horse_cd_col].astype(str), course_keys, strict=True):
        snap_key = latest_month_start_on_or_before(row_date, month_starts) if not pd.isna(row_date) else None
        snap = snapshot_by_month.get(snap_key) if snap_key is not None else None
        if snap is None:
            aptitudes.append(prior_mean)
            continue
        aptitudes.append(snap.aptitude(horse_cd, course_key))

    out[aptitude_col] = aptitudes
    logger.info(
        "NMF コース適性特徴を付与",
        n_rows=len(out),
        n_month_snapshots=len(snapshot_by_month),
        n_components=n_components,
    )
    return out


def nmf_snapshot_to_dict(snapshot: NmfSnapshot) -> dict[str, Any]:
    """スナップショットを JSON 化可能 dict に変換する(テスト・artifact 用)."""
    return {
        "global_mean": snapshot.global_mean,
        "n_horses": len(snapshot.horse_index),
        "n_courses": len(snapshot.course_index),
        "n_components": int(snapshot.w_matrix.shape[1]) if snapshot.w_matrix.size else 0,
    }
