"""Phase T U レーンクローズバッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u_lane_closure import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_u_lane_closure,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U lane closure")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--skip-child-artifacts",
        action="store_true",
        help="accumulate monitor / U3 entry を再生成しない",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u_lane_closure(
        json_path=args.json_path,
        md_path=args.md_path,
        write_child_artifacts=not args.skip_child_artifacts,
    )
    logger.info(
        "phase_t_u_lane_closure_script_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_u_lane"),
    )


if __name__ == "__main__":
    main()
