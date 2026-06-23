#!/usr/bin/env python3
"""COMP-P1 WP-2/WP-3: 生存スクリーン + クラスタ提案."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_comp_p1_archetype_manifest import DEFAULT_MANIFEST_PATH
from vanguard.analysis.stage1_comp_p1_archetype_optuna import DEFAULT_OUTPUT_ROOT
from vanguard.analysis.stage1_comp_p1_cluster_proposal import (
    DEFAULT_CLUSTER_OUTPUT,
    run_comp_p1_cluster_proposal,
)
from vanguard.analysis.stage1_comp_p1_survival_screen import (
    DEFAULT_SURVIVAL_OUTPUT,
    TrialSelectionMode,
    run_comp_p1_survival_screen,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMP-P1 生存スクリーン + クラスタ提案")
    parser.add_argument("--optuna-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--survival-output", type=Path, default=DEFAULT_SURVIVAL_OUTPUT)
    parser.add_argument("--cluster-output", type=Path, default=DEFAULT_CLUSTER_OUTPUT)
    parser.add_argument(
        "--trial-selection",
        choices=["best_only", "all"],
        default="best_only",
        help="best_only=各 archetype 最良 trial のみ",
    )
    parser.add_argument("--survival-only", action="store_true", help="WP-2 のみ")
    parser.add_argument("--cluster-only", action="store_true", help="WP-3 のみ (既存 survival JSON 使用)")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    trial_selection: TrialSelectionMode = args.trial_selection

    if not args.cluster_only:
        survival = run_comp_p1_survival_screen(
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

    if args.survival_only:
        return

    cluster = run_comp_p1_cluster_proposal(
        survival_path=args.survival_output,
        output_path=args.cluster_output,
    )
    print(  # noqa: T201
        json.dumps(
            {"cluster_path": str(args.cluster_output), "k_prime": cluster["k_prime_proposal"]["k_prime"]},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("COMP-P1 生存スクリーンに失敗", error=str(exc))
        sys.exit(1)
