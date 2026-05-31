"""OTP-E Sprint 2: w19-w21 予測に軌道特徴を JOIN し単変量 IC をプローブする (研究用)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import structlog
from scipy import stats

from vanguard.analysis.odds_trajectory_features import (
    ODDS_AT_TAU_NOW_COLUMN,
    OTP_E_TRAJECTORY_FEATURE_COLUMNS,
    compute_race_odds_trajectory_frame,
    points_from_history_rows,
    summarize_trajectory_coverage,
)
from vanguard.analysis.otp_e_week_calendar import parse_week_label, union_week_ranges
from vanguard.analysis.p4_holdout_window import build_holdout_predictions_csv, predictions_path_for_week
from vanguard.repositories.race_repository import fetch_race_pre_race_win_odds_history_series

logger = structlog.get_logger()

DEFAULT_WEEKS: tuple[str, ...] = ("2026w19", "2026w20", "2026w21")
IC_FEATURE_COLUMNS: tuple[str, ...] = tuple(c for c in OTP_E_TRAJECTORY_FEATURE_COLUMNS if c != "otp_e_n_snapshots")


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OTP-E Sprint 2: 軌道特徴 IC プローブ")
    parser.add_argument(
        "--week-label",
        action="append",
        dest="week_labels",
        help=f"対象週 (繰り返し可)。省略時: {', '.join(DEFAULT_WEEKS)}",
    )
    parser.add_argument(
        "--tau-minutes",
        type=int,
        default=30,
        help="軌道特徴の τ 截止 (オフラインは t6 相当 30 を既定)",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json"),
        help="集計 JSON 出力先",
    )
    parser.add_argument(
        "--joined-csv",
        type=Path,
        default=None,
        help="JOIN 済み CSV を保存 (任意)",
    )
    return parser.parse_args(argv)


def _spearman_ic(feature: pd.Series, target: pd.Series) -> float | None:
    mask = feature.notna() & target.notna()
    if int(mask.sum()) < 10:
        return None
    x = feature[mask].astype(float)
    y = target[mask].astype(float)
    if x.nunique() < 2 or y.nunique() < 2:
        return None
    corr, _ = stats.spearmanr(x, y)
    return float(corr) if np.isfinite(corr) else None


def _build_trajectory_lookup(
    race_ids: list[str],
    *,
    tau_minutes: int,
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for race_id in race_ids:
        rows = fetch_race_pre_race_win_odds_history_series(race_id)
        if not rows:
            continue
        by_horse = points_from_history_rows(rows)
        frame = compute_race_odds_trajectory_frame(by_horse, tau_minutes=tau_minutes)
        if frame.empty:
            continue
        frame = frame.copy()
        frame["race_id"] = race_id
        frames.append(frame)
    if not frames:
        return pd.DataFrame(columns=["race_id", "horse_number", *OTP_E_TRAJECTORY_FEATURE_COLUMNS])
    out = pd.concat(frames, ignore_index=True)
    return out


def run_sprint2_probe(
    *,
    week_labels: list[str],
    tau_minutes: int,
    output_json: Path,
    joined_csv: Path | None,
) -> dict[str, object]:
    """週次予測に軌道特徴を JOIN し IC・カバレッジを返す."""
    holdout_path = Path("artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv")
    build_holdout_predictions_csv(week_labels=week_labels, output_path=holdout_path)
    pred = pd.read_csv(holdout_path)
    pred["race_id"] = pred["race_id"].astype(str)
    pred["horse_number"] = pd.to_numeric(pred["horse_number"], errors="coerce").astype("Int64")

    week_meta = [
        {
            "week_label": wr.week_label,
            "iso_year": wr.iso_year,
            "iso_week": wr.iso_week,
            "week_start": wr.week_start.isoformat(),
            "week_end": wr.week_end.isoformat(),
        }
        for wr in (parse_week_label(label) for label in week_labels)
    ]
    range_start, range_end = union_week_ranges(week_labels)

    race_ids = sorted(pred["race_id"].dropna().unique().tolist())
    logger.info(
        "軌道特徴をレース単位で取得",
        n_races=len(race_ids),
        tau_minutes=tau_minutes,
        date_range=f"{range_start}..{range_end}",
    )
    traj = _build_trajectory_lookup(race_ids, tau_minutes=tau_minutes)
    merged = pred.merge(
        traj,
        on=["race_id", "horse_number"],
        how="left",
    )
    coverage = summarize_trajectory_coverage(traj)
    join_rate = (
        float(pd.to_numeric(merged[ODDS_AT_TAU_NOW_COLUMN], errors="coerce").notna().mean())
        if len(merged) and ODDS_AT_TAU_NOW_COLUMN in merged.columns
        else 0.0
    )

    target = pd.to_numeric(merged.get("target_win"), errors="coerce")
    ic_by_feature: dict[str, float | None] = {}
    for col in IC_FEATURE_COLUMNS:
        if col not in merged.columns:
            ic_by_feature[col] = None
            continue
        ic_by_feature[col] = _spearman_ic(pd.to_numeric(merged[col], errors="coerce"), target)

    per_week_rows: list[dict[str, object]] = []
    if "race_date" in merged.columns:
        merged["_race_day"] = pd.to_datetime(merged["race_date"], errors="coerce").dt.date
        for label in week_labels:
            wr = parse_week_label(label)
            sub = merged[(merged["_race_day"] >= wr.week_start) & (merged["_race_day"] <= wr.week_end)]
            per_week_rows.append(
                {
                    "week_label": label,
                    "week_start": wr.week_start.isoformat(),
                    "week_end": wr.week_end.isoformat(),
                    "n_rows": len(sub),
                    "n_races": int(sub["race_id"].nunique()) if len(sub) else 0,
                    "join_rate_odds_at_tau_now": float(
                        pd.to_numeric(sub.get("odds_at_tau_now"), errors="coerce").notna().mean()
                    )
                    if len(sub)
                    else 0.0,
                }
            )

    if joined_csv is not None:
        joined_csv.parent.mkdir(parents=True, exist_ok=True)
        merged.drop(columns=["_race_day"], errors="ignore").to_csv(joined_csv, index=False)

    result: dict[str, object] = {
        "week_labels": week_labels,
        "week_ranges": week_meta,
        "combined_date_range": {
            "start": range_start.isoformat(),
            "end": range_end.isoformat(),
        },
        "tau_minutes": tau_minutes,
        "n_prediction_rows": len(pred),
        "n_races_fetched": len(race_ids),
        "n_trajectory_horses": len(traj),
        "trajectory_coverage": coverage,
        "join_rate_odds_at_tau_now": join_rate,
        "spearman_ic_vs_target_win": ic_by_feature,
        "per_week": per_week_rows,
        "predictions_sources": [str(predictions_path_for_week(week_label=w)) for w in week_labels],
        "holdout_csv": str(holdout_path),
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Sprint 2 結果を出力", path=str(output_json), ic=ic_by_feature)
    return result


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    week_labels = list(args.week_labels or DEFAULT_WEEKS)
    try:
        run_sprint2_probe(
            week_labels=week_labels,
            tau_minutes=max(0, int(args.tau_minutes)),
            output_json=Path(args.output_json),
            joined_csv=Path(args.joined_csv) if args.joined_csv else None,
        )
    except FileNotFoundError as exc:
        logger.error("入力 CSV が無い", error=str(exc))
        return 1
    except (ConnectionError, OSError) as exc:
        logger.error("DB 接続失敗", error=str(exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
