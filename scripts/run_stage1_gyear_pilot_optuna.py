#!/usr/bin/env python3
"""H-GYEAR-01 G-YEAR pilot Optuna CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_gyear_pilot_optuna import (
    DEFAULT_TRIALS,
    GyearPilotOptunaConfig,
    run_gyear_pilot_optuna,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="H-GYEAR-01: G-YEAR pilot Optuna")
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-json", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    defaults = GyearPilotOptunaConfig()
    cfg = GyearPilotOptunaConfig(
        n_trials=args.trials,
        seed=args.seed,
        output_json=args.output_json or defaults.output_json,
        md_path=args.md_path or defaults.md_path,
    )
    artifact = run_gyear_pilot_optuna(cfg=cfg)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("G-YEAR pilot Optuna に失敗", error=str(exc))
        sys.exit(1)
