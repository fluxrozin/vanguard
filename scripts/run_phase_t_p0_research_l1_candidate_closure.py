"""Phase T P0 研究 L1 候補クローズバッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_p0_research_l1_candidate_closure import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_p0_research_l1_candidate_closure,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T P0 research L1 candidate closure")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_p0_research_l1_candidate_closure(
        json_path=args.json_path,
        md_path=args.md_path,
    )
    logger.info(
        "phase_t_p0_research_l1_candidate_closure_script_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_p0_active"),
    )


if __name__ == "__main__":
    main()
