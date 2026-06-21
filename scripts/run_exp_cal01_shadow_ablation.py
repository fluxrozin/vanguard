#!/usr/bin/env python3
"""EXP-CAL-01 shadow ablation CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.stage1_cal01_shadow_ablation import (
    Cal01ShadowAblationConfig,
    run_cal01_shadow_ablation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="EXP-CAL-01: deploy 校正 shadow ablation")
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    defaults = Cal01ShadowAblationConfig()
    cfg = Cal01ShadowAblationConfig(
        json_path=args.json_path or defaults.json_path,
        md_path=args.md_path or defaults.md_path,
    )
    artifact = run_cal01_shadow_ablation(cfg=cfg)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("CAL-01 shadow ablation に失敗", error=str(exc))
        sys.exit(1)
