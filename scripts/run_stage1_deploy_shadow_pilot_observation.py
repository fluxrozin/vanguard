#!/usr/bin/env python3
"""Stage1 deploy shadow pilot 定期観察 CLI."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_shadow_pilot_observation import (
    DEFAULT_FPA013_JSON,
    DEFAULT_FPA014_JSON,
    DEFAULT_MANIFEST,
    DeployShadowPilotObservationConfig,
    deploy_shadow_pilot_observation_paths_for_round,
    run_deploy_shadow_pilot_observation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage1 deploy shadow pilot 定期観察")
    parser.add_argument("--round", type=int, default=5, help="観察ラウンド番号")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--fpa014-json", type=Path, default=DEFAULT_FPA014_JSON)
    parser.add_argument("--fpa013-json", type=Path, default=DEFAULT_FPA013_JSON)
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    parser.add_argument("--prior-observation", type=Path, default=None)
    parser.add_argument(
        "--refresh-audit",
        action="store_true",
        help="skip-audit 監査タスクを先に実行してから比較する",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    round_paths = deploy_shadow_pilot_observation_paths_for_round(args.round)
    artifact = run_deploy_shadow_pilot_observation(
        cfg=DeployShadowPilotObservationConfig(
            observation_round=args.round,
            manifest_path=args.manifest_path,
            fpa014_json=args.fpa014_json,
            fpa013_json=args.fpa013_json,
            json_path=args.json_path or cast(Path, round_paths["json_path"]),
            md_path=args.md_path or cast(Path, round_paths["md_path"]),
            prior_observation=args.prior_observation or round_paths["prior_observation"],
            refresh_audit=args.refresh_audit,
        ),
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("deploy shadow pilot 観測失敗", error=str(exc))
        sys.exit(1)
