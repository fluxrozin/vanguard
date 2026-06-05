"""Phase T Release B runtime guard dry-run preflight."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_runtime_guard import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_release_b_runtime_guard,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B runtime guard preflight")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_runtime_guard(json_path=args.json_path, md_path=args.md_path)
    readiness = as_dict(artifact.get("implementation_readiness"))
    logger.info(
        "phase_t_release_b_runtime_guard_script_complete",
        dry_run=readiness.get("dry_run_preflight"),
        implementation_ready=readiness.get("implementation_ready"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
