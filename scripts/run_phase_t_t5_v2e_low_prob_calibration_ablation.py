"""Phase T T5 v2e 低確率帯局所校正 ablation CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2e_low_prob_calibration_ablation import (
    DEFAULT_BT_JSON,
    DEFAULT_CALIBRATED_OOF_ROOT,
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_t5_v2e_low_prob_calibration_ablation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2e low-prob local calibration ablation")
    parser.add_argument("--mode", choices=("preflight", "evaluate", "full"), default="full")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--calibrated-oof-root", type=Path, default=DEFAULT_CALIBRATED_OOF_ROOT)
    parser.add_argument("--bt-json-path", type=Path, default=DEFAULT_BT_JSON)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t5_v2e_low_prob_calibration_ablation(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        calibrated_oof_root=args.calibrated_oof_root,
        bt_json_path=args.bt_json_path,
    )
    verdict = as_dict(artifact.get("ablation_verdict"))
    logger.info(
        "phase_t_v2e_script_complete",
        mode=args.mode,
        status=artifact.get("ablation_status"),
        verdict=verdict.get("verdict"),
        promoted_method=verdict.get("promoted_calibration_method"),
    )


if __name__ == "__main__":
    main()
