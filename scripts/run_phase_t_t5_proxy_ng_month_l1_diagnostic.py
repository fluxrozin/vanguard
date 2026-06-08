"""Phase T proxy NG 月 L1 診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_proxy_ng_month_l1_diagnostic import (
    CALIBRATED_OOF,
    DEFAULT_JSON,
    DEFAULT_MD,
    RAW_EXT_A_OOF,
    run_and_save_proxy_ng_month_l1_diagnostic,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T proxy NG month L1 diagnostic")
    parser.add_argument("--raw-oof-path", type=Path, default=RAW_EXT_A_OOF)
    parser.add_argument("--calibrated-oof-path", type=Path, default=CALIBRATED_OOF)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_and_save_proxy_ng_month_l1_diagnostic(
        raw_oof_path=args.raw_oof_path,
        calibrated_oof_path=args.calibrated_oof_path,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    summary = as_dict(artifact.get("ng_vs_pass_summary"))
    logger.info(
        "phase_t_t5_proxy_ng_month_l1_diagnostic_script_complete",
        ng_months=summary.get("ng_months"),
        pass_months=summary.get("pass_months"),
        root_cause_count=len(artifact.get("root_cause") or []),
    )


if __name__ == "__main__":
    main()
