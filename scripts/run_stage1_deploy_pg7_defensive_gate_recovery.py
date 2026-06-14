#!/usr/bin/env python3
"""PG-7: 守備 preset 購入後ゲート回復 Optuna."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import DEFAULT_OUTPUT_ROOT
from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import (
    DEFAULT_CACHE_ROOT,
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_JSON,
    DEFAULT_TRIALS,
    run_pg7_defensive_gate_recovery,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-7 守備購入後ゲート回復 Optuna")
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_CACHE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument("--output-json-name", type=str, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument(
        "--no-enqueue-identity",
        action="store_true",
        help="identity ゲート trial を enqueue しない",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_pg7_defensive_gate_recovery(
        cache_root=args.cache_root,
        output_root=args.output_root,
        n_trials=int(args.trials),
        seed=int(args.seed),
        output_json_name=args.output_json_name,
        enqueue_identity_gate_trial=not bool(args.no_enqueue_identity),
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PG-7 守備ゲート回復に失敗", error=str(exc))
        sys.exit(1)
