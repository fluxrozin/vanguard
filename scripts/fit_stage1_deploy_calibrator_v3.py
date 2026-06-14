#!/usr/bin/env python3
"""deploy Stage1 pre-2026 学習窓校正 (v3) を fit する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_calibration import (
    DEFAULT_COMPARISON_END,
    DEFAULT_COMPARISON_START,
    PRE2026_TRAIN_END,
    run_deploy_pre2026_calibration_fit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="deploy Stage1 pre-2026 校正 v3 fit")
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
        help="校正済み CSV / joblib / 監査 CSV 出力先",
    )
    parser.add_argument(
        "--json-path",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_calibration_v3_pre2026.json"),
        help="評価 JSON 出力先",
    )
    parser.add_argument("--comparison-start", type=str, default=DEFAULT_COMPARISON_START)
    parser.add_argument("--comparison-end", type=str, default=DEFAULT_COMPARISON_END)
    parser.add_argument("--train-end", type=str, default=PRE2026_TRAIN_END)
    parser.add_argument("--train-start", type=str, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_deploy_pre2026_calibration_fit(
        input_path=args.input,
        output_root=args.output_root,
        json_path=args.json_path,
        comparison_start=args.comparison_start,
        comparison_end=args.comparison_end,
        train_start=args.train_start,
        train_end=args.train_end,
    )
    summary = {
        "calibration_version": artifact["calibration_version"],
        "train_rows": artifact["train_rows"],
        "comparison_pre2026_calibrated": artifact["comparison_pre2026_calibrated"],
        "audit_csv": artifact["audit_csv"],
        "json_path": str(args.json_path),
    }
    logger.info("deploy_pre2026_v3_summary", **summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    main()
