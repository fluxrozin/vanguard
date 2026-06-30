#!/usr/bin/env python3
"""PATB-S2-D3 Shadow Optuna 実行 (DEF-03-F / DEF-03-G)."""

from __future__ import annotations

import argparse
import json
import sys

import structlog

from vanguard.analysis.stage1_patb_s2_d3_shadow_execution import (
    DEFAULT_D3_SEED,
    DEFAULT_D3_TRIALS,
    S2_D3_VARIANTS,
    run_s2_d3_shadow,
    run_s2_d3_variant_shadow,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PATB-S2-D3 Shadow Optuna (DEF-03-F / DEF-03-G)")
    parser.add_argument("--variant", choices=[*S2_D3_VARIANTS, "ALL"], default="ALL")
    parser.add_argument("--trials", type=int, default=DEFAULT_D3_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_D3_SEED)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if args.variant == "ALL":
        payload = run_s2_d3_shadow(trials=args.trials, seed=args.seed)
    else:
        payload = run_s2_d3_variant_shadow(args.variant, trials=args.trials, seed=args.seed)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PATB-S2-D3 Shadow 実行に失敗", error=str(exc))
        sys.exit(1)
