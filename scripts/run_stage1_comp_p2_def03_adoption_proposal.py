#!/usr/bin/env python3
"""COMP-P2 WP-3: DEF-03 採用提案 (生存 ③ クラスタ · 代表選定)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_comp_p2_def03_adoption_proposal import (
    DEFAULT_ADOPTION_OUTPUT,
    run_comp_p2_def03_adoption_proposal,
)
from vanguard.analysis.stage1_comp_p2_def03_survival_screen import DEFAULT_SURVIVAL_OUTPUT

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMP-P2 DEF-03 採用提案")
    parser.add_argument("--survival-path", type=Path, default=DEFAULT_SURVIVAL_OUTPUT)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_ADOPTION_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = run_comp_p2_def03_adoption_proposal(
        survival_path=args.survival_path,
        output_path=args.output_path,
    )
    adoption = payload.get("adoption_proposal", {})
    print(  # noqa: T201
        json.dumps(
            {
                "output_path": str(args.output_path),
                "n_adopt": adoption.get("n_adopt"),
                "proposal": adoption.get("proposal"),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("COMP-P2 採用提案に失敗", error=str(exc))
        sys.exit(1)
