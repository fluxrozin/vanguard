#!/usr/bin/env python3
"""L4-L3-5 — 統合 OOF 上 MILP x ゲート joint Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_joint_milp_gate_v8_goals import DEFAULT_SCORING_MODE, ScoringMode
from vanguard.analysis.stage1_l4_joint_milp_gate_v8d_optuna import DEFAULT_TRIALS
from vanguard.analysis.stage1_l4_l3_feature_ablation import DEFAULT_L3_WORK_ROOT
from vanguard.analysis.stage1_l4_l3_joint_milp_gate_optuna import (
    DEFAULT_L4_WF_L2_PRIOR_JSON,
    build_l4_l3_joint_optuna_paths,
    run_l4_l3_joint_milp_gate_optuna,
)
from vanguard.analysis.stage1_l4_wf_l2_joint_milp_gate_optuna import DEFAULT_V8D_PRIOR_JSON

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-L3-5 統合 OOF 上 joint Tier S Optuna")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_L3_WORK_ROOT)
    parser.add_argument("--v8d-prior-json", type=Path, default=DEFAULT_V8D_PRIOR_JSON)
    parser.add_argument("--wf-l2-prior-json", type=Path, default=DEFAULT_L4_WF_L2_PRIOR_JSON)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument(
        "--scoring-mode",
        type=str,
        choices=("soft", "hard"),
        default=DEFAULT_SCORING_MODE,
    )
    parser.add_argument("--no-v8d-best", action="store_true")
    parser.add_argument("--no-wf-l2-best", action="store_true")
    parser.add_argument("--no-hybrid-warm-start", action="store_true")
    parser.add_argument("--regenerate-cache", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    scoring_mode: ScoringMode = args.scoring_mode
    manifest = run_l4_l3_joint_milp_gate_optuna(
        paths=build_l4_l3_joint_optuna_paths(work_root=args.work_root),
        v8d_prior_json=args.v8d_prior_json,
        wf_l2_prior_json=args.wf_l2_prior_json,
        n_trials=args.trials,
        enqueue_v8d_best=not args.no_v8d_best,
        enqueue_wf_l2_best=not args.no_wf_l2_best,
        enqueue_hybrid_warm_start=not args.no_hybrid_warm_start,
        scoring_mode=scoring_mode,
        regenerate_cache=args.regenerate_cache,
    )
    sys.stdout.write(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-L3-5 Optuna に失敗", error=str(exc))
        sys.exit(1)
