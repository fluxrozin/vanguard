#!/usr/bin/env python3
"""Phase T U 本番昇格 evidence 生成 · 任意で TOML 昇格."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u_production_promotion import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_REOPT_ROOT,
    run_phase_t_u_production_promotion,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U production promotion")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--reopt-root", type=Path, default=DEFAULT_REOPT_ROOT)
    parser.add_argument(
        "--promote",
        action="store_true",
        help="best_portfolio_config.toml を再最適化結果で置換 (旧ファイル .bak)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u_production_promotion(
        json_path=args.json_path,
        md_path=args.md_path,
        reopt_root=args.reopt_root,
        promote=args.promote,
    )
    logger.info(
        "phase_t_u_production_promotion_script_complete",
        status=artifact.get("status"),
        promoted=args.promote,
    )


if __name__ == "__main__":
    main()
