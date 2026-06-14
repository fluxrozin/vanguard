#!/usr/bin/env python3
"""PG-8: volume_v2 best 全窓再評価 + PG-3 購入後ゲート適用."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    DEFAULT_FOCUS_CONFIG,
    DEFAULT_OUTPUT_JSON,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PG3_GATE_TRIAL_NUMBER,
    DEFAULT_PG3_V3_OPTUNA_JSON,
    DEFAULT_REMEDIATION_CONFIG,
    DEFAULT_VOLUME_V2_OPTUNA_JSON,
    DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    run_volume_v2_best_full_window_with_gates,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="volume_v2 best 全窓 + 購入後ゲート評価")
    parser.add_argument("--volume-v2-optuna-json", type=Path, default=DEFAULT_VOLUME_V2_OPTUNA_JSON)
    parser.add_argument("--volume-v2-trial", type=int, default=DEFAULT_VOLUME_V2_TRIAL_NUMBER)
    parser.add_argument("--pg3-optuna-json", type=Path, default=DEFAULT_PG3_V3_OPTUNA_JSON)
    parser.add_argument("--pg3-gate-trial", type=int, default=DEFAULT_PG3_GATE_TRIAL_NUMBER)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--fixed-focus-config", type=Path, default=DEFAULT_FOCUS_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--output-json-name", type=str, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument(
        "--skip-milp-recollect",
        action="store_true",
        help="volume_v2 購入 CSV キャッシュがあれば MILP 再収集を省略する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_volume_v2_best_full_window_with_gates(
        volume_v2_optuna_json=args.volume_v2_optuna_json,
        volume_v2_trial_number=int(args.volume_v2_trial),
        pg3_optuna_json=args.pg3_optuna_json,
        pg3_gate_trial_number=int(args.pg3_gate_trial),
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        fixed_focus_config_path=args.fixed_focus_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        output_json_name=args.output_json_name,
        skip_milp_recollect=bool(args.skip_milp_recollect),
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("volume_v2 全窓評価に失敗", error=str(exc))
        sys.exit(1)
