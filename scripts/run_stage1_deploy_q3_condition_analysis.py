#!/usr/bin/env python3
"""2025 Q3 集中赤字の条件別深掘り."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    DEFAULT_OOF_PATH,
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_REMEDIATION_CONFIG,
    run_q3_condition_deep_dive,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="2025 Q3 集中条件別深掘り")
    parser.add_argument("--oof-path", type=Path, default=DEFAULT_OOF_PATH)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--params-toml", type=Path, default=DEFAULT_PARAMS_TOML)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path("docs/review/20260614_stage1_deploy_q3_condition_analysis/review.md"),
    )
    parser.add_argument(
        "--skip-ticket-replay",
        action="store_true",
        help="キャッシュ CSV があれば MILP 再収集を省略",
    )
    return parser.parse_args()


def _write_review(path: Path, artifact: dict[str, object]) -> Path:
    conclusions = artifact.get("conclusions")
    conc = cast(dict[str, object], conclusions) if isinstance(conclusions, dict) else {}
    drivers = conc.get("primary_drivers")
    driver_lines = drivers if isinstance(drivers, list) else []

    lines = [
        "# 2025 Q3 集中赤字 — 条件別深掘り",
        "",
        "- review_id: `20260614_stage1_deploy_q3_condition_analysis`",
        f"- 生成: {artifact.get('generated_at')}",
        f"- OOF: `{artifact.get('oof_path')}`",
        f"- JSON: `{artifact.get('json_path')}`",
        "",
        "## 0. 結論",
        "",
        (
            f"- Q3 集中回収率: **{conc.get('q3_focus_recovery_rate_pct')}%** "
            f"(Q2: {conc.get('q2_focus_recovery_rate_pct')}%)"
        ),
        f"- Q3 vs Q2: **{conc.get('q3_vs_q2_delta_pt')} pt**",
        "",
    ]
    for item in driver_lines:
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            f"次アクション: {conc.get('recommended_next_step')}",
            "",
            "## 1. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-deploy-q3-condition-analysis",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    cache = args.output_root / "focus_purchased_v3_cache.csv"
    artifact = run_q3_condition_deep_dive(
        oof_path=args.oof_path,
        remediation_config_path=args.remediation_config,
        params_toml=args.params_toml,
        output_root=args.output_root,
        skip_ticket_replay=bool(args.skip_ticket_replay),
        purchased_cache=cache,
    )
    review_path = _write_review(args.review_md, artifact)
    artifact["review_md_path"] = str(review_path)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("Q3 条件深掘りに失敗", error=str(exc))
        sys.exit(1)
