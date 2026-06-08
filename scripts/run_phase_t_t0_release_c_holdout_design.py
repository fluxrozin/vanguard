"""Phase T T0 Release C holdout 設計 · 母数プローブ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_t0_release_c_holdout_design import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t0_release_c_holdout_design,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T0 Release C holdout design")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--statement-timeout-ms", type=int, default=120_000)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t0_release_c_holdout_design(
        json_path=args.json_path,
        md_path=args.md_path,
        statement_timeout_ms=args.statement_timeout_ms,
    )
    logger.info(
        "phase_t_t0_release_c_script_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_to_seal"),
    )


if __name__ == "__main__":
    main()
