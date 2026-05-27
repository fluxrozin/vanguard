"""P6 SKIP (障害・地方) レースの DB 到達を拡張プローブする."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


def _count_query(sql: str, params: tuple[Any, ...], *, statement_timeout_ms: int) -> int:
    from vanguard.db import get_connection

    with get_connection(statement_timeout_ms=statement_timeout_ms) as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return 0
        return int(row[0])


def probe_skip_races(*, statement_timeout_ms: int = 120_000) -> dict[str, Any]:
    """track_type=2 (障害) と地方相当の有無を複数期間でプローブする."""
    probes: list[dict[str, Any]] = []

    period_ranges: tuple[tuple[str, str, str], ...] = (
        ("2024-2025", "2024-01-01", "2025-12-31"),
        ("2020-2023", "2020-01-01", "2023-12-31"),
        ("full_table_sample", "1900-01-01", "2099-12-31"),
    )

    obstacle_sql = """
        SELECT COUNT(DISTINCT re.race_id)
        FROM race_entries re
        WHERE re.race_date BETWEEN %s AND %s
          AND re.data_division = '7'
          AND re.track_cd::int BETWEEN 30 AND 49
    """
    track_cd_obstacle_sql = obstacle_sql
    local_jra_false_sql = """
        SELECT COUNT(DISTINCT re.race_id)
        FROM race_entries re
        WHERE re.race_date BETWEEN %s AND %s
          AND re.data_division = '7'
          AND re.jra_track = false
    """

    for label, start, end in period_ranges:
        obstacle_count = _count_query(obstacle_sql, (start, end), statement_timeout_ms=statement_timeout_ms)
        track_cd_count = _count_query(track_cd_obstacle_sql, (start, end), statement_timeout_ms=statement_timeout_ms)
        local_error = ""
        local_count: int | None = None
        try:
            local_count = _count_query(local_jra_false_sql, (start, end), statement_timeout_ms=statement_timeout_ms)
        except Exception as exc:
            local_error = str(exc)

        probes.append(
            {
                "period_label": label,
                "start": start,
                "end": end,
                "track_type_2_races": obstacle_count,
                "track_cd_30_49_races": track_cd_count,
                "jra_track_false_races": local_count,
                "jra_track_column_error": local_error or None,
                "skip_races_found": obstacle_count > 0 or track_cd_count > 0 or (local_count or 0) > 0,
            }
        )

    any_skip = any(p["skip_races_found"] for p in probes)
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "probes": probes,
        "summary": {
            "any_skip_races_in_db": any_skip,
            "jra_track_column_available": all(p["jra_track_column_error"] is None for p in probes),
            "recommendation": ("shadow_replay_with_race_type_filter" if any_skip else "gate2_council_waiver_path_D"),
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P6 SKIP レース DB 拡張プローブ")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_p6/p6_skip_probe_latest.json"),
        help="JSON 出力先",
    )
    parser.add_argument("--statement-timeout-ms", type=int, default=120_000)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = probe_skip_races(statement_timeout_ms=args.statement_timeout_ms)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info(
        "P6 SKIP プローブ完了",
        path=str(args.output),
        any_skip=payload["summary"]["any_skip_races_in_db"],
    )


if __name__ == "__main__":
    main()
