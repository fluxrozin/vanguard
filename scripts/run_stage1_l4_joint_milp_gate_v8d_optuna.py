#!/usr/bin/env python3
"""L4 Phase 4 PG-L4-8d: 3 系 MILP + joint ゲート束 Tier S 完全 joint Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    DEFAULT_GATE7D_FPA015_BEST_TRIAL,
    DEFAULT_GATE7D_FPA015_JSON,
)
from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import DEFAULT_SCORING_MODE, ScoringMode
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_TRIALS,
    run_l4_joint_milp_gate_v8d_optuna,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_STANDARD_OPTUNA_JSON,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_PG7_OPTUNA_JSON,
    DEFAULT_PG7_TRIAL_NUMBER,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4 PG-L4-8d 完全 joint Tier S Optuna")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--l4-cache-root", type=Path, default=DEFAULT_L4_CACHE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--scoring-mode",
        type=str,
        choices=("soft", "hard"),
        default=DEFAULT_SCORING_MODE,
    )
    parser.add_argument("--focus-v7-json", type=Path, default=DEFAULT_FOCUS7B_V7_OPTUNA_JSON)
    parser.add_argument("--focus-warm-trial", type=int, default=DEFAULT_FOCUS7B_TRIAL_NUMBER)
    parser.add_argument("--gate7d-json", type=Path, default=DEFAULT_GATE7D_FPA015_JSON)
    parser.add_argument("--gate-warm-trial", type=int, default=DEFAULT_GATE7D_FPA015_BEST_TRIAL)
    parser.add_argument("--standard-optuna-json", type=Path, default=DEFAULT_L4_STANDARD_OPTUNA_JSON)
    parser.add_argument("--standard-warm-trial", type=int, default=DEFAULT_L4_STANDARD_TRIAL_NUMBER)
    parser.add_argument("--pg7-optuna-json", type=Path, default=DEFAULT_PG7_OPTUNA_JSON)
    parser.add_argument("--defensive-warm-trial", type=int, default=DEFAULT_PG7_TRIAL_NUMBER)
    parser.add_argument("--regenerate-cache", action="store_true")
    parser.add_argument("--no-warm-start", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    scoring_mode: ScoringMode = args.scoring_mode
    artifact = run_l4_joint_milp_gate_v8d_optuna(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        l4_cache_root=args.l4_cache_root,
        output_root=args.output_root,
        n_trials=args.trials,
        seed=args.seed,
        scoring_mode=scoring_mode,
        focus_v7_json=args.focus_v7_json,
        focus_warm_trial=int(args.focus_warm_trial),
        gate7d_json=args.gate7d_json,
        gate_warm_trial=int(args.gate_warm_trial),
        standard_optuna_json=args.standard_optuna_json,
        standard_warm_trial=int(args.standard_warm_trial),
        pg7_optuna_json=args.pg7_optuna_json,
        defensive_warm_trial=int(args.defensive_warm_trial),
        enqueue_full_warm_start=not args.no_warm_start,
        regenerate_cache=args.regenerate_cache,
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4 PG-L4-8d Optuna に失敗", error=str(exc))
        sys.exit(1)
