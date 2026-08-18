#!/usr/bin/env python3
"""GAP-BODY-1 二重 KPI (lgbm_cap) CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gap_body_dual_kpi_lgbm_cap import (
    DEFAULT_GAP_RESULT,
    DEFAULT_MODELS_DIR,
    DEFAULT_OUT_ROOT,
    DEFAULT_PORTFOLIO_CONFIG,
    run_dual_kpi_lgbm_cap,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-BODY-1 dual KPI lgbm_cap shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--models-dir", type=Path, default=DEFAULT_MODELS_DIR)
    parser.add_argument("--gap-result-path", type=Path, default=DEFAULT_GAP_RESULT)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--portfolio-config-path", type=Path, default=DEFAULT_PORTFOLIO_CONFIG)
    parser.add_argument("--max-workers", type=int, default=4)
    args = parser.parse_args()

    result = run_dual_kpi_lgbm_cap(
        out_root=args.out_root,
        models_dir=args.models_dir,
        gap_result_path=args.gap_result_path,
        week_labels=tuple(args.week_labels),
        portfolio_config_path=args.portfolio_config_path,
        max_workers=args.max_workers,
    )
    logger.info(
        "dual_kpi_cli_complete",
        dual_decision=result.get("dual_decision"),
        gap_pass=result.get("gap_pass"),
        roi_pass=result.get("roi_pass"),
    )


if __name__ == "__main__":
    main()
