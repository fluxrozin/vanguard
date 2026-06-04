"""Phase R1 バッチ: t6-native データ管線監査."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_r1_pipeline_audit import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_r1_pipeline_audit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R1 t6-native データ管線監査")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r1_pipeline_audit(json_path=args.json_path, md_path=args.md_path)
    logger.info(
        "phase_r1_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed"),
    )


if __name__ == "__main__":
    main()
