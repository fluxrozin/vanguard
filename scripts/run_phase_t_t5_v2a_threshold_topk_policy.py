"""Phase T T5 v2a threshold / top-k policy sweep."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF,
    run_and_save_policy_design,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2a threshold/top-k policy sweep")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_and_save_policy_design(
        oof_path=args.oof_path,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    verdict = as_dict(artifact.get("policy_verdict"))
    logger.info(
        "phase_t_t5_v2a_policy_script_complete",
        verdict=verdict.get("verdict"),
        recommended=verdict.get("recommended_policy_id"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
