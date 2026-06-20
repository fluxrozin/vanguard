#!/usr/bin/env python3
"""フレーム統一パイプライン — Shadow 契約 Optuna → 選定 → Shadow BT 整合検証."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import structlog

logger = structlog.get_logger()

DEFAULT_SHADOW_OPTUNA_JSON = Path("artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Shadow 契約統一: Optuna → pick → Shadow BT")
    parser.add_argument("--trials", type=int, default=40)
    parser.add_argument("--roi-floor-pct", type=float, default=130.0)
    parser.add_argument("--run-id", type=str, default="pr_roi_balance_shadow_unified_pick")
    parser.add_argument("--shadow-optuna-json", type=Path, default=DEFAULT_SHADOW_OPTUNA_JSON)
    parser.add_argument("--skip-optuna", action="store_true")
    parser.add_argument("--skip-shadow-bt", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    if not args.skip_optuna:
        cmd = [
            "uv",
            "run",
            "python",
            "scripts/run_stage1_standard_pg8_shadow_optuna.py",
            "--trials",
            str(args.trials),
            "--roi-floor-pct",
            str(args.roi_floor_pct),
            "--output-json",
            str(args.shadow_optuna_json),
        ]
        logger.info("unified_shadow_optuna_start", command=" ".join(cmd))
        subprocess.run(cmd, check=True)

    if not args.shadow_optuna_json.is_file():
        msg = f"Shadow Optuna JSON が無い: {args.shadow_optuna_json}"
        raise FileNotFoundError(msg)

    if args.skip_shadow_bt:
        payload = json.loads(args.shadow_optuna_json.read_text(encoding="utf-8"))
        print(json.dumps(payload.get("best_pick", {}), ensure_ascii=False, indent=2))  # noqa: T201
        return

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/run_stage1_pr_roi_balance_pick_shadow_bt.py",
        "--source",
        "shadow-optuna",
        "--shadow-optuna-json",
        str(args.shadow_optuna_json),
        "--roi-floor-pct",
        str(args.roi_floor_pct),
        "--run-id",
        args.run_id,
    ]
    logger.info("unified_shadow_bt_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("フレーム統一パイプライン失敗", error=str(exc))
        sys.exit(1)
