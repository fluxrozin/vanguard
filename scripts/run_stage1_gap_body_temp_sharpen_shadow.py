#!/usr/bin/env python3
"""GAP-BODY-1 C10 温度尖鋭化影 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gap_body_temp_sharpen_shadow import (
    DEFAULT_OUT_ROOT,
    DEFAULT_TEMPERATURES,
    PROD_MODELS_DIR,
    run_gap_body_temp_sharpen_shadow,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-BODY-1 C10 temperature sharpen shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--models-dir", type=Path, default=PROD_MODELS_DIR)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--temperatures", nargs="+", type=float, default=list(DEFAULT_TEMPERATURES))
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    result = run_gap_body_temp_sharpen_shadow(
        out_root=args.out_root,
        models_dir=args.models_dir,
        week_labels=tuple(args.week_labels),
        temperatures=tuple(args.temperatures),
        max_workers=args.max_workers,
    )
    logger.info(
        "gap_body_temp_sharpen_cli_complete",
        best_key=result.get("best_temperature_key"),
        decision=(result.get("best_verdict") or {}).get("decision"),
        out_root=str(args.out_root),
    )


if __name__ == "__main__":
    main()
