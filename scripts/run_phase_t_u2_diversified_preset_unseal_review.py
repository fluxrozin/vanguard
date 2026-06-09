"""Phase T U2 — 分散プリセット Q4 封印解除レビュー実行."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_u2_diversified_preset_unseal_review import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_t_u2_diversified_preset_unseal_review,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T U2 diversified preset Q4 unseal review")
    parser.add_argument("--mode", choices=["preflight", "report"], default="report")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_u2_diversified_preset_unseal_review(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
    )
    decision = as_dict(artifact.get("decision"))
    q4 = as_dict(decision.get("q4_seal"))
    logger.info(
        "u2_unseal_review_cli_complete",
        mode=args.mode,
        status=artifact.get("status"),
        q4_decision=q4.get("decision"),
        remove_sealed=q4.get("remove_from_Q4_SEALED_TACTICS"),
    )


if __name__ == "__main__":
    main()
