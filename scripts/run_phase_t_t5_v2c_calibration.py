"""Phase T T5 v2c calibration on promoted v2a candidate."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    DEFAULT_CALIBRATED_OOF_ROOT,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF,
    run_and_save_v2c_calibration,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2c calibration")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_CALIBRATED_OOF_ROOT)
    parser.add_argument("--method", choices=["platt", "isotonic"], default="platt")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_and_save_v2c_calibration(
        oof_path=args.oof_path,
        json_path=args.json_path,
        md_path=args.md_path,
        output_root=args.output_root,
        method=args.method,
    )
    verdict = as_dict(artifact.get("v2c_verdict"))
    logger.info(
        "phase_t_t5_v2c_script_complete",
        verdict=verdict.get("verdict"),
        t_x1=as_dict(verdict.get("t_x1_re_eval")).get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
