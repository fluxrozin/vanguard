"""Phase T Release B dry-run log review gate."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_dry_run_log_review import (
    DEFAULT_JSON,
    DEFAULT_LOG_PATH,
    DEFAULT_MD,
    run_phase_t_release_b_dry_run_log_review,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B dry-run log review")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--log-path", type=Path, default=DEFAULT_LOG_PATH)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_dry_run_log_review(
        json_path=args.json_path,
        md_path=args.md_path,
        log_path=args.log_path,
    )
    gate = as_dict(artifact.get("gate_verdict"))
    logger.info(
        "phase_t_release_b_dry_run_log_review_script_complete",
        dry_run_log_review=gate.get("dry_run_log_review"),
        live_micro_experiment_readiness=gate.get("live_micro_experiment_readiness"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
