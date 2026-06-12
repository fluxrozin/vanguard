#!/usr/bin/env python3
"""race_entry_stats の PiT(Point-in-Time) 監査 (M-9 · DL-M4).

同一馬を race_date 昇順に並べ、horse_total_starts が非減少かつ
隣接走の差が +1 以内であることをサンプル検査する。要 DB 読み取り。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.pit_race_entry_stats_audit import (
    PitTransitionViolation,
    build_pit_violation,
    summarize_pit_violations,
)
from vanguard.db.connection import get_connection

logger = structlog.get_logger()

_HORSE_TOTAL_STARTS_EXPR = """
        COALESCE((res.horse_finish_total->>0)::int, 0)
            + COALESCE((res.horse_finish_total->>1)::int, 0)
            + COALESCE((res.horse_finish_total->>2)::int, 0)
            + COALESCE((res.horse_finish_total->>3)::int, 0)
            + COALESCE((res.horse_finish_total->>4)::int, 0)
            + COALESCE((res.horse_finish_total->>5)::int, 0)
"""

_AUDIT_SQL = f"""
WITH ordered AS (
    SELECT
        res.horse_cd,
        re.race_date,
        ({_HORSE_TOTAL_STARTS_EXPR.strip()}) AS horse_total_starts,
        LAG(({_HORSE_TOTAL_STARTS_EXPR.strip()})) OVER (
            PARTITION BY res.horse_cd ORDER BY re.race_date, re.race_id
        ) AS prev_starts
    FROM race_entry_stats res
    JOIN race_entries re ON res.race_id = re.race_id AND res.horse_cd = re.horse_cd
    WHERE re.data_division = '7'
      AND re.is_cancelled = false
      AND re.exception_cd = '0'
      AND res.horse_cd IS NOT NULL
),
sample_horses AS (
    SELECT horse_cd
    FROM ordered
    GROUP BY horse_cd
    HAVING COUNT(*) >= 2
    ORDER BY RANDOM()
    LIMIT %(sample_limit)s
)
SELECT o.horse_cd, o.race_date, o.horse_total_starts, o.prev_starts
FROM ordered o
JOIN sample_horses s ON s.horse_cd = o.horse_cd
ORDER BY o.horse_cd, o.race_date
"""


def run_audit(*, sample_limit: int = 1000) -> dict[str, object]:
    """PiT 監査を実行し、結果 dict を返す."""
    violations: list[PitTransitionViolation] = []
    rows_checked = 0
    horses_checked = 0
    last_horse: str | None = None

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(_AUDIT_SQL, {"sample_limit": sample_limit})
        for horse_cd, race_date, starts, prev_starts in cur.fetchall():
            if horse_cd != last_horse:
                horses_checked += 1
                last_horse = horse_cd
            if prev_starts is None:
                continue
            rows_checked += 1
            prev = int(prev_starts)
            current = int(starts)
            race_date_str = race_date.isoformat() if hasattr(race_date, "isoformat") else str(race_date)
            violation = build_pit_violation(
                horse_cd=str(horse_cd),
                race_date=race_date_str,
                prev_starts=prev,
                horse_total_starts=current,
            )
            if violation is not None:
                violations.append(violation)

    summary = summarize_pit_violations(violations)
    return {
        "audited_at": datetime.now(UTC).isoformat(),
        "sample_limit": sample_limit,
        "horses_checked": horses_checked,
        "transitions_checked": rows_checked,
        "violation_count": len(violations),
        "violation_summary": summary,
        "violations_sample": violations[:20],
        "passed": len(violations) == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="race_entry_stats PiT 監査")
    parser.add_argument("--sample-limit", type=int, default=1000)
    parser.add_argument("--output", type=Path, default=None, help="JSON 出力先")
    args = parser.parse_args()

    try:
        result = run_audit(sample_limit=args.sample_limit)
    except Exception as exc:
        logger.error("PiT 監査失敗", error=str(exc), exc_info=True)
        return 1

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
        logger.info("PiT 監査結果を保存", path=str(args.output))
    else:
        sys.stdout.write(payload + "\n")

    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
