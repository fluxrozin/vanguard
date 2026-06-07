"""Phase T Release B live micro experiment readiness gate."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_live_micro_experiment_readiness import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_release_b_live_micro_experiment_readiness,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T Release B live micro experiment readiness")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--activation-path", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_release_b_live_micro_experiment_readiness(
        json_path=args.json_path,
        md_path=args.md_path,
        activation_path=args.activation_path,
    )
    verdict = as_dict(artifact.get("readiness_verdict"))
    logger.info(
        "phase_t_release_b_live_micro_readiness_script_complete",
        live_micro_experiment_readiness=verdict.get("live_micro_experiment_readiness"),
        release_b_live_micro_activation=verdict.get("release_b_live_micro_activation"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
