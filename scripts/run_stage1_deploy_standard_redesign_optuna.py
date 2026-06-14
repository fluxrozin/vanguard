#!/usr/bin/env python3
"""PG-9 標準新設計 Optuna (ROI 101-105% · 参戦最大化)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_redesign_goals import DEFAULT_SCORING_MODE
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import (
    DEFAULT_COMBINED_CACHE_ROOT,
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_SEARCH_MAX_RACES,
    DEFAULT_TRIALS,
    DEFAULT_WARM_START_TRIAL,
    run_standard_redesign_optuna,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    DEFAULT_VOLUME_V2_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-9 標準新設計 Optuna")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--combined-cache-root", type=Path, default=DEFAULT_COMBINED_CACHE_ROOT)
    parser.add_argument("--warm-start-json", type=Path, default=DEFAULT_VOLUME_V2_OPTUNA_JSON)
    parser.add_argument("--warm-start-trial", type=int, default=DEFAULT_WARM_START_TRIAL)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--max-races",
        type=int,
        default=DEFAULT_SEARCH_MAX_RACES,
        help="探索時の 1 window あたり最大レース数 (0=全件)",
    )
    parser.add_argument(
        "--scoring-mode",
        type=str,
        choices=("soft", "hard"),
        default=DEFAULT_SCORING_MODE,
        help="ROI 帯外の扱い: hard=大負値で除外, soft=連続ペナルティ",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_standard_redesign_optuna(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        output_root=args.output_root,
        combined_cache_root=args.combined_cache_root,
        warm_start_json=args.warm_start_json,
        warm_start_trial_number=args.warm_start_trial,
        n_trials=args.trials,
        seed=args.seed,
        max_races_per_window=args.max_races,
        scoring_mode=args.scoring_mode,
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PG-9 標準新設計 Optuna に失敗", error=str(exc))
        sys.exit(1)
