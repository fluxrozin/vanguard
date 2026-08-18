#!/usr/bin/env python3
"""GAP-BODY-1 目的関数スモーク CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gap_body_objective_smoke import (
    DEFAULT_OUT_ROOT,
    OBJECTIVE_VARIANTS,
    run_gap_body_objective_smoke,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-BODY-1 objective smoke")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument(
        "--variants",
        nargs="+",
        choices=[v for v, _ in OBJECTIVE_VARIANTS],
        default=None,
        help="省略時は全候補",
    )
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--stop-on-go", action="store_true")
    args = parser.parse_args()

    summary = run_gap_body_objective_smoke(
        out_root=args.out_root,
        variants=tuple(args.variants) if args.variants else None,
        week_labels=tuple(args.week_labels),
        skip_train=args.skip_train,
        max_workers=args.max_workers,
        stop_on_go=args.stop_on_go,
    )
    logger.info(
        "gap_body_objective_smoke_cli_complete",
        any_go=summary.get("any_go_or_conditional"),
        out_root=str(args.out_root),
    )


if __name__ == "__main__":
    main()
