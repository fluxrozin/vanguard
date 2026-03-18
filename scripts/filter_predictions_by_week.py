"""predictions_meta.csv を対象 ISO 週に限定して抽出する."""

from __future__ import annotations

import argparse
import re
from datetime import date
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="predictions_meta を対象週に限定して抽出する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026w10)")
    parser.add_argument("--input-path", required=True, help="入力 predictions_meta.csv")
    parser.add_argument("--output-path", required=True, help="出力先 CSV")
    return parser.parse_args()


def _infer_target_week_range(week_label: str) -> tuple[date, date]:
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if match is None:
        msg = f"week_label から ISO 週を解釈できない: {week_label}"
        raise ValueError(msg)
    iso_year = int(match.group("year"))
    iso_week = int(match.group("week"))
    return date.fromisocalendar(iso_year, iso_week, 1), date.fromisocalendar(iso_year, iso_week, 7)


def main() -> None:
    args = _parse_args()
    week_start, week_end = _infer_target_week_range(args.week_label)

    in_path = Path(args.input_path)
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(in_path)
    if "race_date" not in df.columns:
        msg = "入力CSVに race_date 列が存在しない"
        raise ValueError(msg)

    race_day = pd.to_datetime(df["race_date"], errors="coerce").dt.date
    mask = (race_day >= week_start) & (race_day <= week_end)
    out = df.loc[mask].copy()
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
