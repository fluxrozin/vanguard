"""Phase M pre-race: shadow ticket 生成バッチ."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime

from vanguard.analysis.t6_native_ev_bet_type_native_score import prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_shadow_run_execution import (
    ALL_SCENARIOS,
    build_pre_race_artifact,
    pre_race_artifact_path,
    save_pre_race_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase M pre-race shadow ticket generation")
    parser.add_argument(
        "--run-date",
        type=str,
        default=datetime.now(tz=UTC).strftime("%Y%m%d"),
        help="Run date label YYYYMMDD for artifact filename",
    )
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    pool = prepare_ev_redesign_pool()
    artifact = build_pre_race_artifact(
        pool,
        run_date=args.run_date,
        max_races_per_window=args.max_races_per_window,
    )
    out_path = pre_race_artifact_path(args.run_date)
    save_pre_race_artifact(artifact, out_path)
    meta = artifact.get("run_metadata", {})
    print(f"wrote {out_path}")  # noqa: T201
    print(f"scenarios={list(ALL_SCENARIOS)}")  # noqa: T201
    print(f"n_shadow_tickets={meta.get('n_shadow_tickets')}")  # noqa: T201
    print(f"input_data_hash={artifact.get('input_data_hash')}")  # noqa: T201
    print(f"scenario_definition_hash={artifact.get('scenario_definition_hash')}")  # noqa: T201
    print("Phase M pre-race shadow ticket batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
