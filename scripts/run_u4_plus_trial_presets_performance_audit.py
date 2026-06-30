"""U4 本番 3 + 試験 2 戦術の長期性能監査を実行する."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.u4_plus_trial_presets_performance_audit import (
    run_u4_plus_trial_presets_performance_audit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="U4 本番 3 + 試験 2 戦術 · 長期性能監査 (vNext-2 フルレビュー)",
    )
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--performance-test-start", default=PERFORMANCE_TEST_START)
    parser.add_argument("--performance-test-end", default=PERFORMANCE_TEST_END)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--remediation-config",
        type=Path,
        default=None,
        help="deploy joint 是正 JSON (省略時は FPA004 同様 remediation なし)",
    )
    parser.add_argument("--review-date", default=None, help="YYYYMMDD (default: 今日 UTC)")
    parser.add_argument("--review-id", default=None, help="review_id 全体")
    parser.add_argument("--run-id", default="fpa005", help="review_id 末尾の run_id")
    parser.add_argument("--output-root", type=Path, default=Path("docs/review"))
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = PerformanceAuditConfig(
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        max_races_per_window=int(args.max_races_per_window),
        review_date=args.review_date,
        run_id=args.run_id,
        lineup_mode="u4_plus_trial",
        remediation_config_path=args.remediation_config,
    )
    review_id = args.review_id
    if review_id is None:
        date_part = cfg.review_date or datetime.now(tz=UTC).strftime("%Y%m%d")
        review_id = f"{date_part}_u4_plus_trial_presets_performance_audit_{args.run_id}"
    result = run_u4_plus_trial_presets_performance_audit(
        cfg=cfg,
        output_root=args.output_root,
        review_id=review_id,
    )
    print(f"wrote {result.review_dir}")  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("U4+試験 5 戦術性能監査に失敗", error=str(exc))
        sys.exit(1)
