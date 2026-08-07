#!/usr/bin/env python3
"""F3 / A4-3 EV レーン shadow ランナー."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.f3_a4_ev_lane_shadow import DEFAULT_OUTPUT, DEFAULT_RACE_DATES, run_f3_a4_ev_lane_shadow

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="F3/A4-3 EV レーン shadow")
    parser.add_argument("--race-dates", nargs="+", default=list(DEFAULT_RACE_DATES))
    parser.add_argument("--json-path", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    artifact = run_f3_a4_ev_lane_shadow(
        race_dates=tuple(str(d) for d in args.race_dates),
        json_path=args.json_path,
        max_workers=args.max_workers,
    )
    rec = artifact.get("recommendation", {})
    logger.info(
        "EV レーン runner 完了",
        recommended_action=rec.get("recommended_action") if isinstance(rec, dict) else None,
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
