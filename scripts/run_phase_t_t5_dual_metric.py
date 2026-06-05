"""Phase T T5 バッチ: モデル指標評価 - preflight / train / evaluate / full."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t5_dual_metric import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF_ROOT,
    DEFAULT_TOML,
    run_phase_t_t5_dual_metric,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T5 dual metric eval")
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
    artifact = run_phase_t_t5_dual_metric(
        mode=args.mode,
        toml_path=args.toml_path,
        json_path=args.json_path,
        md_path=args.md_path,
        oof_root=args.oof_root,
    )
    t_x1 = as_dict(artifact.get("t_x1"))
    logger.info(
        "phase_t_t5_script_complete",
        mode=args.mode,
        status=artifact.get("t5_status"),
        t_x1=t_x1.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
