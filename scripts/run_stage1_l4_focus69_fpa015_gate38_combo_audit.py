#!/usr/bin/env python3
"""PG-L4-7b #69 + FPA015 ゲート #38 組合せ全窓監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_focus69_fpa015_gate38_combo_audit import (
    DEFAULT_FOCUS69_TRIAL_NUMBER,
    DEFAULT_FOCUS69_V7_OPTUNA_JSON,
    DEFAULT_FPA015_BASELINE_JSON,
    DEFAULT_L4_CACHE_ROOT,
    DEFAULT_L4_GATE_OUTPUT_ROOT,
    DEFAULT_OUTPUT_ROOT,
    run_focus69_fpa015_gate38_combo_audit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="利益最大 MILP #69 + FPA015 ゲート #38 全窓監査")
    parser.add_argument("--v7-optuna-json", type=Path, default=DEFAULT_FOCUS69_V7_OPTUNA_JSON)
    parser.add_argument("--focus-trial", type=int, default=DEFAULT_FOCUS69_TRIAL_NUMBER)
    parser.add_argument("--l4-cache-root", type=Path, default=DEFAULT_L4_CACHE_ROOT)
    parser.add_argument("--l4-gate-output-root", type=Path, default=DEFAULT_L4_GATE_OUTPUT_ROOT)
    parser.add_argument("--fpa015-baseline-json", type=Path, default=DEFAULT_FPA015_BASELINE_JSON)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = run_focus69_fpa015_gate38_combo_audit(
        v7_optuna_json=args.v7_optuna_json,
        focus_trial_number=args.focus_trial,
        l4_cache_root=args.l4_cache_root,
        l4_gate_output_root=args.l4_gate_output_root,
        fpa015_baseline_json=args.fpa015_baseline_json,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("focus69 x FPA015 組合せ監査に失敗", error=str(exc))
        sys.exit(1)
