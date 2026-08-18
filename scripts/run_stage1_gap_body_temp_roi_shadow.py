#!/usr/bin/env python3
"""GAP-BODY-1 GB-ROI 温度尖鋭化執行影 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gap_body_temp_roi_shadow import (
    DEFAULT_OUT_ROOT,
    DEFAULT_PORTFOLIO_CONFIG,
    run_temp_roi_shadow,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-BODY-1 GB-ROI temperature ROI shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--temperature", type=float, default=0.80)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--portfolio-config-path", type=Path, default=DEFAULT_PORTFOLIO_CONFIG)
    args = parser.parse_args()

    result = run_temp_roi_shadow(
        out_root=args.out_root,
        week_labels=tuple(args.week_labels),
        temperature=args.temperature,
        portfolio_config_path=args.portfolio_config_path,
    )
    agg = result.get("aggregate") or {}
    logger.info(
        "temp_roi_shadow_cli_complete",
        temperature=args.temperature,
        primary_roi=(agg.get("primary") or {}).get("roi"),
        shadow_roi=(agg.get("shadow") or {}).get("roi"),
        delta_roi=agg.get("delta_roi"),
    )


if __name__ == "__main__":
    main()
