"""前走敗因タクソノミー特徴量 (Plan §5.10 / P10)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.loss_reason import (
    LossReasonCode,
    loss_reason_one_hot,
    loss_reason_taxonomy,
)

PREV_LOSS_ONE_HOT_COLUMNS: tuple[str, ...] = tuple(
    f"prev_loss_{suffix}" for suffix in ("normal", "pace", "position", "trouble", "track_bias", "condition")
)

PREV_LOSS_COUNT_COLUMNS: tuple[str, ...] = (
    "loss_pace_count_3runs",
    "loss_position_count_3runs",
    "loss_trouble_count_3runs",
)

_COUNT_CODE_MAP: dict[str, LossReasonCode] = {
    "loss_pace_count_3runs": "PACE_UNFAVOR",
    "loss_position_count_3runs": "POSITION_LOSS",
    "loss_trouble_count_3runs": "TROUBLE",
}


def _prev_row_to_taxonomy_input(row: pd.Series, *, prev_n_horses: int) -> dict[str, object]:
    finish_raw = row.get("prev_position")
    finish = 0 if pd.isna(finish_raw) else int(finish_raw)
    margin_raw = row.get("prev_margin_length")
    margin = 0.0 if pd.isna(margin_raw) else float(margin_raw)
    track_cond = "" if pd.isna(row.get("prev_condition")) else str(row.get("prev_condition"))
    pace_ratio = row.get("prev_pace_position_4c_ratio")
    pace_hint = ""
    if pd.notna(pace_ratio) and float(pace_ratio) >= 0.75:
        pace_hint = "HIGH"
    return {
        "finish_position": finish,
        "n_horses": prev_n_horses,
        "margin_lengths": margin,
        "track_condition": track_cond,
        "pace_scenario": pace_hint,
    }


def build_prev_loss_feature_frame(all_prev: pd.DataFrame) -> pd.DataFrame:
    """前走テーブルから敗因 one-hot と直近3走集計を (horse_cd, target_race_date) 単位で構築する.

    Args:
        all_prev: ``_load_all_previous_races`` の戻り値 (``prev_rank`` 列を含む)。

    Returns:
        結合キー ``horse_cd``, ``target_race_date`` と P10 列を持つ DataFrame。
    """
    if all_prev.empty:
        empty_cols = ["horse_cd", "target_race_date", *PREV_LOSS_ONE_HOT_COLUMNS, *PREV_LOSS_COUNT_COLUMNS]
        return pd.DataFrame(columns=empty_cols)

    work = all_prev.copy()
    field_sizes = work.groupby("prev_race_id", as_index=False).agg(prev_n_horses=("horse_cd", "nunique"))
    work = work.merge(field_sizes, on="prev_race_id", how="left")
    work["prev_n_horses"] = work["prev_n_horses"].fillna(12).astype(int)

    keys = ["horse_cd", "target_race_date"]
    rank1 = work.loc[work["prev_rank"] == 1].reset_index(drop=True)

    one_hot_rows: list[dict[str, float]] = []
    for _, row in rank1.iterrows():
        code = loss_reason_taxonomy(_prev_row_to_taxonomy_input(row, prev_n_horses=int(row["prev_n_horses"])))
        oh = loss_reason_one_hot(code)
        one_hot_rows.append({k: float(v) for k, v in oh.items()})
    one_hot_df = pd.DataFrame(one_hot_rows)
    rank1_block = pd.concat([rank1[keys], one_hot_df], axis=1)

    count_rows: list[dict[str, int]] = []
    for (horse_cd, target_date), grp in work.loc[work["prev_rank"] <= 3].groupby(keys, sort=False):
        codes = [
            loss_reason_taxonomy(_prev_row_to_taxonomy_input(r, prev_n_horses=int(r["prev_n_horses"])))
            for _, r in grp.iterrows()
        ]
        counts = {col: 0 for col in PREV_LOSS_COUNT_COLUMNS}
        for col, target_code in _COUNT_CODE_MAP.items():
            counts[col] = sum(1 for c in codes if c == target_code)
        count_rows.append({"horse_cd": horse_cd, "target_race_date": target_date, **counts})
    counts_df = pd.DataFrame(count_rows) if count_rows else pd.DataFrame(columns=[*keys, *PREV_LOSS_COUNT_COLUMNS])

    out = rank1_block.merge(counts_df, on=keys, how="left")
    for col in PREV_LOSS_COUNT_COLUMNS:
        out[col] = out[col].fillna(0).astype(int)
    return out


def merge_prev_loss_features(df: pd.DataFrame, prev_loss: pd.DataFrame) -> pd.DataFrame:
    """メイン DataFrame に P10 列を left join する."""
    if prev_loss.empty:
        merged = df.copy()
        for col in (*PREV_LOSS_ONE_HOT_COLUMNS, *PREV_LOSS_COUNT_COLUMNS):
            merged[col] = 0.0 if col in PREV_LOSS_ONE_HOT_COLUMNS else 0
        return merged
    merged = df.merge(
        prev_loss,
        left_on=["horse_cd", "race_date"],
        right_on=["horse_cd", "target_race_date"],
        how="left",
    )
    merged = merged.drop(columns=["target_race_date"], errors="ignore")
    for col in PREV_LOSS_ONE_HOT_COLUMNS:
        merged[col] = merged[col].fillna(0.0).astype(float)
    for col in PREV_LOSS_COUNT_COLUMNS:
        merged[col] = merged[col].fillna(0).astype(int)
    return merged
