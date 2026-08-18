#!/usr/bin/env python3
"""GAP-RULE-1 差ゲート適用範囲影 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gap_rule_scope_shadow import (
    DEFAULT_OUT_ROOT,
    DEFAULT_PORTFOLIO_CONFIG,
    DEFAULT_VARIANT,
    run_gap_rule_scope_shadow,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="GAP-RULE-1 confidence gap scope shadow")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--week-labels", nargs="+", default=["2026w30", "2026w31", "2026w32"])
    parser.add_argument("--portfolio-config-path", type=Path, default=DEFAULT_PORTFOLIO_CONFIG)
    parser.add_argument("--variant-label", default=DEFAULT_VARIANT)
    parser.add_argument("--scope-bet-types", nargs="+", default=["win"])
    parser.add_argument("--work-package", default="GR-C1")
    args = parser.parse_args()

    result = run_gap_rule_scope_shadow(
        out_root=args.out_root,
        week_labels=tuple(args.week_labels),
        portfolio_config_path=args.portfolio_config_path,
        variant_label=args.variant_label,
        scope_bet_types=list(args.scope_bet_types),
        work_package=args.work_package,
    )
    logger.info(
        "gap_rule_scope_cli_complete",
        work_package=args.work_package,
        dual_decision=result.get("dual_decision"),
        more_bets=result.get("more_bets_than_primary"),
    )


if __name__ == "__main__":
    main()
