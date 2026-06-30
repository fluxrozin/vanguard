#!/usr/bin/env python3
"""L4 Phase 3 PG-L4-7d: 購入後ゲート束 Tier S 向け Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_OPTUNA_SEED
from vanguard.analysis.stage1_l4_milp_purchased_cache import DEFAULT_OUTPUT_ROOT as DEFAULT_CACHE_ROOT
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FOCUS7B_TRIAL_NUMBER,
    DEFAULT_FOCUS7B_V7_OPTUNA_JSON,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_goals import DEFAULT_SCORING_MODE, ScoringMode
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_optuna import (
    DEFAULT_MILP_INPUT,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_TRIALS,
    MilpInput,
    run_l4_postpurchase_gate_v7_optuna,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4 PG-L4-7d 購入後ゲート束 Tier S Optuna")
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_CACHE_ROOT)
    parser.add_argument("--gate-output-root", type=Path, default=DEFAULT_L4_GATE_OUTPUT_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--milp-input",
        type=str,
        choices=("fpa015_l4_cache", "focus69_v7"),
        default=DEFAULT_MILP_INPUT,
        help="固定 MILP 入力 (fpa015=#56/#16/#17 · focus69=#56/#69/#17)",
    )
    parser.add_argument("--focus69-v7-json", type=Path, default=DEFAULT_FOCUS7B_V7_OPTUNA_JSON)
    parser.add_argument("--focus69-trial", type=int, default=DEFAULT_FOCUS7B_TRIAL_NUMBER)
    parser.add_argument(
        "--scoring-mode",
        type=str,
        choices=("soft", "hard", "participation_first"),
        default=DEFAULT_SCORING_MODE,
        help="Tier S 採点 hard=未達大負値 · participation_first=standard 購入率優先",
    )
    parser.add_argument("--regenerate-cache", action="store_true", help="MILP 購入キャッシュを再生成する")
    parser.add_argument("--no-identity-enqueue", action="store_true", help="identity ゲート enqueue をスキップ")
    parser.add_argument("--no-fpa015-warm-start", action="store_true", help="FPA015 ゲート warm-start をスキップ")
    parser.add_argument(
        "--patb1-warm-start",
        action="store_true",
        help="PATB-1 gate #79 / PR-TUNE を warm-start enqueue する",
    )
    parser.add_argument(
        "--no-patb1-warm-start",
        action="store_true",
        help="participation_first でも PATB-1 warm-start をスキップする",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    milp_input: MilpInput = args.milp_input
    scoring_mode: ScoringMode = args.scoring_mode
    enqueue_patb1 = args.patb1_warm_start or (scoring_mode == "participation_first" and not args.no_patb1_warm_start)
    artifact = run_l4_postpurchase_gate_v7_optuna(
        milp_input=milp_input,
        cache_root=args.cache_root,
        gate_output_root=args.gate_output_root,
        focus69_v7_json=args.focus69_v7_json,
        focus69_trial=args.focus69_trial,
        output_root=args.output_root,
        n_trials=args.trials,
        seed=args.seed,
        scoring_mode=scoring_mode,
        enqueue_identity_gate_trial=not args.no_identity_enqueue,
        enqueue_fpa015_warm_start=not args.no_fpa015_warm_start,
        enqueue_patb1_warm_start=enqueue_patb1,
        regenerate_cache=args.regenerate_cache,
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4 PG-L4-7d Optuna に失敗", error=str(exc))
        sys.exit(1)
