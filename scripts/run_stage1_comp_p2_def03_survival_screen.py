#!/usr/bin/env python3
"""COMP-P2 WP-2: DEF-03 生存スクリーン (4961 + ホールドアウト)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import DEFAULT_MANIFEST_PATH
from vanguard.analysis.stage1_comp_p2_def03_optuna import DEFAULT_OUTPUT_ROOT
from vanguard.analysis.stage1_comp_p2_def03_survival_screen import (
    DEFAULT_SURVIVAL_OUTPUT,
    TrialSelectionMode,
    run_comp_p2_def03_survival_screen,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMP-P2 DEF-03 生存スクリーン")
    parser.add_argument("--optuna-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--survival-output", type=Path, default=DEFAULT_SURVIVAL_OUTPUT)
    parser.add_argument(
        "--trial-selection",
        choices=["best_only", "all"],
        default="best_only",
        help="best_only=各 variant 最良 trial のみ",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    trial_selection: TrialSelectionMode = args.trial_selection
    survival = run_comp_p2_def03_survival_screen(
        optuna_root=args.optuna_root,
        manifest_path=args.manifest_path,
        output_path=args.survival_output,
        trial_selection=trial_selection,
    )
    print(  # noqa: T201
        json.dumps(
            {"survival_path": str(args.survival_output), "n_survivors": survival["n_survivors"]},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("COMP-P2 生存スクリーンに失敗", error=str(exc))
        sys.exit(1)
