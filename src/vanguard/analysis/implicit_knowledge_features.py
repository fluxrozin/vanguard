"""暗黙知特徴量 (Plan §5.8 P8)."""

from __future__ import annotations

import numpy as np
import pandas as pd

BODY_WEIGHT_Z_3RUNS_COLUMN = "body_weight_z_3runs"
JOCKEY_CHANGE_DIRECTION_COLUMN = "jockey_change_direction"
DISTANCE_CHANGE_SIGNED_COLUMN = "distance_change_signed"
STYLE_CONSISTENCY_COLUMN = "style_consistency"
REST_PATTERN_COLUMN = "rest_pattern"
PREV_TIME_DELTA_COLUMN = "prev_time_delta"
FORM_PEAK_INDEX_COLUMN = "form_peak_index"

_RUNNING_STYLE_ORD: dict[str, float] = {"1": 1.0, "2": 2.0, "3": 3.0, "4": 4.0}
_STYLE_CONSISTENCY_STD_SCALE = 1.5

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


def build_jockey_win_rate_lookup(df: pd.DataFrame) -> pd.DataFrame:
    """(race_date, jockey_cd) → jockey_year_win_rate の lookup を構築する."""
    keys = ["race_date", "jockey_cd"]
    empty = pd.DataFrame(columns=[*keys, "jockey_year_win_rate"])
    if df.empty or "jockey_cd" not in df.columns or "jockey_year_win_rate" not in df.columns:
        return empty
    work = df.loc[:, [*keys, "jockey_year_win_rate"]].copy()
    work["jockey_cd"] = work["jockey_cd"].astype(str)
    work["race_date"] = work["race_date"].astype(str)
    work["jockey_year_win_rate"] = pd.to_numeric(work["jockey_year_win_rate"], errors="coerce")
    return work.drop_duplicates(subset=keys, keep="first")


def build_prev_jockey_frame(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直前走 (prev_rank=1) の騎手コードを (horse_cd, target_race_date) 単位で返す."""
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(columns=[*keys, "prev_jockey_cd"])
    if all_prev.empty or "prev_jockey_cd" not in all_prev.columns:
        return empty
    work = all_prev.loc[all_prev["prev_rank"] == 1, [*keys, "prev_jockey_cd"]].copy()
    if work.empty:
        return empty
    work["prev_jockey_cd"] = work["prev_jockey_cd"].astype(str)
    return work.drop_duplicates(subset=keys, keep="first")


def merge_jockey_change_direction(
    df: pd.DataFrame,
    jockey_lookup: pd.DataFrame,
    *,
    prev_jockey: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """メイン DataFrame に ``jockey_change_direction`` を left join する.

    同一騎手=0、上位騎手=正、下位騎手=負 (現走 - 前走の jockey_year_win_rate 差)。
    ``load_previous_race_features`` 済みの ``prev_jockey_cd`` 列を優先利用する。
    """
    merged = df.copy()
    if "jockey_cd" not in merged.columns or "jockey_year_win_rate" not in merged.columns:
        merged[JOCKEY_CHANGE_DIRECTION_COLUMN] = np.nan
        return merged

    merged["jockey_cd"] = merged["jockey_cd"].astype(str)
    current_rate = pd.to_numeric(merged["jockey_year_win_rate"], errors="coerce")

    if "prev_jockey_cd" not in merged.columns:
        if prev_jockey is None or prev_jockey.empty:
            merged[JOCKEY_CHANGE_DIRECTION_COLUMN] = np.nan
            return merged
        merged = merged.merge(
            prev_jockey,
            left_on=["horse_cd", "race_date"],
            right_on=["horse_cd", "target_race_date"],
            how="left",
        )
        merged = merged.drop(columns=["target_race_date"], errors="ignore")

    if "prev_jockey_cd" not in merged.columns:
        merged[JOCKEY_CHANGE_DIRECTION_COLUMN] = np.nan
        return merged

    prev_cd = merged["prev_jockey_cd"].astype(str).where(merged["prev_jockey_cd"].notna(), "")
    same_jockey = (merged["jockey_cd"] == prev_cd) & prev_cd.ne("")

    if jockey_lookup.empty:
        merged[JOCKEY_CHANGE_DIRECTION_COLUMN] = np.where(same_jockey, 0.0, np.nan)
        return merged

    lookup = jockey_lookup.copy()
    lookup["jockey_cd"] = lookup["jockey_cd"].astype(str)
    lookup["race_date"] = lookup["race_date"].astype(str)
    lookup = lookup.rename(
        columns={
            "jockey_year_win_rate": "prev_jockey_year_win_rate",
            "race_date": "lookup_race_date",
            "jockey_cd": "lookup_jockey_cd",
        }
    )
    merged["race_date_str"] = merged["race_date"].astype(str)
    merged = merged.merge(
        lookup,
        left_on=["race_date_str", "prev_jockey_cd"],
        right_on=["lookup_race_date", "lookup_jockey_cd"],
        how="left",
    )
    prev_rate = pd.to_numeric(merged["prev_jockey_year_win_rate"], errors="coerce")
    direction = np.where(same_jockey, 0.0, current_rate - prev_rate)
    merged[JOCKEY_CHANGE_DIRECTION_COLUMN] = direction
    merged = merged.drop(
        columns=["race_date_str", "lookup_race_date", "lookup_jockey_cd", "prev_jockey_year_win_rate"],
        errors="ignore",
    )
    return merged


def build_prev_distance_frame(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直前走 (prev_rank=1) の距離を (horse_cd, target_race_date) 単位で返す."""
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(columns=[*keys, "prev_race_distance"])
    if all_prev.empty or "prev_distance" not in all_prev.columns:
        return empty
    work = all_prev.loc[all_prev["prev_rank"] == 1, [*keys, "prev_distance"]].copy()
    if work.empty:
        return empty
    work["prev_race_distance"] = pd.to_numeric(work["prev_distance"], errors="coerce")
    return work.drop(columns=["prev_distance"]).drop_duplicates(subset=keys, keep="first")


def merge_distance_change_signed(
    df: pd.DataFrame,
    prev_distance: pd.DataFrame,
) -> pd.DataFrame:
    """メイン DataFrame に ``distance_change_signed`` を left join する (正=距離延長)."""
    merged = df.copy()
    if prev_distance.empty or "distance" not in merged.columns:
        merged[DISTANCE_CHANGE_SIGNED_COLUMN] = np.nan
        return merged

    join_df = prev_distance[["horse_cd", "target_race_date", "prev_race_distance"]]
    merged = merged.merge(
        join_df,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")
    current = pd.to_numeric(merged["distance"], errors="coerce")
    prev_dist = pd.to_numeric(merged["prev_race_distance"], errors="coerce")
    delta = current - prev_dist
    delta = delta.where(current.notna() & prev_dist.notna())
    merged[DISTANCE_CHANGE_SIGNED_COLUMN] = delta
    merged = merged.drop(columns=["prev_race_distance"], errors="ignore")
    return merged


def build_style_consistency_stats(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直近3走の脚質 ord 標準偏差から一貫性スコアを (horse_cd, target_race_date) 単位で構築する."""
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(columns=[*keys, STYLE_CONSISTENCY_COLUMN])
    if all_prev.empty or "prev_running_style_type" not in all_prev.columns:
        return empty

    work = all_prev.loc[all_prev["prev_rank"] <= 3].copy()
    if work.empty:
        return empty

    work["style_ord"] = work["prev_running_style_type"].astype(str).map(_RUNNING_STYLE_ORD)
    rows: list[dict[str, object]] = []
    for (horse_cd, target_date), grp in work.groupby(keys, sort=False):
        ords = grp["style_ord"].dropna()
        n_prev = len(ords)
        if n_prev < 2:
            rows.append(
                {
                    "horse_cd": horse_cd,
                    "target_race_date": target_date,
                    STYLE_CONSISTENCY_COLUMN: np.nan,
                }
            )
            continue
        std_val = float(ords.std(ddof=0))
        score = max(0.0, 1.0 - std_val / _STYLE_CONSISTENCY_STD_SCALE)
        rows.append(
            {
                "horse_cd": horse_cd,
                "target_race_date": target_date,
                STYLE_CONSISTENCY_COLUMN: score,
            }
        )
    return pd.DataFrame(rows) if rows else empty


def merge_style_consistency(df: pd.DataFrame, stats: pd.DataFrame) -> pd.DataFrame:
    """メイン DataFrame に ``style_consistency`` を left join する."""
    merged = df.copy()
    if stats.empty:
        merged[STYLE_CONSISTENCY_COLUMN] = np.nan
        return merged
    join_df = stats[["horse_cd", "target_race_date", STYLE_CONSISTENCY_COLUMN]]
    merged = merged.merge(
        join_df,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")
    return merged


def categorize_rest_pattern(interval_days: pd.Series) -> pd.Series:
    """interval_days を 4 段階カテゴリ (0-3) に変換する (Vol.II §07 / Plan §5.8)."""
    days = pd.to_numeric(interval_days, errors="coerce")
    out = pd.Series(np.nan, index=interval_days.index, dtype=float)
    valid = days.notna()
    out.loc[valid & (days <= 21)] = 0.0
    out.loc[valid & (days > 21) & (days <= 56)] = 1.0
    out.loc[valid & (days > 56) & (days <= 168)] = 2.0
    out.loc[valid & (days > 168)] = 3.0
    return out


def merge_rest_pattern(df: pd.DataFrame) -> pd.DataFrame:
    """メイン DataFrame に ``rest_pattern`` を付与する (``interval_days`` 由来)."""
    merged = df.copy()
    if "interval_days" not in merged.columns:
        merged[REST_PATTERN_COLUMN] = np.nan
        return merged
    merged[REST_PATTERN_COLUMN] = categorize_rest_pattern(merged["interval_days"])
    return merged


def build_prev_time_delta_frame(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直前走 (prev_rank=1) の勝ち馬との時計差を (horse_cd, target_race_date) 単位で返す."""
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(columns=[*keys, PREV_TIME_DELTA_COLUMN])
    if all_prev.empty or "prev_time_behind_winner_sec" not in all_prev.columns:
        return empty
    work = all_prev.loc[all_prev["prev_rank"] == 1, [*keys, "prev_time_behind_winner_sec"]].copy()
    if work.empty:
        return empty
    work[PREV_TIME_DELTA_COLUMN] = pd.to_numeric(work["prev_time_behind_winner_sec"], errors="coerce")
    return work.drop(columns=["prev_time_behind_winner_sec"]).drop_duplicates(subset=keys, keep="first")


def merge_prev_time_delta(
    df: pd.DataFrame,
    prev_time: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """メイン DataFrame に ``prev_time_delta`` を left join する."""
    merged = df.copy()
    if "prev_time_behind_winner_sec" in merged.columns:
        merged[PREV_TIME_DELTA_COLUMN] = pd.to_numeric(merged["prev_time_behind_winner_sec"], errors="coerce")
        return merged
    if prev_time is None or prev_time.empty:
        merged[PREV_TIME_DELTA_COLUMN] = np.nan
        return merged
    join_df = prev_time[[*["horse_cd", "target_race_date"], PREV_TIME_DELTA_COLUMN]]
    merged = merged.merge(
        join_df,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")
    return merged


def _speed_proxy_from_prev_row(row: pd.Series) -> float:
    """prev_speed_nishida を優先し、無ければ走破時計の逆数を速度代理とする."""
    speed = pd.to_numeric(row.get("prev_speed_nishida"), errors="coerce")
    if pd.notna(speed) and float(speed) > 0.0:
        return float(speed)
    time_sec = pd.to_numeric(row.get("prev_time_sec"), errors="coerce")
    if pd.notna(time_sec) and float(time_sec) > 0.0:
        return 1.0 / float(time_sec)
    return np.nan


def build_form_peak_index_stats(all_prev: pd.DataFrame) -> pd.DataFrame:
    """直近5走のベスト走破時計に対する最新走の相対強度 ``form_peak_index`` を構築する."""
    keys = ["horse_cd", "target_race_date"]
    empty = pd.DataFrame(columns=[*keys, FORM_PEAK_INDEX_COLUMN])
    if all_prev.empty:
        return empty

    work = all_prev.loc[all_prev["prev_rank"] <= 5].copy()
    if work.empty:
        return empty

    rows: list[dict[str, object]] = []
    for (horse_cd, target_date), grp in work.groupby(keys, sort=False):
        latest_row = grp.loc[grp["prev_rank"] == 1]
        if latest_row.empty:
            rows.append(
                {
                    "horse_cd": horse_cd,
                    "target_race_date": target_date,
                    FORM_PEAK_INDEX_COLUMN: np.nan,
                }
            )
            continue
        latest_speed = _speed_proxy_from_prev_row(latest_row.iloc[0])
        speeds = grp.apply(_speed_proxy_from_prev_row, axis=1).dropna()
        if pd.isna(latest_speed) or speeds.empty:
            rows.append(
                {
                    "horse_cd": horse_cd,
                    "target_race_date": target_date,
                    FORM_PEAK_INDEX_COLUMN: np.nan,
                }
            )
            continue
        peak_speed = float(speeds.max())
        index_val = np.nan if peak_speed <= 1e-12 else float(latest_speed) / peak_speed
        rows.append(
            {
                "horse_cd": horse_cd,
                "target_race_date": target_date,
                FORM_PEAK_INDEX_COLUMN: index_val,
            }
        )
    return pd.DataFrame(rows) if rows else empty


def merge_form_peak_index(df: pd.DataFrame, stats: pd.DataFrame) -> pd.DataFrame:
    """メイン DataFrame に ``form_peak_index`` を left join する."""
    merged = df.copy()
    if stats.empty:
        merged[FORM_PEAK_INDEX_COLUMN] = np.nan
        return merged
    join_df = stats[["horse_cd", "target_race_date", FORM_PEAK_INDEX_COLUMN]]
    merged = merged.merge(
        join_df,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")
    return merged
