#!/usr/bin/env python3
"""PG-L4-5: FPA015+ L4 MILP + PG-L4-4 ゲート 3 系性能監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_fpa015_audit import (
    DEFAULT_L4_CACHE_ROOT,
    DEFAULT_L4_GATE_OUTPUT_ROOT,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REVIEW_ROOT,
    FPA015_REVIEW_ID,
    run_l4_fpa015_audit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-L4-5 FPA015+ L4 MILP ゲート 3 系監査")
    parser.add_argument("--l4-cache-root", type=Path, default=DEFAULT_L4_CACHE_ROOT)
    parser.add_argument("--l4-gate-output-root", type=Path, default=DEFAULT_L4_GATE_OUTPUT_ROOT)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-output-root", type=Path, default=DEFAULT_REVIEW_ROOT)
    parser.add_argument("--review-id", default=FPA015_REVIEW_ID)
    parser.add_argument("--skip-audit", action="store_true", help="review 出力を省略し JSON のみ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = run_l4_fpa015_audit(
        l4_cache_root=args.l4_cache_root,
        l4_gate_output_root=args.l4_gate_output_root,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        review_output_root=args.review_output_root,
        review_id=args.review_id,
        skip_audit_export=args.skip_audit,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA015 L4 監査に失敗", error=str(exc))
        sys.exit(1)
