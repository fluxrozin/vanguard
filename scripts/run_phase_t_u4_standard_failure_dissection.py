"""Phase T U4 標準プリセット失敗解剖バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_standard_failure_dissection import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_u4_standard_failure_dissection,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U4 standard failure dissection")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u4_standard_failure_dissection(
        oof_path=args.oof_path,
        params_toml=args.params_toml,
        json_path=args.json_path,
        md_path=args.md_path,
        normalize_budget_jpy=args.normalize_budget_jpy,
    )
    logger.info(
        "phase_t_u4_standard_failure_dissection_script_complete",
        status=artifact.get("status"),
        hypotheses=len(artifact.get("hypotheses", [])),
    )


if __name__ == "__main__":
    main()
