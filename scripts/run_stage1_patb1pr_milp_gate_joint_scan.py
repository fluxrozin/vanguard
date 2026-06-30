#!/usr/bin/env python3
"""PATB-1PR WP-3: MILP trial x gate7d joint スキャン."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_milp_purchased_cache import DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT
from vanguard.analysis.stage1_patb1pr_milp_gate_joint_scan import (
    DEFAULT_GATE_TRIALS,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PATB1PR_GATE7D_JSON,
    Patb1prJointScanConfig,
    rank_milp_trials_by_proxy_pr,
    resolve_milp_v7_json,
    scan_patb1pr_milp_gate_joint,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PATB-1PR MILP x gate7d joint スキャン")
    parser.add_argument(
        "--swap-preset",
        type=str,
        choices=("standard", "focus"),
        default="standard",
        help="MILP 差し替え系 (l4_participation 向けは standard 推奨)",
    )
    parser.add_argument("--milp-v7-json", type=Path, default=None)
    parser.add_argument("--gate7d-json", type=Path, default=DEFAULT_PATB1PR_GATE7D_JSON)
    parser.add_argument(
        "--gate-trials",
        type=int,
        nargs="+",
        default=list(DEFAULT_GATE_TRIALS),
        help="評価する gate7d trial 番号 (既定: 3=PR-TUNE, 79=正本)",
    )
    parser.add_argument("--baseline-milp-trial", type=int, default=56)
    parser.add_argument("--top-n", type=int, default=15, help="proxy PR 上位 N + baseline をスキャン")
    parser.add_argument("--all-trials", action="store_true", help="v7 JSON 全 trial をスキャン")
    parser.add_argument("--milp-trials", type=int, nargs="+", default=None, help="明示 trial リスト")
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_L4_CACHE_ROOT)
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V3_OOF)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--no-resume", action="store_true", help="既存 JSON を無視して最初から")
    return parser.parse_args()


def _resolve_milp_trials(args: argparse.Namespace, milp_v7_json: Path) -> list[int]:
    if args.milp_trials is not None:
        return list(dict.fromkeys(args.milp_trials))
    if args.all_trials:
        payload = json.loads(milp_v7_json.read_text(encoding="utf-8"))
        trials = [
            int(row["trial"]) for row in payload.get("trial_summaries", []) if isinstance(row, dict) and "trial" in row
        ]
        if args.baseline_milp_trial not in trials:
            trials.append(args.baseline_milp_trial)
        return sorted(set(trials))
    ranked = rank_milp_trials_by_proxy_pr(
        milp_v7_json,
        include_trials=(args.baseline_milp_trial,),
    )
    top = ranked[: args.top_n]
    if args.baseline_milp_trial not in top:
        top.append(args.baseline_milp_trial)
    return top


def main() -> None:
    args = _parse_args()
    milp_v7_json = args.milp_v7_json or resolve_milp_v7_json(args.swap_preset)
    milp_trials = _resolve_milp_trials(args, milp_v7_json)
    config = Patb1prJointScanConfig(
        swap_preset=args.swap_preset,
        milp_v7_json=milp_v7_json,
        gate7d_json=args.gate7d_json,
        gate_trials=tuple(args.gate_trials),
        baseline_milp_trial=args.baseline_milp_trial,
        output_root=args.output_root,
    )
    manifest = scan_patb1pr_milp_gate_joint(
        config,
        milp_trials=milp_trials,
        l4_cache_root=args.cache_root,
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        resume=not args.no_resume,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("PATB-1PR MILP x gate joint スキャンに失敗", error=str(exc))
        sys.exit(1)
