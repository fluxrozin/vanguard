#!/usr/bin/env python3
"""CAL-LIVE-1 WP-5: shadow pilot 観測ランナー."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.cal_live_1_wp5_shadow_pilot_observation import (
    DEFAULT_JSON,
    DEFAULT_MANIFEST,
    run_cal_live_1_wp5_shadow_pilot_observation,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="CAL-LIVE-1 WP-5 shadow pilot 観測")
    parser.add_argument("--round", type=int, default=1, dest="observation_round", help="観測ラウンド番号")
    parser.add_argument(
        "--race-dates",
        nargs="+",
        default=["2026-07-04", "2026-07-05"],
        help="観測対象の開催日 (YYYY-MM-DD)",
    )
    parser.add_argument("--json-path", type=Path, default=None, help="出力 JSON パス")
    parser.add_argument("--manifest-path", type=Path, default=DEFAULT_MANIFEST, help="manifest パス")
    parser.add_argument("--max-workers", type=int, default=4, help="並列ワーカー数")
    args = parser.parse_args()

    json_path = args.json_path
    if json_path is None:
        if args.observation_round == 1:
            json_path = DEFAULT_JSON
        else:
            json_path = Path(
                f"artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_round{args.observation_round}.json"
            )

    artifact = run_cal_live_1_wp5_shadow_pilot_observation(
        race_dates=tuple(args.race_dates),
        json_path=json_path,
        manifest_path=args.manifest_path,
        max_workers=args.max_workers,
        observation_round=args.observation_round,
    )
    verdict_raw = artifact.get("verdict", {})
    recommended_action = verdict_raw.get("recommended_action") if isinstance(verdict_raw, dict) else None
    logger.info(
        "WP-5 shadow pilot 観測完了",
        observation_round=args.observation_round,
        recommended_action=recommended_action,
        manifest_path=artifact.get("manifest_path"),
        json_path=str(json_path),
    )


if __name__ == "__main__":
    main()
