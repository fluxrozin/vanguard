"""Phase R5-final 実行準備バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r5_final_readiness import (
    DEFAULT_JSON,
    DEFAULT_MD,
    PRECHECK_JSON,
    run_phase_r5_final_readiness,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R5-final 実行準備")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--precheck-json", type=Path, default=PRECHECK_JSON)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r5_final_readiness(
        json_path=args.json_path,
        md_path=args.md_path,
        precheck_json=args.precheck_json,
    )
    preflight = as_dict(artifact.get("preflight_r5_final"))
    logger.info(
        "phase_r5_final_readiness_script_complete",
        can_run_final=preflight.get("can_run_final"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
