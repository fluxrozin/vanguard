"""Phase R0 バッチ: 新 holdout 封印 · 母数確認."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.phase_r0_new_holdout_seal import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_r0_new_holdout_seal,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase R0 新 holdout 封印 · 母数確認")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--skip-settlement-export",
        action="store_true",
        help="DB 決済 export をスキップ (static supplement のみ)",
    )
    parser.add_argument(
        "--force-settlement-export",
        action="store_true",
        help="既存 settlement supplement を上書き export",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_r0_new_holdout_seal(
        json_path=args.json_path,
        md_path=args.md_path,
        export_settlement=not args.skip_settlement_export,
        force_settlement_export=args.force_settlement_export,
    )
    logger.info(
        "phase_r0_script_complete",
        json_path=str(args.json_path),
        md_path=str(args.md_path),
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed"),
    )


if __name__ == "__main__":
    main()
