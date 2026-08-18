#!/usr/bin/env python3
"""GAP-BODY-1 期間追随スモーク CLI."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_gap_body_period_smoke import (
    DEFAULT_OUT_ROOT,
    SMOKE_CONFIG,
    run_gap_body_period_smoke,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-BODY-1 period-follow smoke")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--config", type=Path, default=SMOKE_CONFIG)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    result = run_gap_body_period_smoke(
        out_root=args.out_root,
        config_path=args.config,
        week_labels=tuple(args.week_labels),
        skip_train=args.skip_train,
        max_workers=args.max_workers,
    )
    verdict_raw = result.get("verdict")
    verdict: dict[str, Any] = dict(verdict_raw) if isinstance(verdict_raw, dict) else {}
    logger.info(
        "gap_body_period_smoke_cli_complete",
        decision=verdict.get("decision"),
        out_root=str(args.out_root),
    )


if __name__ == "__main__":
    main()
