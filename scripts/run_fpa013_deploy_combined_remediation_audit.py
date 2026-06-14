#!/usr/bin/env python3
"""FPA013: PG-7 + volume_v2 + ゲート組み合わせ性能監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_FOCUS_CONFIG,
    DEFAULT_REMEDIATION_CONFIG,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_PG7_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_TRIAL_NUMBER as DEFAULT_PG7_TRIAL_NUMBER,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_JOINT_GATES_OPTUNA_JSON,
    DEFAULT_JOINT_GATES_TRIAL_NUMBER,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PG3_GATE_TRIAL_NUMBER,
    DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
    DEFAULT_PG7_GATE_RECOVERY_JSON,
    DEFAULT_REVIEW_ROOT,
    DEFAULT_VOLUME_V2_OPTUNA_JSON,
    DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    FPA013_REVIEW_ID,
    FPA013B_REVIEW_ID,
    GateSource,
    run_fpa013_combined_remediation_audit,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA013 組み合わせ是正 3 系監査")
    parser.add_argument("--volume-v2-optuna-json", type=Path, default=DEFAULT_VOLUME_V2_OPTUNA_JSON)
    parser.add_argument("--volume-v2-trial", type=int, default=DEFAULT_VOLUME_V2_TRIAL_NUMBER)
    parser.add_argument("--pg7-optuna-json", type=Path, default=DEFAULT_PG7_OPTUNA_JSON)
    parser.add_argument("--pg7-trial", type=int, default=DEFAULT_PG7_TRIAL_NUMBER)
    parser.add_argument("--pg7-gate-recovery-json", type=Path, default=DEFAULT_PG7_GATE_RECOVERY_JSON)
    parser.add_argument("--pg7-gate-trial", type=int, default=None, help="守備ゲート trial (#64 等)")
    parser.add_argument("--pg3-volume-v2-optuna-json", type=Path, default=DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON)
    parser.add_argument("--pg3-gate-trial", type=int, default=DEFAULT_PG3_GATE_TRIAL_NUMBER)
    parser.add_argument(
        "--gate-source",
        choices=("pg3_volume_v2", "joint"),
        default="pg3_volume_v2",
        help="pg3_volume_v2=PG-3 #89 · joint=volume_v2_gates_joint_optuna",
    )
    parser.add_argument("--joint-gates-optuna-json", type=Path, default=DEFAULT_JOINT_GATES_OPTUNA_JSON)
    parser.add_argument("--joint-gates-trial", type=int, default=DEFAULT_JOINT_GATES_TRIAL_NUMBER)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--fixed-focus-config", type=Path, default=DEFAULT_FOCUS_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-output-root", type=Path, default=DEFAULT_REVIEW_ROOT)
    parser.add_argument("--review-id", default=None)
    parser.add_argument(
        "--refresh-milp",
        action="store_true",
        help="1 MILP パスで購入 CSV を再収集する",
    )
    parser.add_argument("--skip-audit", action="store_true", help="review 出力を省略し JSON のみ")
    return parser.parse_args()


def _resolve_gate_source(raw: str) -> GateSource:
    if raw == "joint":
        return "joint_v2_gates"
    return "pg3_volume_v2"


def main() -> None:
    args = _parse_args()
    gate_source = _resolve_gate_source(str(args.gate_source))
    review_id = (
        str(args.review_id)
        if args.review_id
        else (FPA013B_REVIEW_ID if gate_source == "joint_v2_gates" else FPA013_REVIEW_ID)
    )
    manifest = run_fpa013_combined_remediation_audit(
        volume_v2_optuna_json=args.volume_v2_optuna_json,
        volume_v2_trial_number=int(args.volume_v2_trial),
        pg7_optuna_json=args.pg7_optuna_json,
        pg7_trial_number=int(args.pg7_trial),
        pg7_gate_recovery_json=args.pg7_gate_recovery_json,
        pg3_volume_v2_optuna_json=args.pg3_volume_v2_optuna_json,
        pg3_gate_trial_number=int(args.pg3_gate_trial),
        gate_source=gate_source,
        joint_gates_optuna_json=args.joint_gates_optuna_json,
        joint_gates_trial_number=int(args.joint_gates_trial),
        pg7_gate_trial_number=int(args.pg7_gate_trial) if args.pg7_gate_trial is not None else None,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        fixed_focus_config_path=args.fixed_focus_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        review_output_root=args.review_output_root,
        review_id=review_id,
        skip_milp_recollect=not bool(args.refresh_milp),
        skip_audit_export=bool(args.skip_audit),
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA013 監査に失敗", error=str(exc))
        sys.exit(1)
