"""Phase T T6-B limited backtest for Release B experimental gate."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t6b_limited_backtest import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OUTPUT_ROOT,
    EXT_A_CALIBRATED_OOF_ROOT,
    run_phase_t_t6b_limited_backtest,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase T T6-B limited backtest")
    parser.add_argument("--mode", choices=["preflight", "evaluate", "full"], default="full")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--oof-root", type=Path, default=EXT_A_CALIBRATED_OOF_ROOT)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_t_t6b_limited_backtest(
        mode=args.mode,
        json_path=args.json_path,
        md_path=args.md_path,
        output_root=args.output_root,
        oof_root=args.oof_root,
    )
    release = as_dict(artifact.get("release_b_decision"))
    logger.info(
        "phase_t_t6b_script_complete",
        mode=args.mode,
        status=artifact.get("bt_status"),
        t_x2=as_dict(artifact.get("t_x2")).get("verdict"),
        t_x3=as_dict(artifact.get("t_x3")).get("verdict"),
        release_b=release.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
