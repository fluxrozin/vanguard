"""完成済みプリセット長期性能監査を実行する."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    format_performance_audit_command,
    run_five_presets_performance_audit,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.u4_production_lineup_audit import LineupMode

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="完成済みプリセット長期性能監査 (vNext-2 フルレビュー)")
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--performance-test-start", default=PERFORMANCE_TEST_START)
    parser.add_argument("--performance-test-end", default=PERFORMANCE_TEST_END)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--lineup",
        choices=("u4_production", "u4_plus_trial", "legacy_five"),
        default="u4_production",
        help="u4_production=標準+集中+守備 / u4_plus_trial=本番3+堅実+参戦L4 / legacy_five=旧5プリセット",
    )
    parser.add_argument("--review-date", default=None, help="YYYYMMDD (default: 今日 UTC)")
    parser.add_argument("--review-id", default=None, help="review_id 全体 (指定時は run-id を無視)")
    parser.add_argument("--run-id", default=None, help="review_id 末尾の run_id")
    parser.add_argument(
        "--remediation-config",
        type=Path,
        default=None,
        help="deploy joint 是正 JSON (U4 集中スロットに適用)",
    )
    parser.add_argument("--output-root", type=Path, default=Path("docs/review"))
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = PerformanceAuditConfig(
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        sealed_test_period=None,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        max_races_per_window=int(args.max_races_per_window),
        review_date=args.review_date,
        run_id=args.run_id,
        lineup_mode=cast(LineupMode, args.lineup),
        remediation_config_path=args.remediation_config,
    )
    if args.review_id:
        review_id = str(args.review_id)
        review_dir = args.output_root / review_id
        command = format_performance_audit_command(lineup_mode=cfg.lineup_mode, review_id=review_id)
        from vanguard.analysis.five_presets_performance_audit import (
            build_performance_audit_artifact,
            export_performance_audit_package,
        )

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
        return

    result = run_five_presets_performance_audit(cfg=cfg, output_root=args.output_root)
    print(f"wrote {result.review_dir}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("五プリセット性能監査に失敗", error=str(exc))
        sys.exit(1)
