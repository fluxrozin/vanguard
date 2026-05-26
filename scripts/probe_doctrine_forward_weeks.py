"""Doctrine 層 A forward 週 (W1-W4) の DB 到達をプローブする."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.doctrine_layer_a_config import DOCTRINE_FORWARD_WEEKS, MVP_WEEKLY_DIR

logger = structlog.get_logger()


def _infer_week_range(week_label: str) -> tuple[str, str] | None:
    import re

    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if not match:
        return None
    from datetime import date

    year = int(match.group("year"))
    week = int(match.group("week"))
    start = date.fromisocalendar(year, week, 1)
    end = date.fromisocalendar(year, week, 7)
    return start.isoformat(), end.isoformat()


def probe_forward_weeks(*, mvp_dir: Path | None = None) -> dict[str, Any]:
    """forward 週ごとに DB 出走行数と prod 週次 JSON の有無を返す."""
    from vanguard.analysis.data_loader import load_race_entries

    mvp_dir = mvp_dir or MVP_WEEKLY_DIR
    rows: list[dict[str, Any]] = []
    for doctrine_week, week_label in DOCTRINE_FORWARD_WEEKS.items():
        week_range = _infer_week_range(week_label)
        db_rows = 0
        probe_error = ""
        if week_range is not None:
            start_date, end_date = week_range
            try:
                df = load_race_entries(
                    start_date=start_date,
                    end_date=end_date,
                    statement_timeout_ms=120_000,
                )
                db_rows = len(df)
            except Exception as exc:
                probe_error = str(exc)
                logger.warning("DB プローブ失敗", week_label=week_label, error=probe_error)
        prod_json = mvp_dir / f"{week_label}.json"
        rows.append(
            {
                "doctrine_week": doctrine_week,
                "week_label": week_label,
                "week_start": week_range[0] if week_range else None,
                "week_end": week_range[1] if week_range else None,
                "db_entry_rows": db_rows,
                "db_ready": db_rows > 0 and not probe_error,
                "probe_error": probe_error or None,
                "prod_weekly_exists": prod_json.is_file(),
            }
        )
    ready_weeks = [row["week_label"] for row in rows if row["db_ready"]]
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "doctrine_forward_weeks": DOCTRINE_FORWARD_WEEKS,
        "weeks": rows,
        "summary": {
            "db_ready_count": len(ready_weeks),
            "first_db_ready_week": ready_weeks[0] if ready_weeks else None,
            "w1_ready": any(row["doctrine_week"] == "W1" and row["db_ready"] for row in rows),
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Doctrine forward 週の DB 到達プローブ")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = probe_forward_weeks()
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))  # noqa: T201
    if not payload["summary"]["w1_ready"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
