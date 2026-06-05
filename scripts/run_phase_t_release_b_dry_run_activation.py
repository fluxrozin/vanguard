"""Phase T Release B dry-run activation."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_dry_run_activation import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_release_b_dry_run_activation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B dry-run activation")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_dry_run_activation(json_path=args.json_path, md_path=args.md_path)
    verdict = as_dict(artifact.get("activation_verdict"))
    logger.info(
        "phase_t_release_b_dry_run_activation_script_complete",
        release_b_dry_run_activation=verdict.get("release_b_dry_run_activation"),
        admin_runtime=verdict.get("admin_only_experimental_runtime"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
