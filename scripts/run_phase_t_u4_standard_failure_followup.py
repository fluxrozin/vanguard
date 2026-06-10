"""Phase T U4 標準失敗解剖 追加分解バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_standard_failure_followup import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_u4_standard_failure_followup,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U4 standard failure followup")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u4_standard_failure_followup(
        oof_path=args.oof_path,
        params_toml=args.params_toml,
        json_path=args.json_path,
        md_path=args.md_path,
        normalize_budget_jpy=args.normalize_budget_jpy,
    )
    verdict = artifact.get("focus_month_verdict") or {}
    logger.info(
        "phase_t_u4_standard_failure_followup_script_complete",
        status=artifact.get("status"),
        alert_months=verdict.get("calibration_alert_months"),
    )


if __name__ == "__main__":
    main()
