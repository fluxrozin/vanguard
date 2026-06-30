#!/usr/bin/env python3
"""PATB-1PR WP-4: psych v2 + greedy 非 MILP プローブ."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_patb1pr_milp_gate_joint_scan import DEFAULT_GATE_TRIALS, DEFAULT_PATB1PR_GATE7D_JSON
from vanguard.analysis.stage1_patb1pr_non_milp_probe import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PSY_V2_PARTICIPATION_REMEDIATION,
    DEFAULT_STEADY_REMEDIATION,
    Patb1prNonMilpProbeConfig,
    run_patb1pr_non_milp_probe,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PATB-1PR WP-4 非 MILP greedy プローブ")
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_PSY_V2_PARTICIPATION_REMEDIATION)
    parser.add_argument("--steady-remediation", type=Path, default=DEFAULT_STEADY_REMEDIATION)
    parser.add_argument("--gate7d-json", type=Path, default=DEFAULT_PATB1PR_GATE7D_JSON)
    parser.add_argument("--gate-trials", type=int, nargs="+", default=list(DEFAULT_GATE_TRIALS))
    parser.add_argument("--psych-profile", choices=("v1", "v2", "off"), default="v2")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    config = Patb1prNonMilpProbeConfig(
        remediation_path=args.remediation_config,
        psych_profile=args.psych_profile,
        gate7d_json=args.gate7d_json,
        gate_trials=tuple(args.gate_trials),
        steady_remediation_path=args.steady_remediation,
        output_root=args.output_root,
    )
    manifest = run_patb1pr_non_milp_probe(
        config,
        oof_path=args.oof_path,
        params_toml=args.params_toml,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PATB-1PR 非 MILP プローブに失敗", error=str(exc))
        sys.exit(1)
