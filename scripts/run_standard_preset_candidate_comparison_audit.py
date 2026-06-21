#!/usr/bin/env python3
"""標準プリセット候補 6 系 — 4961 窓統一比較性能監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import structlog

from vanguard.analysis.five_presets_performance_audit import PERFORMANCE_TEST_END, PERFORMANCE_TEST_START
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.standard_preset_candidate_comparison_audit import (
    DEFAULT_OUTPUT_JSON,
    DEFAULT_PG9_OPTUNA_JSON,
    DEFAULT_PG9_TRIAL_NUMBER,
    DEFAULT_WORK_ROOT,
    StandardPresetCandidateAuditConfig,
    run_standard_preset_candidate_comparison_audit,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="標準プリセット候補 6 系 · 2025-01-01〜2026-06-07 · 4961R 性能監査",
    )
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--oof-path", type=Path, default=V2C_CALIBRATED_OOF)
    parser.add_argument("--performance-test-start", default=PERFORMANCE_TEST_START)
    parser.add_argument("--performance-test-end", default=PERFORMANCE_TEST_END)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument("--pg9-optuna-json", type=Path, default=DEFAULT_PG9_OPTUNA_JSON)
    parser.add_argument("--pg9-trial-number", type=int, default=DEFAULT_PG9_TRIAL_NUMBER)
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--output-json", type=Path, default=DEFAULT_OUTPUT_JSON)
    parser.add_argument("--review-date", default=None)
    parser.add_argument("--run-id", default="standard_preset_candidate_4961")
    parser.add_argument("--review-id", default=None)
    parser.add_argument("--output-root", type=Path, default=Path("docs/review"))
    parser.add_argument("--skip-audit", action="store_true", help="review 出力を省略し JSON のみ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = StandardPresetCandidateAuditConfig(
        performance_test_start=args.performance_test_start,
        performance_test_end=args.performance_test_end,
        params_toml=args.params_toml,
        oof_path=args.oof_path,
        normalize_budget_jpy=int(args.normalize_budget_jpy),
        max_races_per_window=int(args.max_races_per_window),
        review_date=args.review_date,
        run_id=args.run_id,
        review_id=args.review_id,
        pg9_optuna_json=args.pg9_optuna_json,
        pg9_trial_number=int(args.pg9_trial_number),
        work_root=args.work_root,
        output_json=args.output_json,
    )
    result = run_standard_preset_candidate_comparison_audit(
        cfg=cfg,
        output_root=args.output_root,
        skip_audit_export=args.skip_audit,
    )
    if not args.skip_audit:
        review_md = result.review_dir / "review.md"
        if review_md.is_file():
            text = review_md.read_text(encoding="utf-8")
            text = text.replace(
                "# 完成済み五プリセット長期性能監査レビュー (完全版)",
                "# 標準プリセット候補 6 系比較性能監査レビュー (完全版)",
            )
            review_md.write_text(text, encoding="utf-8")
    print(json.dumps({"review_id": result.review_id, "review_dir": str(result.review_dir)}, ensure_ascii=False))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("標準プリセット候補比較監査に失敗", error=str(exc))
        sys.exit(1)
