"""Phase Q5: 資金制約 BT バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_q5_capital_constraint import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_q5_capital_batch,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase Q5 資金制約 BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_q5_capital_batch(json_path=args.json_path, md_path=args.md_path)
    summary = as_dict(artifact.get("bankruptcy_summary"))
    logger.info(
        "phase_q5_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        any_bankrupt=summary.get("any_bankrupt"),
    )


if __name__ == "__main__":
    main()
