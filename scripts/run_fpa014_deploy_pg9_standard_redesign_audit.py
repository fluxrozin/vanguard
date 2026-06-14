#!/usr/bin/env python3
"""FPA014: PG-9 標準新設計 trial #7 性能監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_fpa014_pg9_standard_redesign_audit import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PG9_OPTUNA_JSON,
    DEFAULT_PG9_TRIAL_NUMBER,
    DEFAULT_REVIEW_ROOT,
    FPA014_REVIEW_ID,
    run_fpa014_pg9_standard_redesign_audit,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import DEFAULT_COMBINED_CACHE_ROOT
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA014 PG-9 標準新設計監査")
    parser.add_argument("--pg9-optuna-json", type=Path, default=DEFAULT_PG9_OPTUNA_JSON)
    parser.add_argument("--pg9-trial", type=int, default=DEFAULT_PG9_TRIAL_NUMBER)
    parser.add_argument("--combined-cache-root", type=Path, default=DEFAULT_COMBINED_CACHE_ROOT)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-output-root", type=Path, default=DEFAULT_REVIEW_ROOT)
    parser.add_argument("--review-id", default=FPA014_REVIEW_ID)
    parser.add_argument(
        "--refresh-milp",
        action="store_true",
        help="標準 MILP 購入行を再収集する",
    )
    parser.add_argument("--skip-audit", action="store_true", help="review 出力を省略し JSON のみ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = run_fpa014_pg9_standard_redesign_audit(
        pg9_optuna_json=args.pg9_optuna_json,
        pg9_trial_number=int(args.pg9_trial),
        combined_cache_root=args.combined_cache_root,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        review_output_root=args.review_output_root,
        review_id=str(args.review_id),
        skip_milp_recollect=not bool(args.refresh_milp),
        skip_audit_export=bool(args.skip_audit),
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA014 監査に失敗", error=str(exc))
        sys.exit(1)
