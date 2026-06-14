#!/usr/bin/env python3
"""deploy モデル期間別再学習のコスト見積."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_retrain_cost_estimate import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_RESCORE_CSV,
    run_deploy_retrain_cost_estimate,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="deploy 再学習コスト見積")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--rescore-csv", type=Path, default=DEFAULT_RESCORE_CSV)
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path("docs/review/20260614_stage1_deploy_retrain_cost_estimate/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, artifact: dict[str, object]) -> Path:
    conclusions = artifact.get("conclusions")
    conc = cast(dict[str, object], conclusions) if isinstance(conclusions, dict) else {}
    scenarios = artifact.get("scenarios")
    scenario_rows = scenarios if isinstance(scenarios, list) else []

    lines = [
        "# deploy モデル期間別再学習 — コスト見積",
        "",
        "- review_id: `20260614_stage1_deploy_retrain_cost_estimate`",
        f"- 生成: {artifact.get('generated_at')}",
        f"- JSON: `{artifact.get('json_path')}`",
        "",
        "## 0. 結論",
        "",
        f"- いちばん軽い次試行: **{conc.get('cheapest_next_experiment')}**",
        f"- L3 本格レーン: **{conc.get('l3_full_lane')}**",
        f"- 推奨カウンターファクト: **{conc.get('recommended_counterfactual')}** "
        f"(~{conc.get('recommended_wall_clock_hours')} h 機械 + {conc.get('recommended_human_touch_hours')} h 人手)",
        "",
        f"{conc.get('note')}",
        "",
        "## 1. シナリオ一覧",
        "",
        "| key | ラベル | 機械 h | 人手 h | 新 OOF |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for row in scenario_rows:
        if not isinstance(row, dict):
            continue
        row_dict = cast(dict[str, object], row)
        lines.append(
            f"| {row_dict.get('key')} | {row_dict.get('label')} | {row_dict.get('wall_clock_hours')} | "
            f"{row_dict.get('human_touch_hours')} | {row_dict.get('requires_new_oof')} |"
        )
    lines.extend(
        [
            "",
            "## 2. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-deploy-retrain-cost-estimate",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    artifact = run_deploy_retrain_cost_estimate(
        output_root=args.output_root,
        rescore_csv=args.rescore_csv,
    )
    review_path = _write_review(args.review_md, artifact)
    artifact["review_md_path"] = str(review_path)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        logger.error("再学習コスト見積に失敗", error=str(exc))
        sys.exit(1)
