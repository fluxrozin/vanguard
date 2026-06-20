#!/usr/bin/env python3
"""段階2 Optuna + 段階3 Shadow BT を v3 OOF 復元後に実行する."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import structlog

logger = structlog.get_logger()

DEFAULT_V3_AUDIT = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv")
DEFAULT_OPTUNA_ROOT = Path("artifacts/monitoring/stage1_deploy_standard_volume_v2_pr_roi_balance")
DEFAULT_OPTUNA_JSON = DEFAULT_OPTUNA_ROOT / "pr_roi_balance_optuna_v3.json"
DEFAULT_REMEDIATION_EXPORT = "deploy_remediation_config_pr_roi_balance_optuna_pick.json"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="段階2+3: v3 Optuna → remediation 固定 → Shadow BT")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_V3_AUDIT)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OPTUNA_ROOT)
    parser.add_argument("--optuna-json", type=Path, default=DEFAULT_OPTUNA_JSON)
    parser.add_argument("--trials", type=int, default=40)
    parser.add_argument("--roi-floor-pct", type=float, default=130.0)
    parser.add_argument("--run-id", type=str, default="pr_roi_balance_optuna_pick")
    parser.add_argument("--skip-optuna", action="store_true")
    parser.add_argument("--skip-shadow-bt", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.oof_path.is_file():
        msg = f"v3 監査 OOF が無い: {args.oof_path}"
        raise FileNotFoundError(msg)

    if not args.skip_optuna:
        cmd = [
            "uv",
            "run",
            "python",
            "scripts/run_stage1_deploy_standard_volume_v2_optuna.py",
            "--oof-path",
            str(args.oof_path),
            "--output-root",
            str(args.output_root),
            "--trials",
            str(args.trials),
            "--remediation-export-name",
            DEFAULT_REMEDIATION_EXPORT,
        ]
        logger.info("stage2_optuna_start", command=" ".join(cmd))
        subprocess.run(cmd, check=True)
        produced = args.output_root / "standard_volume_v2_optuna.json"
        if produced.is_file() and not args.optuna_json.is_file():
            args.optuna_json.write_text(produced.read_text(encoding="utf-8"), encoding="utf-8")

    optuna_path = (
        args.optuna_json if args.optuna_json.is_file() else args.output_root / "standard_volume_v2_optuna.json"
    )
    if not optuna_path.is_file():
        msg = f"Optuna JSON が無い: {optuna_path}"
        raise FileNotFoundError(msg)

    if args.skip_shadow_bt:
        print(json.dumps({"optuna_json": str(optuna_path)}, ensure_ascii=False, indent=2))  # noqa: T201
        return

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/run_stage1_pr_roi_balance_pick_shadow_bt.py",
        "--source",
        "optuna",
        "--optuna-json",
        str(optuna_path),
        "--roi-floor-pct",
        str(args.roi_floor_pct),
        "--run-id",
        args.run_id,
    ]
    logger.info("stage3_shadow_bt_start", command=" ".join(cmd))
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("段階2+3 パイプライン失敗", error=str(exc))
        sys.exit(1)
