#!/usr/bin/env python3
"""CAL-LIVE-1 WP-5: shadow pilot 観測ランナー."""

from __future__ import annotations

import structlog

from vanguard.analysis.cal_live_1_wp5_shadow_pilot_observation import run_cal_live_1_wp5_shadow_pilot_observation

logger = structlog.get_logger()


def main() -> None:
    artifact = run_cal_live_1_wp5_shadow_pilot_observation()
    verdict_raw = artifact.get("verdict", {})
    recommended_action = verdict_raw.get("recommended_action") if isinstance(verdict_raw, dict) else None
    logger.info(
        "WP-5 shadow pilot 観測完了",
        recommended_action=recommended_action,
        manifest_path=artifact.get("manifest_path"),
    )


if __name__ == "__main__":
    main()
