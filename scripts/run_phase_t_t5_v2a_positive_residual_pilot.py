"""Phase T T5 v2a pilot: 正残差検出 — preflight / train / evaluate / full."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF_ROOT,
    DEFAULT_TOML,
    run_phase_t_t5_v2a_positive_residual_pilot,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 v2a positive residual pilot")
    parser.add_argument(
        "--mode",
        choices=["preflight", "train", "evaluate", "full"],
        default="full",
        help="preflight のみ / 学習のみ / 評価のみ / 一括",
    )
    parser.add_argument("--toml-path", type=Path, default=DEFAULT_TOML)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--oof-root", type=Path, default=DEFAULT_OOF_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t5_v2a_positive_residual_pilot(
        mode=args.mode,
        toml_path=args.toml_path,
        json_path=args.json_path,
        md_path=args.md_path,
        oof_root=args.oof_root,
    )
    verdict = as_dict(artifact.get("v2a_verdict"))
    logger.info(
        "phase_t_t5_v2a_script_complete",
        mode=args.mode,
        status=artifact.get("pilot_status"),
        verdict=verdict.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
