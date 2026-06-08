"""Phase T T5 v2d band conditional residual ablation vs EXT-A."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2d_band_conditional_residual_ablation import (
    DEFAULT_CALIBRATED_OOF_ROOT,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF_ROOT,
    DEFAULT_TOML,
    run_phase_t_t5_v2d_band_conditional_residual_ablation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2d band conditional residual ablation")
    parser.add_argument(
        "--mode",
        choices=["preflight", "train", "evaluate", "full"],
        default="full",
    )
    parser.add_argument("--toml-path", type=Path, default=DEFAULT_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--oof-root", type=Path, default=DEFAULT_OOF_ROOT)
    parser.add_argument("--calibrated-oof-root", type=Path, default=DEFAULT_CALIBRATED_OOF_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t5_v2d_band_conditional_residual_ablation(
        mode=args.mode,
        toml_path=args.toml_path,
        json_path=args.json_path,
        md_path=args.md_path,
        oof_root=args.oof_root,
        calibrated_oof_root=args.calibrated_oof_root,
    )
    verdict = as_dict(artifact.get("ablation_verdict"))
    logger.info(
        "phase_t_t5_v2d_script_complete",
        mode=args.mode,
        status=artifact.get("ablation_status"),
        verdict=verdict.get("verdict"),
        promoted=verdict.get("promoted_candidate_id"),
    )


if __name__ == "__main__":
    main()
