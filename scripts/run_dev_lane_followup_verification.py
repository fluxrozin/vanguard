"""DEV-1〜4 フォローアップ検証 CLI."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.dev_lane_followup_verification import (
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_OOF_PATH,
    P1_BT_JSON,
    P1_BT_MD,
    P4_OPT_REPLAY_ID,
    DevLaneFollowupConfig,
    run_dev_lane_followup_verification,
)
from vanguard.analysis.guardrail_multiplier import MVP_WEEKLY_DIR

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DEV-1〜4 フォローアップ検証 + AUD-6〜10 再 BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF_PATH)
    parser.add_argument("--monitoring-dir", type=Path, default=MVP_WEEKLY_DIR)
    parser.add_argument("--p4-replay-id", default=P4_OPT_REPLAY_ID)
    parser.add_argument("--optimization-trials", type=int, default=3)
    parser.add_argument("--skip-p4-optimization", action="store_true")
    parser.add_argument("--skip-p1-bt", action="store_true")
    parser.add_argument("--skip-p1-baseline-if-exists", action="store_true", default=True)
    parser.add_argument("--p1-bt-json", type=Path, default=P1_BT_JSON)
    parser.add_argument("--p1-bt-md", type=Path, default=P1_BT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    config = DevLaneFollowupConfig(
        oof_path=args.oof_path,
        json_path=args.json_path,
        md_path=args.md_path,
        monitoring_dir=args.monitoring_dir,
        run_p4_optimization=not args.skip_p4_optimization,
        optimization_trials=int(args.optimization_trials),
        rerun_p1_bt=not args.skip_p1_bt,
        skip_p1_baseline_if_exists=bool(args.skip_p1_baseline_if_exists),
        p1_bt_json=args.p1_bt_json,
        p1_bt_md=args.p1_bt_md,
        p4_replay_id=str(args.p4_replay_id),
    )
    artifact = run_dev_lane_followup_verification(config=config)
    logger.info(
        "dev_lane_followup_script_complete",
        verdict=artifact.get("verdict"),
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
