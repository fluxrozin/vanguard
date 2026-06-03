"""Phase M post-race: shadow ticket 決済・operational checks バッチ."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_bet_type_native_score import prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_shadow_run_execution import (
    build_settlement_artifact,
    evidence_markdown_path,
    load_pre_race_artifact,
    pre_race_artifact_path,
    render_shadow_run_execution_markdown,
    save_settlement_artifact,
    settlement_artifact_path,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase M post-race shadow settlement diagnostics")
    parser.add_argument(
        "--run-date",
        type=str,
        default=datetime.now(tz=UTC).strftime("%Y%m%d"),
        help="Run date label YYYYMMDD (must match pre-race artifact)",
    )
    parser.add_argument(
        "--pre-race-path",
        type=Path,
        default=None,
        help="Override pre-race JSON path (default: artifacts/shadow_run/pre_race/...)",
    )
    parser.add_argument(
        "--require-operational-pass",
        action="store_true",
        help="Exit non-zero if operational checks do not all pass",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    pre_path = args.pre_race_path or pre_race_artifact_path(args.run_date)
    pre_race = load_pre_race_artifact(pre_path)
    pool = prepare_ev_redesign_pool()
    settlement = build_settlement_artifact(
        pre_race,
        pool,
        pre_race_path=pre_path,
        run_date=args.run_date,
    )
    settlement_path = settlement_artifact_path(args.run_date)
    save_settlement_artifact(settlement, settlement_path)
    md_path = evidence_markdown_path(args.run_date)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_shadow_run_execution_markdown(pre_race, settlement), encoding="utf-8")
    ops = as_dict(settlement.get("operational_checks"))
    print(f"wrote {settlement_path}")  # noqa: T201
    print(f"wrote {md_path}")  # noqa: T201
    print(f"pre_race={pre_path}")  # noqa: T201
    print(f"operational_pass={ops.get('all_passed')} ({ops.get('passed_count')}/{ops.get('total_checks')})")  # noqa: T201
    print("Phase M post-race shadow settlement batch completed")  # noqa: T201
    if args.require_operational_pass and ops.get("all_passed") is not True:
        sys.exit(1)


if __name__ == "__main__":
    main()
