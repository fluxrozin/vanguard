"""Phase T T0-proxy: holdout 計画改定 (案 A)."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t0_proxy_holdout_design,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T0-proxy holdout 計画改定")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t0_proxy_holdout_design(json_path=args.json_path, md_path=args.md_path)
    logger.info(
        "phase_t_t0_proxy_script_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_to_proxy_bt"),
    )


if __name__ == "__main__":
    main()
