"""P1 研究・記録レーンクローズバッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_p1_research_record_closure import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_p1_research_record_closure,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P1 research/record lane closure (Gate-free)")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--skip-r5-readiness-refresh",
        action="store_true",
        help="Skip R5-final readiness regeneration (use existing preflight only)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_p1_research_record_closure(
        json_path=args.json_path,
        md_path=args.md_path,
        refresh_r5_readiness=not args.skip_r5_readiness_refresh,
    )
    logger.info(
        "phase_p1_research_record_closure_script_complete",
        verdict=artifact.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
