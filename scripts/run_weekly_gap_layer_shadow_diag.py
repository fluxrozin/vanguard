#!/usr/bin/env python3
"""週次窓の校正レイヤ別予測差を影診断する CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.weekly_gap_layer_shadow_diag import (
    DEFAULT_OUT_DIR,
    run_weekly_gap_layer_shadow_diag,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="週次 gap 校正レイヤ影診断")
    parser.add_argument(
        "--week-labels",
        nargs="+",
        default=["2026w30", "2026w31", "2026w32"],
        help="対象週ラベル",
    )
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    artifact = run_weekly_gap_layer_shadow_diag(
        week_labels=tuple(args.week_labels),
        out_dir=args.out_dir,
        max_workers=args.max_workers,
    )
    summary = artifact.get("summary") if isinstance(artifact.get("summary"), dict) else {}
    by_variant = summary.get("summary_by_variant") if isinstance(summary, dict) else {}
    logger.info(
        "gap_layer_diag_cli_complete",
        json_path=artifact.get("json_path"),
        n_ok=summary.get("n_races_ok") if isinstance(summary, dict) else None,
        variants=list(by_variant.keys()) if isinstance(by_variant, dict) else [],
    )


if __name__ == "__main__":
    main()
