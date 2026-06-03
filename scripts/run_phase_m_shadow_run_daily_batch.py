"""Phase M 日次 shadow run: pre-race → settlement を一括実行."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime

from vanguard.analysis.t6_native_ev_bet_type_native_score import prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_shadow_run_execution import (
    ALL_SCENARIOS,
    build_pre_race_artifact,
    build_settlement_artifact,
    evidence_markdown_path,
    load_pre_race_artifact,
    pre_race_artifact_path,
    render_shadow_run_execution_markdown,
    save_pre_race_artifact,
    save_settlement_artifact,
    settlement_artifact_path,
)
from vanguard.analysis.t6_native_ev_shadow_run_observation import (
    DEFAULT_ROLLUP_JSON,
    DEFAULT_ROLLUP_MD,
    build_observation_rollup,
    render_observation_rollup_markdown,
    save_observation_rollup,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase M daily shadow run (pre-race + settlement)")
    parser.add_argument(
        "--run-date",
        type=str,
        default=datetime.now(tz=UTC).strftime("%Y%m%d"),
        help="Run date label YYYYMMDD for artifact filenames",
    )
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--require-operational-pass",
        action="store_true",
        help="Exit non-zero if operational checks do not all pass",
    )
    parser.add_argument(
        "--skip-rollup",
        action="store_true",
        help="Skip observation rollup regeneration after settlement",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    pool = prepare_ev_redesign_pool()

    pre_path = pre_race_artifact_path(args.run_date)
    pre_race = build_pre_race_artifact(
        pool,
        run_date=args.run_date,
        max_races_per_window=args.max_races_per_window,
    )
    save_pre_race_artifact(pre_race, pre_path)
    pre_meta = pre_race.get("run_metadata", {})
    print(f"wrote {pre_path}")  # noqa: T201
    print(f"scenarios={list(ALL_SCENARIOS)}")  # noqa: T201
    print(f"n_shadow_tickets={pre_meta.get('n_shadow_tickets')}")  # noqa: T201

    pre_race_loaded = load_pre_race_artifact(pre_path)
    settlement = build_settlement_artifact(
        pre_race_loaded,
        pool,
        pre_race_path=pre_path,
        run_date=args.run_date,
    )
    settlement_path = settlement_artifact_path(args.run_date)
    save_settlement_artifact(settlement, settlement_path)

    md_path = evidence_markdown_path(args.run_date)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_shadow_run_execution_markdown(pre_race_loaded, settlement), encoding="utf-8")

    ops = settlement.get("operational_checks", {})
    print(f"wrote {settlement_path}")  # noqa: T201
    print(f"wrote {md_path}")  # noqa: T201
    print(f"operational_pass={ops.get('all_passed')} ({ops.get('passed_count')}/{ops.get('total_checks')})")  # noqa: T201

    if not args.skip_rollup:
        rollup = build_observation_rollup()
        save_observation_rollup(rollup, DEFAULT_ROLLUP_JSON)
        DEFAULT_ROLLUP_MD.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_ROLLUP_MD.write_text(render_observation_rollup_markdown(rollup), encoding="utf-8")
        print(f"wrote {DEFAULT_ROLLUP_JSON}")  # noqa: T201
        print(f"wrote {DEFAULT_ROLLUP_MD}")  # noqa: T201

    print("Phase M daily shadow run batch completed")  # noqa: T201
    if args.require_operational_pass and ops.get("all_passed") is not True:
        sys.exit(1)


if __name__ == "__main__":
    main()
