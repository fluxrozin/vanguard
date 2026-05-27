"""race-meta 学習用ラベル算出 (Vol.II §06 / Plan §5.9).

事後ラベル (pace_index / track_bias) は学習・OOF 評価専用であり、
推論時の ``predict_race_meta`` 入力には含めない。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.race_meta import PACE_SCENARIO_LABELS

PACE_INDEX_SUPER_HIGH = 1.20
PACE_INDEX_HIGH = 1.05
PACE_INDEX_MIDDLE_LOW = 0.95
PACE_INDEX_SLOW = 0.80


def classify_pace_scenario(pace_index: float) -> str | None:
    """pace_index から 5 値シナリオラベルを返す (Vol.II §06 閾値)."""
    if not np.isfinite(pace_index):
        return None
    if pace_index > PACE_INDEX_SUPER_HIGH:
        return "SUPER_HIGH"
    if pace_index > PACE_INDEX_HIGH:
        return "HIGH"
    if pace_index >= PACE_INDEX_MIDDLE_LOW:
        return "MIDDLE"
    if pace_index >= PACE_INDEX_SLOW:
        return "SLOW"
    return "SUPER_SLOW"


def compute_race_pace_index(
    race_df: pd.DataFrame,
    *,
    par_time_by_key: dict[tuple[int, int], float] | None = None,
) -> float:
    """1 レース分の pace_index を事後データから算出する.

    ``pace_index = par_time / winner_time`` を基本とし、3 コーナー先行馬の
    上がり比率で早期ペース圧を補正する (>1 がハイペース方向)。
    """
    if race_df.empty:
        return float("nan")

    winners = race_df.loc[pd.to_numeric(race_df["post_final_position"], errors="coerce") == 1]
    if winners.empty:
        return float("nan")

    winner = winners.iloc[0]
    winner_time = pd.to_numeric(winner.get("post_time_sec"), errors="coerce")
    if not np.isfinite(winner_time) or winner_time <= 0:
        return float("nan")

    distance = int(pd.to_numeric(race_df["distance"].iloc[0], errors="coerce"))
    track_type = int(pd.to_numeric(race_df["track_type"].iloc[0], errors="coerce"))
    key = (distance, track_type)

    par_time = float("nan")
    if par_time_by_key is not None:
        par_time = par_time_by_key.get(key, float("nan"))
    if not np.isfinite(par_time):
        par_time = winner_time

    base_index = par_time / winner_time

    pos_3c = pd.to_numeric(race_df.get("post_position_3c"), errors="coerce")
    last_3f = pd.to_numeric(race_df.get("post_last_3f_time"), errors="coerce")
    front_mask = pos_3c <= 3
    if front_mask.any() and last_3f.notna().any():
        front_mean = float(last_3f.loc[front_mask].mean())
        winner_last3f = pd.to_numeric(winner.get("post_last_3f_time"), errors="coerce")
        if np.isfinite(front_mean) and np.isfinite(winner_last3f) and winner_last3f > 0:
            pressure = front_mean / winner_last3f
            return float(base_index * pressure)

    return float(base_index)


def build_par_time_lookup(horse_df: pd.DataFrame) -> dict[tuple[int, int], float]:
    """(distance, track_type) ごとの勝ち時計中央値を返す."""
    work = horse_df.copy()
    work["post_time_sec"] = pd.to_numeric(work["post_time_sec"], errors="coerce")
    work["distance"] = pd.to_numeric(work["distance"], errors="coerce")
    work["track_type"] = pd.to_numeric(work["track_type"], errors="coerce")
    winners = work.loc[pd.to_numeric(work["post_final_position"], errors="coerce") == 1].copy()
    winners = winners.dropna(subset=["post_time_sec", "distance", "track_type"])
    if winners.empty:
        return {}

    lookup: dict[tuple[int, int], float] = {}
    grouped = winners.groupby(["distance", "track_type"], dropna=True)["post_time_sec"]
    for key, series in grouped:
        dist, track = key
        lookup[(int(dist), int(track))] = float(series.median())
    return lookup


def compute_track_bias_inner_outer(race_df: pd.DataFrame) -> float:
    """内外バイアス (負: 内枠有利)."""
    if race_df.empty:
        return float("nan")

    bracket = pd.to_numeric(race_df["bracket_number"], errors="coerce")
    finish = pd.to_numeric(race_df["post_final_position"], errors="coerce")
    valid = bracket.notna() & finish.notna()
    if not valid.any():
        return float("nan")

    bracket_v = bracket.loc[valid]
    finish_v = finish.loc[valid]
    mid = float(bracket_v.median())
    inner = finish_v.loc[bracket_v <= mid]
    outer = finish_v.loc[bracket_v > mid]
    if inner.empty or outer.empty:
        return float("nan")

    n_horses = max(len(race_df), 1)
    return float((outer.mean() - inner.mean()) / n_horses)


def compute_track_bias_front_back(race_df: pd.DataFrame) -> float:
    """前後バイアス (正: 前有利)."""
    if race_df.empty:
        return float("nan")

    pos_3c = pd.to_numeric(race_df.get("post_position_3c"), errors="coerce")
    finish = pd.to_numeric(race_df["post_final_position"], errors="coerce")
    valid = pos_3c.notna() & finish.notna()
    if not valid.any():
        return float("nan")

    pos_v = pos_3c.loc[valid]
    finish_v = finish.loc[valid]
    n_horses = max(len(race_df), 1)
    front_cut = max(3, n_horses // 3)
    back_cut = max(front_cut + 1, (2 * n_horses) // 3)

    front = finish_v.loc[pos_v <= front_cut]
    back = finish_v.loc[pos_v >= back_cut]
    if front.empty or back.empty:
        return float("nan")

    return float((back.mean() - front.mean()) / n_horses)


def pace_scenario_to_index(label: str) -> int:
    """5 値ラベルを LightGBM 用整数ラベルに変換する."""
    try:
        return PACE_SCENARIO_LABELS.index(label)
    except ValueError as exc:
        msg = f"未知の pace_scenario: {label!r}"
        raise ValueError(msg) from exc


def multiclass_brier_score(y_true: np.ndarray, y_prob: np.ndarray, *, n_classes: int) -> float:
    """多クラス Brier スコア (one-hot 真値 vs 予測確率)."""
    if y_true.size == 0:
        return float("nan")
    one_hot = np.zeros((y_true.size, n_classes), dtype=float)
    one_hot[np.arange(y_true.size), y_true.astype(int)] = 1.0
    return float(np.mean(np.sum((y_prob - one_hot) ** 2, axis=1)))
