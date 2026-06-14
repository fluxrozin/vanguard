#!/usr/bin/env python3
"""FPA012: PG-3 購入後ゲート #200 適用 + v3 OOF 3 系性能監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import (
    DEFAULT_CACHE_ROOT,
    DEFAULT_OPTUNA_JSON,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REVIEW_ROOT,
    DEFAULT_TRIAL_NUMBER,
    FPA012_REVIEW_ID,
    run_fpa012_postpurchase_gates_audit,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import DEFAULT_REMEDIATION_CONFIG

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA012 deploy 購入後ゲート 3 系監査")
    parser.add_argument("--optuna-json", type=Path, default=DEFAULT_OPTUNA_JSON)
    parser.add_argument("--trial-number", type=int, default=DEFAULT_TRIAL_NUMBER)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_CACHE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-output-root", type=Path, default=DEFAULT_REVIEW_ROOT)
    parser.add_argument("--review-id", default=FPA012_REVIEW_ID)
    parser.add_argument(
        "--refresh-milp",
        action="store_true",
        help="PG-1.5 パスで MILP 再収集してから監査する",
    )
    parser.add_argument("--skip-audit", action="store_true", help="review 出力を省略し JSON のみ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = run_fpa012_postpurchase_gates_audit(
        optuna_json_path=args.optuna_json,
        trial_number=int(args.trial_number),
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        cache_root=args.cache_root,
        output_root=args.output_root,
        review_output_root=args.review_output_root,
        review_id=str(args.review_id),
        skip_milp_replay=not bool(args.refresh_milp),
        skip_audit_export=bool(args.skip_audit),
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA012 監査に失敗", error=str(exc))
        sys.exit(1)
