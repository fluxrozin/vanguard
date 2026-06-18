#!/usr/bin/env python3
"""L4 Phase 2 PG-L4-4: L4 MILP 固定購入行キャッシュ生成."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_defensive_milp_optuna import DEFAULT_WARM_START_TRIAL as DEFAULT_PG7_TRIAL_NUMBER
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_OPTUNA_JSON,
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_OPTUNA_JSON,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PG7_OPTUNA_JSON,
    build_l4_milp_purchased_cache,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4 PG-L4-4 MILP 購入行キャッシュ生成")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--l4-standard-json", type=Path, default=DEFAULT_L4_STANDARD_OPTUNA_JSON)
    parser.add_argument("--l4-standard-trial", type=int, default=DEFAULT_L4_STANDARD_TRIAL_NUMBER)
    parser.add_argument("--l4-focus-json", type=Path, default=DEFAULT_L4_FOCUS_OPTUNA_JSON)
    parser.add_argument("--l4-focus-trial", type=int, default=DEFAULT_L4_FOCUS_TRIAL_NUMBER)
    parser.add_argument("--pg7-json", type=Path, default=DEFAULT_PG7_OPTUNA_JSON)
    parser.add_argument("--pg7-trial", type=int, default=DEFAULT_PG7_TRIAL_NUMBER)
    parser.add_argument("--max-races", type=int, default=0, help="1 window あたり最大レース数 (0=全件)")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    meta = build_l4_milp_purchased_cache(
        output_root=args.output_root,
        l4_standard_optuna_json=args.l4_standard_json,
        l4_standard_trial_number=args.l4_standard_trial,
        l4_focus_optuna_json=args.l4_focus_json,
        l4_focus_trial_number=args.l4_focus_trial,
        pg7_optuna_json=args.pg7_json,
        pg7_trial_number=args.pg7_trial,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        max_races_per_window=args.max_races,
    )
    print(json.dumps(meta, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4 MILP 購入キャッシュ生成に失敗", error=str(exc))
        sys.exit(1)
