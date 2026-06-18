#!/usr/bin/env python3
"""FPA016: L4 Phase 3 3 系組み合わせ横並び監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_l4_fpa016_combo_audit import (
    DEFAULT_FPA015_OUTPUT_ROOT,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REVIEW_ROOT,
    FPA016_REVIEW_ID,
    run_l4_fpa016_combo_audit,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import DEFAULT_FPA015_BASELINE_JSON

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="FPA016 L4 Phase 3 組み合わせ横並び監査")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--review-output-root", type=Path, default=DEFAULT_REVIEW_ROOT)
    parser.add_argument("--review-id", type=str, default=FPA016_REVIEW_ID)
    parser.add_argument("--fpa015-output-root", type=Path, default=DEFAULT_FPA015_OUTPUT_ROOT)
    parser.add_argument("--fpa015-baseline-json", type=Path, default=DEFAULT_FPA015_BASELINE_JSON)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="既存 JSON を無視して各 variant を再実行する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = run_l4_fpa016_combo_audit(
        output_root=args.output_root,
        review_output_root=args.review_output_root,
        review_id=args.review_id,
        fpa015_output_root=args.fpa015_output_root,
        fpa015_baseline_json=args.fpa015_baseline_json,
        refresh=args.refresh,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("FPA016 組み合わせ監査に失敗", error=str(exc))
        sys.exit(1)
