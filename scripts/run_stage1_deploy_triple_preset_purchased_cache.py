#!/usr/bin/env python3
"""PG-1.5: FPA009 パスで 3 系購入 CSV キャッシュを生成する."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    DEFAULT_OOF_PATH,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REMEDIATION_CONFIG,
    write_triple_preset_purchased_cache,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PG-1.5: 3 系購入 CSV キャッシュ (FPA009 パス)")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF_PATH)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--work-root",
        type=Path,
        default=None,
        help="MILP 再収集の作業ディレクトリ (省略時は output-root/_work_triple_preset_cache)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    manifest = write_triple_preset_purchased_cache(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        work_root=args.work_root,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201
    if not manifest.get("all_match"):
        msg = "FPA009 期待行数と不一致"
        raise ValueError(msg)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("3 系購入キャッシュ生成に失敗", error=str(exc))
        sys.exit(1)
