"""Phase T U2 — 分散プリセット採用候補レビュー実行."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u2_diversified_preset_adoption_review import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_u2_diversified_preset_adoption_review,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U2 diversified preset adoption review")
    parser.add_argument(
        "--mode",
        choices=["preflight", "full", "report"],
        default="full",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u2_diversified_preset_adoption_review(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        max_races_per_window=args.max_races_per_window,
    )
    decision = as_dict(artifact.get("decision"))
    logger.info(
        "u2_adoption_review_complete",
        mode=args.mode,
        status=artifact.get("status"),
        primary_decision=as_dict(decision.get("primary_candidate")).get("decision"),
        unseal=as_dict(decision.get("q4_unseal_review")).get("should_start"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
