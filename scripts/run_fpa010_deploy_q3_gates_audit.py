#!/usr/bin/env python3
"""FPA010: Q3 ゲート組込み + v3 OOF + MILP 再監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    build_performance_audit_artifact,
    export_performance_audit_package,
    format_performance_audit_command,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    DEFAULT_FPA010_REMEDIATION_CONFIG,
    DEFAULT_OUTPUT_ROOT,
    build_fpa010_remediation_config,
    run_deploy_joint_remediation,
    ticket_gate_params_to_dict,
)

logger = structlog.get_logger()

FPA010_REVIEW_ID = "20260614_u4_production_performance_audit_fpa010_deploy_q3_gates"
DEFAULT_BASE_CONFIG = DEFAULT_OUTPUT_ROOT / "deploy_remediation_config.json"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA010 deploy Q3 ゲート監査")
    parser.add_argument("--base-config", type=Path, default=DEFAULT_BASE_CONFIG)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_FPA010_REMEDIATION_CONFIG)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-id", default=FPA010_REVIEW_ID)
    parser.add_argument("--review-output-root", type=Path, default=Path("docs/review"))
    parser.add_argument("--skip-audit", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = build_fpa010_remediation_config(
        base_config_path=args.base_config,
        output_path=args.remediation_config,
        oof_path=args.oof_path,
    )
    joint = run_deploy_joint_remediation(
        oof_path=args.oof_path,
        baseline_oof_path=args.oof_path,
        params_toml=args.params_toml,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        normalize_budget_jpy=3000,
        output_root=args.output_root,
        skip_focus_search=True,
        remediation_config_path=args.remediation_config,
    )
    ticket_gates = cfg.focus.ticket_gates if cfg.focus is not None else None
    payload = {
        "fpa010_remediation_config": str(args.remediation_config),
        "ticket_gates": ticket_gate_params_to_dict(ticket_gates) if ticket_gates is not None else None,
        "joint": joint,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))  # noqa: T201

    if args.skip_audit:
        return

    audit_cfg = PerformanceAuditConfig(
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=3000,
        lineup_mode="u4_production",
        remediation_config_path=args.remediation_config,
    )
    review_id = str(args.review_id)
    review_dir = args.review_output_root / review_id
    command = format_performance_audit_command(lineup_mode=audit_cfg.lineup_mode, review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg)
    export_performance_audit_package(
        artifact=artifact,
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )
    logger.info("fpa010_audit_complete", review_dir=str(review_dir))


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA010 監査に失敗", error=str(exc))
        sys.exit(1)
