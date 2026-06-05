"""Phase T T5-v1 失敗診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_t5_v1_failure_diagnostic import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF,
    run_and_save_v1_failure_diagnostic,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5-v1 failure diagnostic")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_and_save_v1_failure_diagnostic(
        oof_path=args.oof_path,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    logger.info(
        "phase_t_t5_v1_failure_diagnostic_script_complete",
        root_cause=artifact.get("root_cause"),
        recommended_next=artifact.get("recommended_next"),
    )


if __name__ == "__main__":
    main()
