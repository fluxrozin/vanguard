#!/usr/bin/env python3
"""COMP-P2 WP-0: DEF-03 layer-3 manifest JSON を書き出す."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_comp_p1_archetype_manifest import DEFAULT_BASE_REMEDIATION
from vanguard.analysis.stage1_comp_p2_def03_layer3_manifest import (
    COMP_P2_DEF03_DEFINITIONS,
    DEFAULT_MANIFEST_PATH,
    write_comp_p2_def03_layer3_manifest,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="COMP-P2 DEF-03 layer-3 manifest 書き出し")
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--base-remediation-config", type=Path, default=DEFAULT_BASE_REMEDIATION)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_MANIFEST_PATH)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    write_comp_p2_def03_layer3_manifest(
        path=args.output_json,
        oof_path=args.oof_path,
        base_remediation_config=args.base_remediation_config,
    )
    print(  # noqa: T201
        json.dumps(
            {"manifest_path": str(args.output_json), "n_variants": len(COMP_P2_DEF03_DEFINITIONS)},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("COMP-P2 manifest 書き出しに失敗", error=str(exc))
        sys.exit(1)
