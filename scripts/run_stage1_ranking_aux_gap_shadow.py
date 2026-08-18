#!/usr/bin/env python3
"""Stage1 ranking_aux 影再学習 + gap 計測 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_ranking_aux_gap_shadow import (
    DEFAULT_OUT_ROOT,
    run_stage1_ranking_aux_gap_shadow,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage1 ranking_aux gap shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--weights", nargs="+", default=["w015", "w010"], choices=["w015", "w010"])
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    summary = run_stage1_ranking_aux_gap_shadow(
        out_root=args.out_root,
        weights=tuple(args.weights),
        week_labels=tuple(args.week_labels),
        skip_train=args.skip_train,
        max_workers=args.max_workers,
    )
    logger.info(
        "ranking_aux_gap_shadow_cli_complete",
        out_root=str(args.out_root),
        weights=list(summary.get("weights") or {}),
    )


if __name__ == "__main__":
    main()
