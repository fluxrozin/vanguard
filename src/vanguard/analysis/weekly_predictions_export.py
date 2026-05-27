"""週次 predictions export 向け Decision Shadow 列の補完."""

from __future__ import annotations

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_entry_stats, load_race_entries

logger = structlog.get_logger()

DECISION_STYLE_EXPORT_COLUMNS: tuple[str, ...] = (
    "horse_front_runner_prob",
    "horse_stalker_prob",
    "horse_closer_prob",
)

_STYLE_COUNT_COLUMNS: tuple[str, ...] = (
    "horse_running_style_front",
    "horse_running_style_stalker",
    "horse_running_style_closer",
    "horse_race_count",
)


def _compute_style_probs_from_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """脚質カウントから確率列を算出する."""
    out = frame.copy()
    race_count = pd.to_numeric(out["horse_race_count"], errors="coerce").clip(lower=1)
    if "horse_front_runner_prob" not in out.columns:
        front = pd.to_numeric(out["horse_running_style_front"], errors="coerce").fillna(0.0)
        out["horse_front_runner_prob"] = front / race_count
    else:
        out["horse_front_runner_prob"] = pd.to_numeric(out["horse_front_runner_prob"], errors="coerce").fillna(0.0)
    stalk = pd.to_numeric(out["horse_running_style_stalker"], errors="coerce").fillna(0.0)
    closer = pd.to_numeric(out["horse_running_style_closer"], errors="coerce").fillna(0.0)
    out["horse_stalker_prob"] = stalk / race_count
    out["horse_closer_prob"] = closer / race_count
    return out


def _style_columns_need_fill(df: pd.DataFrame) -> bool:
    """Decision 脚質列の補完が必要か判定する."""
    for col in DECISION_STYLE_EXPORT_COLUMNS:
        if col not in df.columns:
            return True
        series = pd.to_numeric(df[col], errors="coerce")
        if series.isna().all():
            return True
    return False


def _load_style_lookup_from_db(*, start_date: str, end_date: str) -> pd.DataFrame:
    """DB から race_id x horse_number の脚質確率 lookup を構築する."""
    entries = load_race_entries(start_date=start_date, end_date=end_date)
    stats = load_entry_stats(start_date=start_date, end_date=end_date)
    merged = entries[["race_id", "horse_cd", "horse_number"]].merge(
        stats,
        on=["race_id", "horse_cd"],
        how="inner",
    )
    styled = _compute_style_probs_from_counts(merged)
    lookup = styled[["race_id", "horse_number", *DECISION_STYLE_EXPORT_COLUMNS]].copy()
    lookup["race_id"] = lookup["race_id"].astype(str)
    lookup["horse_number"] = pd.to_numeric(lookup["horse_number"], errors="coerce").astype(int)
    return lookup.drop_duplicates(subset=["race_id", "horse_number"], keep="first")


def ensure_decision_style_columns(
    predictions: pd.DataFrame,
    *,
    enrich_from_db: bool = True,
) -> pd.DataFrame:
    """週次 predictions に Decision READ 01 用の脚質確率列を同梱する.

    入力に生カウント列がある場合は DB なしで算出する。
    欠損時は ``race_date`` 範囲で entry_stats を JOIN して補完する。
    """
    if not _style_columns_need_fill(predictions):
        return predictions

    out = predictions.copy()
    if all(col in out.columns for col in _STYLE_COUNT_COLUMNS):
        computed = _compute_style_probs_from_counts(out)
        for col in DECISION_STYLE_EXPORT_COLUMNS:
            if col not in out.columns or pd.to_numeric(out[col], errors="coerce").isna().all():
                out[col] = computed[col]
        if not _style_columns_need_fill(out):
            logger.info("脚質列を入力カウントから補完", rows=len(out))
            return out

    if not enrich_from_db:
        for col in DECISION_STYLE_EXPORT_COLUMNS:
            if col not in out.columns:
                out[col] = 0.0
        logger.warning("脚質列を 0 で埋めた (DB 補完無効)", rows=len(out))
        return out

    if "race_date" not in out.columns:
        msg = "脚質列の DB 補完には race_date 列が必要"
        raise ValueError(msg)

    race_day = pd.to_datetime(out["race_date"], errors="coerce")
    start_date = race_day.min().strftime("%Y-%m-%d")
    end_date = race_day.max().strftime("%Y-%m-%d")
    lookup = _load_style_lookup_from_db(start_date=start_date, end_date=end_date)

    out["race_id"] = out["race_id"].astype(str)
    out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce")
    drop_cols = [c for c in DECISION_STYLE_EXPORT_COLUMNS if c in out.columns]
    base = out.drop(columns=drop_cols)
    merged = base.merge(lookup, on=["race_id", "horse_number"], how="left")
    merged[list(DECISION_STYLE_EXPORT_COLUMNS)] = merged[list(DECISION_STYLE_EXPORT_COLUMNS)].fillna(0.0)
    logger.info(
        "脚質列を DB lookup で補完",
        rows=len(merged),
        start_date=start_date,
        end_date=end_date,
        lookup_rows=len(lookup),
    )
    return merged
