"""Phase T U4 中穴設計バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_mid_range_design import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_TOML,
    run_phase_t_u4_mid_range_design,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U4 mid_range design")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--toml-path", type=Path, default=DEFAULT_TOML)
    parser.add_argument("--no-validation", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u4_mid_range_design(
        oof_path=args.oof_path,
        params_toml=args.params_toml,
        json_path=args.json_path,
        md_path=args.md_path,
        toml_path=args.toml_path,
        include_validation=not args.no_validation,
    )
    rec = as_dict(artifact.get("recommendation"))
    logger.info(
        "phase_t_u4_mid_range_design_script_complete",
        status=artifact.get("status"),
        primary=rec.get("primary_candidate"),
        validation_used=artifact.get("validation_used"),
    )


if __name__ == "__main__":
    main()
