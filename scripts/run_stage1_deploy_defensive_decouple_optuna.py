#!/usr/bin/env python3
"""PG-7: 守備 decouple Optuna (G-CORR)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DEFAULT_OPTUNA_SEED,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REMEDIATION_CONFIG,
    DEFAULT_REMEDIATION_EXPORT,
    DEFAULT_TRIALS,
    run_defensive_decouple_optuna,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_REMEDIATION_ROOT,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-7: 守備 decouple Optuna (G-CORR)")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--remediation-export-root",
        type=Path,
        default=DEFAULT_REMEDIATION_ROOT,
        help="remediation config 出力先 (既定: stage1_deploy_remediation/)",
    )
    parser.add_argument("--trials", type=int, default=DEFAULT_TRIALS)
    parser.add_argument("--seed", type=int, default=DEFAULT_OPTUNA_SEED)
    parser.add_argument(
        "--max-races",
        type=int,
        default=0,
        help="探索時の 1 window あたり最大レース数 (0=全件 · 短縮探索用)",
    )
    parser.add_argument(
        "--remediation-export-name",
        type=str,
        default=DEFAULT_REMEDIATION_EXPORT,
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_defensive_decouple_optuna(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        output_root=args.output_root,
        remediation_export_root=args.remediation_export_root,
        n_trials=args.trials,
        seed=args.seed,
        max_races_per_window=args.max_races,
        remediation_export_name=args.remediation_export_name,
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("守備 decouple Optuna に失敗", error=str(exc))
        sys.exit(1)
