"""predictions_meta.csv を対象 ISO 週に限定して抽出する."""

from __future__ import annotations

import argparse
import re
from datetime import date
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.pipeline_deploy_rescore import apply_weekly_stage1_proba_to_dataframe
from vanguard.analysis.weekly_predictions_export import ensure_decision_style_columns

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="predictions_meta を対象週に限定して抽出する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026w10)")
    parser.add_argument("--input-path", required=True, help="入力 predictions_meta.csv")
    parser.add_argument("--output-path", required=True, help="出力先 CSV")
    parser.add_argument(
        "--no-enrich-style-from-db",
        action="store_true",
        help="Decision Shadow 用脚質列の DB 補完をスキップする",
    )
    return parser.parse_args()


def _infer_target_week_range(week_label: str) -> tuple[date, date]:
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if match is None:
        msg = f"week_label から ISO 週を解釈できない: {week_label}"
        raise ValueError(msg)
    iso_year = int(match.group("year"))
    iso_week = int(match.group("week"))
    return date.fromisocalendar(iso_year, iso_week, 1), date.fromisocalendar(iso_year, iso_week, 7)


def _ensure_runtime_minute_columns(df: pd.DataFrame) -> pd.DataFrame:
    """runtime 分前監査に必要な列を補完する.

    既存列がある場合は値を保持し、欠損している列のみ最小限の後方互換値を埋める。
    週次バックテストの既存 predictions は T-30 基準のため、列欠損時は 30 を既定とする。
    """
    out = df.copy()
    has_computed = "computed_minutes_before" in out.columns
    has_applied = "applied_minutes_before" in out.columns
    if has_computed and has_applied:
        return out

    if "odds_t30" in out.columns:
        has_t30_odds = pd.to_numeric(out["odds_t30"], errors="coerce").notna()
    else:
        has_t30_odds = pd.Series(False, index=out.index)
    default_minutes = pd.Series(pd.NA, index=out.index, dtype="Int64")
    default_minutes = default_minutes.mask(has_t30_odds, 30)

    if not has_applied:
        out["applied_minutes_before"] = default_minutes
    else:
        applied_existing = pd.to_numeric(out["applied_minutes_before"], errors="coerce")
        out["applied_minutes_before"] = (
            pd.Series(applied_existing, index=out.index, dtype="Float64").fillna(default_minutes).astype("Int64")
        )

    if not has_computed:
        out["computed_minutes_before"] = out["applied_minutes_before"]
    else:
        computed_existing = pd.to_numeric(out["computed_minutes_before"], errors="coerce")
        out["computed_minutes_before"] = (
            pd.Series(computed_existing, index=out.index, dtype="Float64")
            .fillna(out["applied_minutes_before"])
            .astype("Int64")
        )
    return out


def main() -> None:
    args = _parse_args()
    week_start, week_end = _infer_target_week_range(args.week_label)

    in_path = Path(args.input_path)
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(in_path)
    df = apply_weekly_stage1_proba_to_dataframe(df, meta_csv_path=in_path)
    if "race_date" not in df.columns:
        msg = "入力CSVに race_date 列が存在しない"
        raise ValueError(msg)

    race_day = pd.to_datetime(df["race_date"], errors="coerce").dt.date
    mask = (race_day >= week_start) & (race_day <= week_end)
    out = df.loc[mask].copy()
    if out.empty:
        msg = (
            f"対象週 {args.week_label} ({week_start}..{week_end}) に該当行が 0 件。"
            f" input={in_path} の race_date 範囲を確認すること。"
        )
        raise ValueError(msg)
    out = _ensure_runtime_minute_columns(out)
    out = ensure_decision_style_columns(out, enrich_from_db=not args.no_enrich_style_from_db)
    out.to_csv(out_path, index=False)

    logger.info(
        "週次 predictions 抽出が完了",
        input_rows=len(df),
        output_rows=len(out),
        week_start=week_start.isoformat(),
        week_end=week_end.isoformat(),
        output_path=str(out_path),
    )


if __name__ == "__main__":
    main()
