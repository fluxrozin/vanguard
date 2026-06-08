"""Phase T T5 v2d calibration drift guard ablation CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2d_calibration_drift_guard_ablation import (
    DEFAULT_CALIBRATED_OOF_ROOT,
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t5_v2d_calibration_drift_guard_ablation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2d calibration drift guard ablation")
    parser.add_argument("--mode", choices=("preflight", "evaluate", "full"), default="full")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--calibrated-oof-root", type=Path, default=DEFAULT_CALIBRATED_OOF_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t5_v2d_calibration_drift_guard_ablation(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        calibrated_oof_root=args.calibrated_oof_root,
    )
    verdict = as_dict(artifact.get("ablation_verdict"))
    logger.info(
        "phase_t_t5_drift_guard_script_complete",
        mode=args.mode,
        status=artifact.get("ablation_status"),
        verdict=verdict.get("verdict"),
        promoted_method=verdict.get("promoted_calibration_method"),
    )


if __name__ == "__main__":
    main()
