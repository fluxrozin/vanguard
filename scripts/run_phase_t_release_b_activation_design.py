"""Phase T Release B admin-only experimental activation design."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_admin_only_activation_design import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_release_b_activation_design,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B activation design")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_activation_design(
        json_path=args.json_path,
        md_path=args.md_path,
    )
    decision = as_dict(artifact.get("final_decision"))
    logger.info(
        "phase_t_release_b_activation_design_script_complete",
        status=decision.get("activation_design_status"),
        production_activation=decision.get("production_activation"),
        admin_only=decision.get("admin_only_experimental_activation"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
