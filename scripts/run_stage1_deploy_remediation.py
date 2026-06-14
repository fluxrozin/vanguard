#!/usr/bin/env python3
"""deploy Stage1 校正後の joint 是正 (集中 Optuna/grid · 守備 diff · FPA007 監査)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    build_performance_audit_artifact,
    export_performance_audit_package,
    format_performance_audit_command,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V1_OOF,
    DEFAULT_CALIBRATED_V2_OOF,
    DEFAULT_MIN_ERI_CACHE_GRID,
    DEFAULT_OPTUNA_TRIALS,
    DEFAULT_OUTPUT_ROOT,
    SEALED_TEST_END,
    SEALED_TEST_START,
    TUNE_TEST_END,
    TUNE_TEST_START,
    run_deploy_joint_remediation,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="deploy Stage1 joint 是正 + FPA007 再監査")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_CALIBRATED_V2_OOF)
    parser.add_argument("--baseline-oof-path", type=Path, default=DEFAULT_CALIBRATED_V1_OOF)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--performance-test-start", default=PERFORMANCE_TEST_START)
    parser.add_argument("--performance-test-end", default=PERFORMANCE_TEST_END)
    parser.add_argument("--tune-test-start", default=TUNE_TEST_START)
    parser.add_argument("--tune-test-end", default=TUNE_TEST_END)
    parser.add_argument("--sealed-test-start", default=SEALED_TEST_START)
    parser.add_argument("--sealed-test-end", default=SEALED_TEST_END)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--focus-search-mode",
        choices=("optuna", "grid"),
        default="optuna",
        help="集中是正の探索方式 (既定: optuna)",
    )
    parser.add_argument("--optuna-trials", type=int, default=DEFAULT_OPTUNA_TRIALS)
    parser.add_argument("--optuna-seed", type=int, default=42)
    parser.add_argument(
        "--min-eri-cache",
        type=float,
        nargs="+",
        default=list(DEFAULT_MIN_ERI_CACHE_GRID),
        help="Optuna 用勝負 min_eri キャッシュ grid",
    )
    parser.add_argument("--max-races-per-window", type=int, default=0, help="0=全レース")
    parser.add_argument("--skip-focus-search", action="store_true")
    parser.add_argument("--remediation-config", type=Path, default=None)
    parser.add_argument("--skip-audit", action="store_true", help="FPA007 性能監査を省略")
    parser.add_argument(
        "--review-id",
        default="20260614_u4_production_performance_audit_fpa007_deploy_joint",
    )
    parser.add_argument("--review-output-root", type=Path, default=Path("docs/review"))
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    joint = run_deploy_joint_remediation(
        oof_path=args.oof_path,
        baseline_oof_path=args.baseline_oof_path,
        params_toml=args.params_toml,
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        output_root=args.output_root,
        skip_focus_search=bool(args.skip_focus_search),
        remediation_config_path=args.remediation_config,
        focus_search_mode=args.focus_search_mode,  # type: ignore[arg-type]
        optuna_trials=int(args.optuna_trials),
        optuna_seed=int(args.optuna_seed),
        min_eri_cache_grid=tuple(float(v) for v in args.min_eri_cache),
        tune_test_start=str(args.tune_test_start),
        tune_test_end=str(args.tune_test_end),
        sealed_test_start=str(args.sealed_test_start),
        sealed_test_end=str(args.sealed_test_end),
        max_races_per_window=int(args.max_races_per_window),
    )
    print(json.dumps(joint, ensure_ascii=False, indent=2, default=str))  # noqa: T201

    if args.skip_audit:
        return

    remediation_path = Path(str(joint["remediation_config_path"]))
    cfg = PerformanceAuditConfig(
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        lineup_mode="u4_production",
        remediation_config_path=remediation_path,
    )
    review_id = str(args.review_id)
    review_dir = args.review_output_root / review_id
    command = format_performance_audit_command(lineup_mode=cfg.lineup_mode, review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=cfg)
    export_performance_audit_package(
        artifact=artifact,
        coverage=coverage,
        cfg=cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )
    print(f"wrote {review_dir}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("deploy joint 是正に失敗", error=str(exc))
        sys.exit(1)
