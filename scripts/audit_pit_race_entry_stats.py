#!/usr/bin/env python3
"""race_entry_stats の PiT(Point-in-Time) 監査 (M-9 · DL-M4).

同一馬を race_date 昇順に並べ、累計出走数が非減少かつ隣接走の差が +1 以内であることを
サンプル検査する。定例 PASS 基準は horse_finish_jra (中央競馬) — 2026-06-13 監査式合意。
要 DB 読み取り。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.pit_race_entry_stats_audit import (
    PIT_AUDIT_EXCEPTION_CODES,
    FinishScope,
    PitTransitionViolation,
    build_pit_audit_sql,
    build_pit_violation,
    summarize_pit_violations,
)
from vanguard.db.connection import get_connection

logger = structlog.get_logger()


def _collect_violations(rows: list[tuple[Any, ...]]) -> tuple[list[PitTransitionViolation], int, int]:
    violations: list[PitTransitionViolation] = []
    transitions_checked = 0
    horses_checked = 0
    last_horse: str | None = None

    for horse_cd, race_date, starts, prev_starts in rows:
        if horse_cd != last_horse:
            horses_checked += 1
            last_horse = str(horse_cd)
        if prev_starts is None:
            continue
        transitions_checked += 1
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

    return violations, transitions_checked, horses_checked


def _run_scope_query(
    cur: Any,
    *,
    finish_scope: FinishScope,
    sample_limit: int,
    seed: float | None,
) -> list[tuple[Any, ...]]:
    if seed is not None:
        cur.execute("SELECT setseed(%s)", (seed,))
    cur.execute(build_pit_audit_sql(finish_scope=finish_scope), {"sample_limit": sample_limit})
    return cur.fetchall()


def _scope_result(
    *,
    finish_scope: FinishScope,
    sample_limit: int,
    seed: float | None,
    violations: list[PitTransitionViolation],
    transitions_checked: int,
    horses_checked: int,
) -> dict[str, object]:
    summary = summarize_pit_violations(violations)
    return {
        "finish_scope": finish_scope,
        "seed": seed,
        "sample_limit": sample_limit,
        "horses_checked": horses_checked,
        "transitions_checked": transitions_checked,
        "violation_count": len(violations),
        "violation_summary": summary,
        "violations_sample": violations[:20],
        "passed": len(violations) == 0,
    }


def run_audit(
    *,
    finish_scope: FinishScope = "jra",
    sample_limit: int = 1000,
    seed: float | None = None,
    include_reference_total: bool = False,
) -> dict[str, object]:
    """PiT 監査を実行し、結果 dict を返す."""
    with get_connection() as conn, conn.cursor() as cur:
        rows = _run_scope_query(cur, finish_scope=finish_scope, sample_limit=sample_limit, seed=seed)
        violations, transitions_checked, horses_checked = _collect_violations(rows)
        primary = _scope_result(
            finish_scope=finish_scope,
            sample_limit=sample_limit,
            seed=seed,
            violations=violations,
            transitions_checked=transitions_checked,
            horses_checked=horses_checked,
        )

        reference_total: dict[str, object] | None = None
        if include_reference_total and finish_scope != "total":
            ref_rows = _run_scope_query(cur, finish_scope="total", sample_limit=sample_limit, seed=seed)
            ref_violations, ref_transitions, ref_horses = _collect_violations(ref_rows)
            reference_total = _scope_result(
                finish_scope="total",
                sample_limit=sample_limit,
                seed=seed,
                violations=ref_violations,
                transitions_checked=ref_transitions,
                horses_checked=ref_horses,
            )

    result: dict[str, object] = {
        "audited_at": datetime.now(UTC).isoformat(),
        "audit_formula": "horse_finish_jra" if finish_scope == "jra" else "horse_finish_total",
        "exception_cd_filter": list(PIT_AUDIT_EXCEPTION_CODES),
        **primary,
    }
    if reference_total is not None:
        result["reference_total"] = reference_total
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="race_entry_stats PiT 監査")
    parser.add_argument(
        "--finish-scope",
        choices=("jra", "total"),
        default="jra",
        help="PASS 判定に用いる累計カラム (既定: jra = 中央競馬)",
    )
    parser.add_argument("--sample-limit", type=int, default=1000)
    parser.add_argument(
        "--seed",
        type=float,
        default=None,
        help="PostgreSQL setseed (ETL 突合用 · 例: 0.20260613)",
    )
    parser.add_argument(
        "--include-reference-total",
        action="store_true",
        help="総合累計 (horse_finish_total) を参考値として JSON に併記",
    )
    parser.add_argument("--output", type=Path, default=None, help="JSON 出力先")
    args = parser.parse_args()

    try:
        result = run_audit(
            finish_scope=args.finish_scope,
            sample_limit=args.sample_limit,
            seed=args.seed,
            include_reference_total=args.include_reference_total,
        )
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
