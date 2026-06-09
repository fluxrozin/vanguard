"""Phase T U0 — L1-1 / v2c / v2e 三モデル同一期間フル比較."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u0_three_model_full_comparison import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_REVIEW_MD,
    run_phase_t_u0_three_model_full_comparison,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U0 three-model full comparison")
    parser.add_argument(
        "--mode",
        choices=["preflight", "train", "evaluate", "full", "report"],
        default="full",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--review-md", type=Path, default=DEFAULT_REVIEW_MD)
    parser.add_argument("--retrain", action="store_true", help="既存 OOF があっても再学習する")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u0_three_model_full_comparison(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        review_md_path=args.review_md,
        retrain=args.retrain,
    )
    decision = as_dict(artifact.get("decision"))
    logger.info(
        "u0_three_model_script_complete",
        mode=args.mode,
        status=artifact.get("status"),
        recommendation=decision.get("recommendation"),
        race_id_alignment=artifact.get("race_id_alignment_verified"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
