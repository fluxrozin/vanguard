#!/usr/bin/env python3
"""PG-5: FPA016 ハイブリッド (#69 + 7d #21) 封印窓 · DSR/PBSR 評価."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_deploy_pg5_sealed_dsr_pbsr import (
    DEFAULT_HYBRID_OUTPUT_ROOT,
    DEFAULT_L4_CACHE_ROOT,
    run_stage1_deploy_pg5_evaluation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-5 ハイブリッド封印窓 · DSR/PBSR")
    parser.add_argument("--l4-cache-root", type=Path, default=DEFAULT_L4_CACHE_ROOT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_HYBRID_OUTPUT_ROOT)
    parser.add_argument("--evidence-md", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    result = run_stage1_deploy_pg5_evaluation(
        bundle_id="focus69_gate7d21_hybrid",
        l4_cache_root=args.l4_cache_root,
        output_root=args.output_root,
        evidence_md_path=args.evidence_md,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PG-5 ハイブリッド評価に失敗", error=str(exc))
        sys.exit(1)
