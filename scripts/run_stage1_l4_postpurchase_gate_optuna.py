#!/usr/bin/env python3
"""L4 Phase 2 PG-L4-4: 系別購入後ゲート Optuna (L4 MILP キャッシュ入力)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_PG3_GATE_TRIAL_NUMBER,
    DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import DEFAULT_OPTUNA_SEED
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_l4_milp_purchased_cache import DEFAULT_OUTPUT_ROOT as DEFAULT_CACHE_ROOT
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_TRIALS_L4,
    run_l4_postpurchase_gate_optuna,
    run_l4_postpurchase_gate_optuna_all_presets,
)

logger = structlog.get_logger()

PRESET_CHOICES: tuple[PresetKey, ...] = ("standard", "focus", "defensive")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4 PG-L4-4 系別購入後ゲート Optuna")
    parser.add_argument(
        "--preset",
        type=str,
        choices=(*PRESET_CHOICES, "all"),
        default="all",
        help="探索対象系 (all=3 系順次 · joint 禁止)",
    )
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_CACHE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS_L4)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument("--warm-start-json", type=Path, default=DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON)
    parser.add_argument("--warm-start-trial", type=int, default=DEFAULT_PG3_GATE_TRIAL_NUMBER)
    parser.add_argument("--regenerate-cache", action="store_true", help="MILP 購入キャッシュを再生成する")
    parser.add_argument("--no-identity-enqueue", action="store_true", help="identity ゲート enqueue をスキップ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.preset == "all":
        artifact = run_l4_postpurchase_gate_optuna_all_presets(
            cache_root=args.cache_root,
            output_root=args.output_root,
            n_trials=args.trials,
            seed=args.seed,
            warm_start_json=args.warm_start_json,
            warm_start_trial_number=args.warm_start_trial,
            regenerate_cache=args.regenerate_cache,
        )
    else:
        preset: PresetKey = args.preset
        artifact = run_l4_postpurchase_gate_optuna(
            preset,
            cache_root=args.cache_root,
            output_root=args.output_root,
            n_trials=args.trials,
            seed=args.seed,
            warm_start_json=args.warm_start_json,
            warm_start_trial_number=args.warm_start_trial,
            enqueue_identity_gate_trial=not args.no_identity_enqueue,
            regenerate_cache=args.regenerate_cache,
        )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4 PG-L4-4 ゲート Optuna に失敗", error=str(exc))
        sys.exit(1)
