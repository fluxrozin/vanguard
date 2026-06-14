#!/usr/bin/env python3
"""PG-2: 3 系購入後ゲート Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_TRIALS,
    CacheProfile,
    ObjectiveMode,
    default_cache_root_for_profile,
    resolve_cache_paths,
    run_postpurchase_gate_optuna,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-2: 3 系購入後ゲート Optuna (PG-1.5 CSV 入力)")
    parser.add_argument(
        "--cache-profile",
        choices=("fpa009", "volume_v2"),
        default="fpa009",
        help="購入 CSV キャッシュプロファイル (volume_v2 = PG-8 全窓キャッシュ)",
    )
    parser.add_argument(
        "--cache-root",
        type=Path,
        default=None,
        help="キャッシュ root (未指定時は cache-profile の既定)",
    )
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--objective-mode",
        choices=("v2_roi", "v3_g_band"),
        default=None,
        help="目的関数 (volume_v2 プロファイル時は未指定なら v3_g_band)",
    )
    parser.add_argument(
        "--warm-start-json",
        type=Path,
        default=None,
        help="既存 Optuna JSON から warm-start trial を enqueue する",
    )
    parser.add_argument("--warm-start-trial", type=int, default=200)
    parser.add_argument(
        "--enqueue-identity-gate-trial",
        action="store_true",
        help="trial 0 相当として identity (無フィルタ) ゲートを enqueue する",
    )
    parser.add_argument("--output-json-name", type=str, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cache_profile: CacheProfile = args.cache_profile
    objective_mode: ObjectiveMode
    if args.objective_mode is not None:
        objective_mode = args.objective_mode
    elif cache_profile == "volume_v2" or args.warm_start_json is not None:
        objective_mode = "v3_g_band"
    else:
        objective_mode = "v2_roi"

    cache_root = args.cache_root
    if cache_root is None:
        cache_root = default_cache_root_for_profile(cache_profile)
    cache_paths = resolve_cache_paths(cache_root=cache_root, cache_profile=cache_profile)

    artifact = run_postpurchase_gate_optuna(
        cache_paths=cache_paths,
        cache_profile=cache_profile,
        cache_root=cache_root,
        output_root=args.output_root,
        n_trials=args.trials,
        seed=args.seed,
        objective_mode=objective_mode,
        warm_start_json=args.warm_start_json,
        warm_start_trial_number=args.warm_start_trial,
        enqueue_identity_gate_trial=args.enqueue_identity_gate_trial,
        output_json_name=args.output_json_name,
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("購入後ゲート Optuna に失敗", error=str(exc))
        sys.exit(1)
