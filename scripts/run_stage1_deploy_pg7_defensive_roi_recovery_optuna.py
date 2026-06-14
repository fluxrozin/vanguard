#!/usr/bin/env python3
"""PG-7 守備 MILP ROI 回復 Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_WARM_START_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_deploy_pg7_defensive_roi_recovery_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_SEARCH_MAX_RACES,
    DEFAULT_TRIALS,
    DEFAULT_WARM_START_TRIAL,
    run_pg7_defensive_roi_recovery_optuna,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-7 守備 MILP ROI 回復 Optuna")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--warm-start-json", type=Path, default=DEFAULT_WARM_START_JSON)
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
        "--hard-gcorr-reject",
        action="store_true",
        help="G-CORR 違反 trial を score=-1e9 で即 reject",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_pg7_defensive_roi_recovery_optuna(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        output_root=args.output_root,
        warm_start_json=args.warm_start_json,
        warm_start_trial_number=args.warm_start_trial,
        n_trials=args.trials,
        seed=args.seed,
        max_races_per_window=args.max_races,
        hard_g_corr_reject=bool(args.hard_gcorr_reject),
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PG-7 ROI 回復 Optuna に失敗", error=str(exc))
        sys.exit(1)
