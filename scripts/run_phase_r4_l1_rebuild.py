"""Phase R4 バッチ: L1 校正第3ラウンド · 特徴量監査."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_r4_l1_rebuild import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_R1_JSON,
    run_phase_r4_l1_rebuild,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R4 L1 校正第3ラウンド")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--r1-json", type=Path, default=DEFAULT_R1_JSON)
    parser.add_argument("--skip-pro-quint-backtest", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r4_l1_rebuild(
        json_path=args.json_path,
        md_path=args.md_path,
        with_pro_quint_backtest=not args.skip_pro_quint_backtest,
        r1_json=args.r1_json,
    )
    g_r4 = as_dict(artifact.get("g_r4"))
    logger.info(
        "phase_r4_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=g_r4.get("overall_verdict"),
        best_method=g_r4.get("best_method"),
    )


if __name__ == "__main__":
    main()
