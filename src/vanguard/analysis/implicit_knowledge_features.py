"""暗黙知特徴量 (Plan §5.8 P8)."""

from __future__ import annotations

import numpy as np
import pandas as pd

BODY_WEIGHT_Z_3RUNS_COLUMN = "body_weight_z_3runs"

_VALID_BODY_WEIGHT_MIN = 1.0
_VALID_BODY_WEIGHT_MAX = 998.0
_MIN_PREV_RUNS_FOR_Z = 1


def _valid_body_weight(series: pd.Series) -> pd.Series:
    """計測済み馬体重のみを残す (999 は未計測)."""
    bw = pd.to_numeric(series, errors="coerce")
    return bw.where((bw >= _VALID_BODY_WEIGHT_MIN) & (bw <= _VALID_BODY_WEIGHT_MAX))


def build_body_weight_z_3runs_stats(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直近3走の馬体重平均・標準偏差を (horse_cd, target_race_date) 単位で構築する.

    Args:
        all_prev: ``_load_all_previous_races`` の戻り値 (``prev_rank`` 列を含む)。

    Returns:
        結合キー ``horse_cd``, ``target_race_date`` と統計列を持つ DataFrame。
    """
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(
        columns=[
            *keys,
            "body_weight_mean_3runs",
            "body_weight_std_3runs",
            "body_weight_prev_n",
        ]
    )
    if all_prev.empty or "prev_body_weight" not in all_prev.columns:
        return empty

    work = all_prev.loc[all_prev["prev_rank"] <= 3].copy()
    if work.empty:
        return empty

    work["prev_body_weight_valid"] = _valid_body_weight(work["prev_body_weight"])
    rows: list[dict[str, object]] = []
    for (horse_cd, target_date), grp in work.groupby(keys, sort=False):
        weights = grp["prev_body_weight_valid"].dropna()
        n_prev = len(weights)
        if n_prev < _MIN_PREV_RUNS_FOR_Z:
            rows.append(
                {
                    "horse_cd": horse_cd,
                    "target_race_date": target_date,
                    "body_weight_mean_3runs": np.nan,
                    "body_weight_std_3runs": np.nan,
                    "body_weight_prev_n": n_prev,
                }
            )
            continue
        mean_val = float(weights.mean())
        std_val = float(weights.std(ddof=0)) if n_prev >= 2 else 0.0
        rows.append(
            {
                "horse_cd": horse_cd,
                "target_race_date": target_date,
                "body_weight_mean_3runs": mean_val,
                "body_weight_std_3runs": std_val,
                "body_weight_prev_n": n_prev,
            }
        )
    return pd.DataFrame(rows) if rows else empty


def merge_body_weight_z_3runs(df: pd.DataFrame, stats: pd.DataFrame) -> pd.DataFrame:
    """メイン DataFrame に ``body_weight_z_3runs`` を left join する."""
    merged = df.copy()
    if stats.empty or "body_weight" not in merged.columns:
        merged[BODY_WEIGHT_Z_3RUNS_COLUMN] = np.nan
        return merged

    join_stats = stats[["horse_cd", "target_race_date", "body_weight_mean_3runs", "body_weight_std_3runs"]]
    merged = merged.merge(
        join_stats,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")

    current = _valid_body_weight(merged["body_weight"])
    mean_3 = pd.to_numeric(merged["body_weight_mean_3runs"], errors="coerce")
    std_3 = pd.to_numeric(merged["body_weight_std_3runs"], errors="coerce").fillna(0.0)
    denom = std_3.where(std_3 > 1e-6, 1.0)
    z = (current - mean_3) / denom
    z = z.where(current.notna() & mean_3.notna())
    merged[BODY_WEIGHT_Z_3RUNS_COLUMN] = z
    merged = merged.drop(
        columns=["body_weight_mean_3runs", "body_weight_std_3runs"],
        errors="ignore",
    )
    return merged
