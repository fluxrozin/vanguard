"""Phase T T6 — T-30 オッズ軌道特徴 (t2〜t6) ablation."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t6_odds_trajectory_features_t30_ablation import (
    DEFAULT_CALIBRATED_OOF_ROOT,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF_ROOT,
    DEFAULT_TOML,
    run_phase_t_t6_odds_trajectory_features_t30_ablation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6 odds trajectory t2-t6 ablation vs v2c")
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
    artifact = run_phase_t_t6_odds_trajectory_features_t30_ablation(
        mode=args.mode,
        toml_path=args.toml_path,
        json_path=args.json_path,
        md_path=args.md_path,
        oof_root=args.oof_root,
        calibrated_oof_root=args.calibrated_oof_root,
    )
    verdict = as_dict(artifact.get("ablation_verdict"))
    logger.info(
        "phase_t_t6_trajectory_script_complete",
        mode=args.mode,
        status=artifact.get("ablation_status"),
        verdict=verdict.get("verdict"),
        promoted=verdict.get("promoted_candidate_id"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
