#!/usr/bin/env python3
"""P3 — trial_presets shadow 観測ラウンド CLI."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_preset_trial_observation import (
    DEFAULT_L4_HYBRID_JSON,
    DEFAULT_MANIFEST,
    DEFAULT_STEADY_REMEDIATION,
    PresetTrialObservationConfig,
    preset_trial_observation_paths_for_round,
    run_preset_trial_observation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P3: trial_presets shadow 観測")
    parser.add_argument("--round", type=int, default=1, help="観察ラウンド番号")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--steady-remediation", type=Path, default=DEFAULT_STEADY_REMEDIATION)
    parser.add_argument("--l4-hybrid-json", type=Path, default=DEFAULT_L4_HYBRID_JSON)
    parser.add_argument("--json-path", type=Path, default=None)
    parser.add_argument("--md-path", type=Path, default=None)
    parser.add_argument("--prior-observation", type=Path, default=None)
    parser.add_argument("--steady-run-id", type=str, default=None)
    parser.add_argument("--skip-steady-bt", action="store_true")
    parser.add_argument("--skip-l4-refresh", action="store_true")
    parser.add_argument("--skip-live-collect", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    round_paths = preset_trial_observation_paths_for_round(args.round)
    artifact = run_preset_trial_observation(
        cfg=PresetTrialObservationConfig(
            observation_round=args.round,
            manifest_path=args.manifest_path,
            steady_remediation=args.steady_remediation,
            l4_hybrid_json=args.l4_hybrid_json,
            json_path=args.json_path or cast(Path, round_paths["json_path"]),
            md_path=args.md_path or cast(Path, round_paths["md_path"]),
            prior_observation=args.prior_observation or cast(Path | None, round_paths["prior_observation"]),
            skip_steady_bt=args.skip_steady_bt,
            skip_l4_refresh=args.skip_l4_refresh,
            skip_live_collect=args.skip_live_collect,
            steady_run_id=args.steady_run_id or cast(str, round_paths["steady_run_id"]),
        ),
    )
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("P3 trial 観測失敗", error=str(exc))
        sys.exit(1)
