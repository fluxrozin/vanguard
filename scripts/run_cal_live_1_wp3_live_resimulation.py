#!/usr/bin/env python3
"""CAL-LIVE-1 WP-3 ライブ再シミュレーション CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.cal_live_1_wp3_live_resimulation import (
    DEFAULT_JSON,
    run_cal_live_1_wp3_live_resimulation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CAL-LIVE-1 WP-3 live resimulation")
    parser.add_argument(
        "--race-dates",
        nargs="+",
        default=["2026-07-04", "2026-07-05"],
        help="ISO race dates (default: 2026-07-04 2026-07-05)",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--max-workers", type=int, default=4)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_cal_live_1_wp3_live_resimulation(
        race_dates=tuple(args.race_dates),
        json_path=args.json_path,
        max_workers=args.max_workers,
    )
    summary = artifact.get("summary")
    logger.info("cal_live_1_wp3_script_complete", summary=summary, json_path=str(args.json_path))


if __name__ == "__main__":
    main()
