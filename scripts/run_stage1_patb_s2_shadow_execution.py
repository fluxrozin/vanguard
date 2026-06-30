#!/usr/bin/env python3
"""PATB-S2 Shadow Optuna 実行."""

from __future__ import annotations

import argparse
import json
import sys

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import DEFAULT_OPTUNA_SEED, DEFAULT_TRIALS
from vanguard.analysis.stage1_patb_s2_d3_shadow_execution import run_s2_d3_shadow
from vanguard.analysis.stage1_patb_s2_shadow_execution import (
    run_patb_s2_shadow_execution,
    run_s2_d1_shadow,
    run_s2_d2_shadow,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PATB-S2 Shadow Optuna (設計合議 S2-D1 / S2-D2 / S2-D3)")
    parser.add_argument("--design", choices=("all", "d1", "d2", "d3"), default="all")
    parser.add_argument("--decouple-trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--roi-trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--gate-trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed-d1", type=int, default=DEFAULT_OPTUNA_SEED)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.design == "d1":
        payload = run_s2_d1_shadow(
            decouple_trials=args.decouple_trials,
            roi_trials=args.roi_trials,
            gate_trials=args.gate_trials,
            seed=args.seed_d1,
        )
    elif args.design == "d2":
        payload = run_s2_d2_shadow(gate_trials=args.gate_trials)
    elif args.design == "d3":
        payload = run_s2_d3_shadow(trials=args.gate_trials, seed=args.seed_d1)
    else:
        payload = run_patb_s2_shadow_execution(
            run_d1=True,
            run_d2=True,
            decouple_trials=args.decouple_trials,
            roi_trials=args.roi_trials,
            gate_trials=args.gate_trials,
            seed_d1=args.seed_d1,
        )
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PATB-S2 Shadow 実行に失敗", error=str(exc))
        sys.exit(1)
