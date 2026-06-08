"""Phase T T6-B handoff closure evidence generator."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_t6b_handoff_closure import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t6b_handoff_closure,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6-B handoff closure")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t6b_handoff_closure(
        json_path=args.json_path,
        md_path=args.md_path,
    )
    logger.info(
        "phase_t_t6b_handoff_closure_script_complete",
        verdict=artifact.get("verdict"),
        handoff_status=artifact.get("handoff_status"),
    )


if __name__ == "__main__":
    main()
