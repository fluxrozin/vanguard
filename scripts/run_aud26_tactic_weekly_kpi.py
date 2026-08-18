#!/usr/bin/env python3
"""AUD-26 戦術別週次 KPI 影集計 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.aud26_tactic_weekly_kpi import (
    DEFAULT_BASE_TOML,
    DEFAULT_OUT_ROOT,
    run_aud26_tactic_weekly_kpi,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="AUD-26 tactic weekly KPI shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--base-toml", type=Path, default=DEFAULT_BASE_TOML)
    args = parser.parse_args()

    result = run_aud26_tactic_weekly_kpi(
        out_root=args.out_root,
        week_labels=tuple(args.week_labels),
        base_toml=args.base_toml,
    )
    for key, block in (result.get("by_tactic") or {}).items():
        agg = block.get("aggregate") or {}
        logger.info(
            "aud26_tactic_summary",
            tactic=key,
            label=block.get("label"),
            n_bets=agg.get("n_bets"),
            roi=agg.get("roi"),
        )


if __name__ == "__main__":
    main()
