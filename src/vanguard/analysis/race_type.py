"""race_type 5 分類 (Vol.II §04 / Plan §5.6)."""

from __future__ import annotations

from typing import Literal

import pandas as pd

RaceTypeLabel = Literal["SKIP", "G1_small", "G1_large", "OP_G2_G3", "CONDITIONAL"]


def _as_int(value: object, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    try:
        return int(str(value).strip())
    except ValueError:
        return default


def classify_race_type(race_meta: dict[str, object]) -> RaceTypeLabel:
    """Vol.II §04 の 5 分類.

    Args:
        race_meta: ``track_type`` (int), ``jra_track`` (bool), ``grade_cd`` (str), ``n_horses`` (int).
    """
    if _as_int(race_meta.get("track_type")) == 2:
        return "SKIP"

    jra_track = race_meta.get("jra_track", True)
    if jra_track is False or (isinstance(jra_track, str) and str(jra_track).lower() in {"0", "false", "f"}):
        return "SKIP"

    grade_cd = str(race_meta.get("grade_cd", "")).upper().strip()
    n_horses = _as_int(race_meta.get("n_horses"), 0)

    if grade_cd == "A":
        return "G1_small" if n_horses <= 12 else "G1_large"
    if grade_cd in {"B", "C", "D", "E"}:
        return "OP_G2_G3"
    return "CONDITIONAL"


def extract_race_meta_from_df(race_df: pd.DataFrame) -> dict[str, object]:
    """単一レース DataFrame から classify_race_type 用メタを抽出する."""
    n_horses = len(race_df)
    track_type = 0
    if "track_type" in race_df.columns:
        track_series = pd.to_numeric(race_df["track_type"], errors="coerce").dropna()
        if not track_series.empty:
            track_type = int(track_series.iloc[0])

    grade_cd = ""
    if "grade_cd" in race_df.columns:
        grade_series = race_df["grade_cd"].dropna().astype(str).str.strip()
        if not grade_series.empty:
            grade_cd = grade_series.iloc[0]

    jra_track: object = True
    if "jra_track" in race_df.columns:
        jra_series = race_df["jra_track"].dropna()
        if not jra_series.empty:
            jra_track = jra_series.iloc[0]

    return {
        "track_type": track_type,
        "jra_track": jra_track,
        "grade_cd": grade_cd,
        "n_horses": n_horses,
    }


def classify_race_type_from_df(race_df: pd.DataFrame) -> RaceTypeLabel:
    """race_df から race_type ラベルを返す."""
    return classify_race_type(extract_race_meta_from_df(race_df))
