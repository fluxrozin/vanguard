"""OTP-E: 軌道特徴のオフライン評価 (IC・週次安定性)."""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, TypedDict

import pandas as pd
import structlog
from scipy.stats import spearmanr

from vanguard.analysis.odds_trajectory_features import (
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    ODDS_AT_TAU_NOW_COLUMN,
    OTP_E_N_SNAPSHOTS_COLUMN,
    OTP_E_TRAJECTORY_FEATURE_COLUMNS,
    POPULARITY_SHIFT_COLUMN,
    compute_horse_odds_trajectory_features,
    points_from_history_rows_by_race,
    resolve_tau_minutes,
    summarize_trajectory_coverage,
)
from vanguard.repositories.race_repository import (
    RacePreRaceWinOddsHistoryPointRow,
    fetch_race_pre_race_win_odds_history_series_batch,
)

logger = structlog.get_logger()

DEFAULT_W19_W21_PREDICTIONS: tuple[tuple[str, Path], ...] = (
    ("2026w19", Path("artifacts/monitoring/mvp_weekly/2026w19_predictions_meta_week.csv")),
    ("2026w20", Path("artifacts/monitoring/mvp_weekly/2026w20_predictions_meta_week.csv")),
    ("2026w21", Path("artifacts/monitoring/mvp_weekly/2026w21_predictions_meta_week.csv")),
)

OAKS_SAMPLE_RACE_ID = "202605240511"


class WeekRangeRow(TypedDict):
    week_label: str
    iso_year: int
    iso_week: int
    week_start: str
    week_end: str


@dataclass(frozen=True, slots=True)
class TrajectoryIcBatchResult:
    """w19-w21 IC バッチの要約."""

    payload: dict[str, Any]
    joined_frame: pd.DataFrame


def _iso_week_label(race_date: date) -> str:
    iso = race_date.isocalendar()
    return f"{iso.year}w{iso.week:02d}"


def _week_range_from_dates(dates: pd.Series) -> WeekRangeRow:
    parsed = pd.to_datetime(dates, errors="coerce").dropna()
    if parsed.empty:
        return WeekRangeRow(
            week_label="unknown",
            iso_year=0,
            iso_week=0,
            week_start="",
            week_end="",
        )
    start = parsed.min().date()
    end = parsed.max().date()
    iso = start.isocalendar()
    return WeekRangeRow(
        week_label=f"{iso.year}w{iso.week:02d}",
        iso_year=int(iso.year),
        iso_week=int(iso.week),
        week_start=start.isoformat(),
        week_end=end.isoformat(),
    )


def load_week_predictions(paths: Sequence[tuple[str, Path]]) -> pd.DataFrame:
    """週次 ``*_predictions_meta_week.csv`` を縦結合する."""
    frames: list[pd.DataFrame] = []
    sources: list[str] = []
    for week_label, path in paths:
        if not path.is_file():
            msg = f"predictions CSV が無い: {path}"
            raise FileNotFoundError(msg)
        frame = pd.read_csv(path)
        frame["otp_e_week_label"] = week_label
        frame["otp_e_predictions_source"] = str(path)
        frames.append(frame)
        sources.append(str(path))
    if not frames:
        msg = "predictions が 1 件も読み込めない"
        raise ValueError(msg)
    merged = pd.concat(frames, ignore_index=True)
    merged["otp_e_predictions_sources"] = json.dumps(sources, ensure_ascii=False)
    return merged


def _spearman_ic(feature: pd.Series, target: pd.Series) -> float | None:
    mask = feature.notna() & target.notna()
    if int(mask.sum()) < 3:
        return None
    corr, _ = spearmanr(feature[mask], target[mask])
    if isinstance(corr, float) and math.isfinite(corr):
        return float(corr)
    return None


def build_trajectory_feature_rows(
    predictions: pd.DataFrame,
    history_rows: Sequence[RacePreRaceWinOddsHistoryPointRow],
) -> pd.DataFrame:
    """予測行ごとに τ=``applied_minutes_before`` で軌道特徴を付与する."""
    points_by_key = points_from_history_rows_by_race(history_rows)
    required = {"race_id", "horse_number"}
    if not required.issubset(predictions.columns):
        missing = sorted(required - set(predictions.columns))
        msg = f"predictions に必須列が無い: {missing}"
        raise ValueError(msg)

    has_applied = "applied_minutes_before" in predictions.columns
    feature_rows: list[dict[str, object]] = []
    for _, row in predictions.iterrows():
        race_id = str(row["race_id"]).strip()
        horse_number = int(row["horse_number"])
        applied = (
            float(row["applied_minutes_before"]) if has_applied and pd.notna(row["applied_minutes_before"]) else None
        )
        tau = resolve_tau_minutes(applied)
        points = points_by_key.get((race_id, horse_number), [])
        feat = compute_horse_odds_trajectory_features(
            points,
            horse_number=horse_number,
            tau_minutes=tau,
        )
        feature_rows.append(
            {
                "race_id": race_id,
                "horse_number": horse_number,
                "otp_e_tau_minutes": tau,
                ODDS_AT_TAU_NOW_COLUMN: feat[ODDS_AT_TAU_NOW_COLUMN],
                DRIFT_60_30_COLUMN: feat[DRIFT_60_30_COLUMN],
                LATE_DRIFT_COLUMN: feat[LATE_DRIFT_COLUMN],
                POPULARITY_SHIFT_COLUMN: feat[POPULARITY_SHIFT_COLUMN],
                OTP_E_N_SNAPSHOTS_COLUMN: feat[OTP_E_N_SNAPSHOTS_COLUMN],
            },
        )
    return pd.DataFrame(feature_rows)


def join_predictions_with_trajectory(
    predictions: pd.DataFrame,
    trajectory: pd.DataFrame,
) -> pd.DataFrame:
    """予測 CSV と軌道特徴を (race_id, horse_number) で結合する."""
    pred = predictions.copy()
    traj = trajectory.copy()
    pred["race_id"] = pred["race_id"].astype(str).str.strip()
    traj["race_id"] = traj["race_id"].astype(str).str.strip()
    pred["horse_number"] = pred["horse_number"].astype(int)
    traj["horse_number"] = traj["horse_number"].astype(int)
    return pred.merge(
        traj,
        on=["race_id", "horse_number"],
        how="left",
        validate="many_to_one",
    )


def summarize_ic_by_week(joined: pd.DataFrame) -> list[dict[str, object]]:
    """週ラベル別の join 率と Spearman IC を返す."""
    if "otp_e_week_label" not in joined.columns:
        return []
    if "target_win" not in joined.columns:
        return []

    per_week: list[dict[str, object]] = []
    for week_label, group in joined.groupby("otp_e_week_label", sort=True):
        week_dates = group["race_date"] if "race_date" in group.columns else pd.Series(dtype=str)
        week_range = _week_range_from_dates(week_dates)
        ic_map: dict[str, float | None] = {}
        for col in OTP_E_TRAJECTORY_FEATURE_COLUMNS:
            if col == OTP_E_N_SNAPSHOTS_COLUMN:
                continue
            ic_map[col] = _spearman_ic(group[col], group["target_win"])
        finite_odds = group[ODDS_AT_TAU_NOW_COLUMN].notna().mean() if ODDS_AT_TAU_NOW_COLUMN in group.columns else 0.0
        per_week.append(
            {
                "week_label": str(week_label),
                "week_start": week_range["week_start"],
                "week_end": week_range["week_end"],
                "n_rows": len(group),
                "n_races": int(group["race_id"].nunique()),
                "join_rate_odds_at_tau_now": float(finite_odds),
                "spearman_ic_vs_target_win": ic_map,
            },
        )
    return per_week


def summarize_sample_race(
    joined: pd.DataFrame,
    *,
    race_id: str,
) -> dict[str, object] | None:
    """サンプルレース (オークス等) の 1 レース要約."""
    subset = joined[joined["race_id"].astype(str) == race_id].copy()
    if subset.empty:
        return None
    coverage = summarize_trajectory_coverage(
        subset[[*OTP_E_TRAJECTORY_FEATURE_COLUMNS]].copy(),
    )
    tau_values = (
        sorted({int(v) for v in subset["otp_e_tau_minutes"].dropna().unique()})
        if "otp_e_tau_minutes" in subset.columns
        else []
    )
    winners = subset[subset["target_win"] == 1] if "target_win" in subset.columns else pd.DataFrame()
    return {
        "race_id": race_id,
        "n_horses": len(subset),
        "tau_minutes_values": tau_values,
        "trajectory_coverage": coverage,
        "winner_horse_numbers": (sorted(int(h) for h in winners["horse_number"].tolist()) if not winners.empty else []),
        "horses": subset[
            [
                "horse_number",
                "target_win",
                "pred_proba",
                "otp_e_tau_minutes",
                *OTP_E_TRAJECTORY_FEATURE_COLUMNS,
            ]
        ]
        .sort_values("horse_number")
        .to_dict(orient="records"),
    }


def run_trajectory_ic_batch(
    *,
    week_paths: Sequence[tuple[str, Path]] = DEFAULT_W19_W21_PREDICTIONS,
    sample_race_id: str = OAKS_SAMPLE_RACE_ID,
    default_tau: int = 30,
    holdout_csv: Path | None = Path("artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv"),
    output_json: Path = Path("artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json"),
) -> TrajectoryIcBatchResult:
    """w19-w21 予測に軌道特徴を JOIN し IC 要約 JSON を書き出す."""
    predictions = load_week_predictions(week_paths)
    race_ids = sorted(predictions["race_id"].astype(str).unique().tolist())
    history_rows = fetch_race_pre_race_win_odds_history_series_batch(race_ids)
    if not history_rows:
        msg = "odds_win_history 時系列が 0 件 (DB 接続または対象レースを確認)"
        raise RuntimeError(msg)

    trajectory = build_trajectory_feature_rows(predictions, history_rows)
    joined = join_predictions_with_trajectory(predictions, trajectory)

    if holdout_csv is not None:
        holdout_csv.parent.mkdir(parents=True, exist_ok=True)
        joined.to_csv(holdout_csv, index=False)

    coverage = summarize_trajectory_coverage(joined[[*OTP_E_TRAJECTORY_FEATURE_COLUMNS]])
    ic_map: dict[str, float | None] = {}
    if "target_win" in joined.columns:
        for col in OTP_E_TRAJECTORY_FEATURE_COLUMNS:
            if col == OTP_E_N_SNAPSHOTS_COLUMN:
                continue
            ic_map[col] = _spearman_ic(joined[col], joined["target_win"])

    week_ranges: list[WeekRangeRow] = []
    for week_label, _path in week_paths:
        week_df = joined[joined["otp_e_week_label"] == week_label]
        if week_df.empty:
            continue
        week_ranges.append(_week_range_from_dates(week_df["race_date"]))

    date_series = pd.to_datetime(joined["race_date"], errors="coerce").dropna()
    combined_range = {
        "start": date_series.min().date().isoformat() if not date_series.empty else "",
        "end": date_series.max().date().isoformat() if not date_series.empty else "",
    }

    payload: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "week_labels": [label for label, _ in week_paths],
        "week_ranges": week_ranges,
        "combined_date_range": combined_range,
        "default_tau_minutes": default_tau,
        "tau_resolution": "per_row applied_minutes_before (fallback default_tau)",
        "sample_race_id": sample_race_id,
        "n_prediction_rows": len(joined),
        "n_races_fetched": len(race_ids),
        "n_trajectory_horses": len(trajectory),
        "n_history_rows": len(history_rows),
        "trajectory_coverage": coverage,
        "join_rate_odds_at_tau_now": float(joined[ODDS_AT_TAU_NOW_COLUMN].notna().mean()),
        "spearman_ic_vs_target_win": ic_map,
        "per_week": summarize_ic_by_week(joined),
        "sample_race": summarize_sample_race(joined, race_id=sample_race_id),
        "predictions_sources": [str(p) for _, p in week_paths],
        "holdout_csv": str(holdout_csv) if holdout_csv is not None else None,
    }

    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "OTP-E Sprint2 IC バッチ完了",
        output_json=str(output_json),
        n_rows=payload["n_prediction_rows"],
        ic=ic_map,
        sample_race_id=sample_race_id,
    )
    return TrajectoryIcBatchResult(payload=payload, joined_frame=joined)
