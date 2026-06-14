#!/usr/bin/env python3
"""deploy Stage1 専用校正器を fit する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_calibration import (
    DEFAULT_COMPARISON_END,
    DEFAULT_COMPARISON_START,
    build_deploy_calibrated_audit_csv,
    run_deploy_calibration_fit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="deploy Stage1 専用校正器 fit")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv"),
        help="deploy 再スコア済み CSV",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit"),
        help="校正済み CSV / joblib 出力先",
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_calibration_20260614.json"),
        help="評価 JSON 出力先",
    )
    parser.add_argument("--comparison-start", type=str, default=DEFAULT_COMPARISON_START)
    parser.add_argument("--comparison-end", type=str, default=DEFAULT_COMPARISON_END)
    parser.add_argument(
        "--skip-full-fit",
        action="store_true",
        help="比較評価のみ行い joblib 全量 fit を省略する",
    )
    parser.add_argument(
        "--write-audit-csv",
        action="store_true",
        help="性能監査用 CSV (calibrated_score 列) を同時出力する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_deploy_calibration_fit(
        input_path=args.input,
        output_root=args.output_root,
        json_path=args.json_path,
        comparison_start=args.comparison_start,
        comparison_end=args.comparison_end,
        fit_full_data=not args.skip_full_fit,
    )
    audit_csv = None
    if args.write_audit_csv:
        audit_path = args.output_root / "oof_deploy_calibrated_v2_for_audit.csv"
        build_deploy_calibrated_audit_csv(
            src_path=args.output_root / "oof_deploy_rescore_calibrated.csv",
            dst_path=audit_path,
        )
        audit_csv = str(audit_path)
    summary = {
        "selected_method": artifact["selected_method"],
        "comparison": artifact["comparison_foldwise_calibrated"],
        "raw_deploy_comparison": artifact["selection"]["selected"]["raw_deploy"],
        "calibrated_csv": artifact["calibrated_csv"],
        "calibrator_path": artifact["calibrator_path"],
        "audit_csv": audit_csv,
        "json_path": str(args.json_path),
    }
    logger.info("deploy_calibration_summary", **{k: v for k, v in summary.items() if k != "comparison"})
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    main()
