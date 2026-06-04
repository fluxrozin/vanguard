"""Phase Q6 バッチ: 封印窓 BT · G-Q6."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_q6_holdout_gate import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_q6_holdout_batch,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase Q6 封印窓 BT · G-Q6")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--skip-eval-refresh",
        action="store_true",
        help="eval 窓正本レビュー再生成をスキップ (holdout BT のみ)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_q6_holdout_batch(
        json_path=args.json_path,
        md_path=args.md_path,
        skip_eval_refresh=args.skip_eval_refresh,
    )
    g_q6 = as_dict(artifact.get("g_q6"))
    logger.info(
        "phase_q6_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=g_q6.get("verdict"),
        proceed=artifact.get("proceed"),
    )


if __name__ == "__main__":
    main()
