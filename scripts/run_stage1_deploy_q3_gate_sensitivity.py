#!/usr/bin/env python3
"""2025 Q3 オッズ帯 · 月次ゲート感度試算."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_q3_gate_sensitivity import (
    DEFAULT_OUTPUT_ROOT,
    DEFAULT_PURCHASED_CACHE,
    run_q3_gate_sensitivity,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Q3 ゲート感度試算")
    parser.add_argument("--purchased-cache", type=Path, default=DEFAULT_PURCHASED_CACHE)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path("docs/review/20260614_stage1_deploy_q3_gate_sensitivity/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, artifact: dict[str, object]) -> Path:
    conclusions = artifact.get("conclusions")
    conc = cast(dict[str, object], conclusions) if isinstance(conclusions, dict) else {}
    rec_raw = conc.get("recommended_scenario")
    rec = cast(dict[str, object], rec_raw) if isinstance(rec_raw, dict) else {}
    scenarios = artifact.get("scenarios")
    scenario_rows = scenarios if isinstance(scenarios, list) else []
    baseline = artifact.get("fpa009_baseline")
    fpa009 = cast(dict[str, object], baseline) if isinstance(baseline, dict) else {}

    lines = [
        "# 2025 Q3 ゲート感度試算",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        "| review_id | `20260614_stage1_deploy_q3_gate_sensitivity` |",
        f"| 生成 | {artifact.get('generated_at')} |",
        "| 方法 | 購入後カウンターファクト (モデル不変) |",
        f"| JSON | `{artifact.get('json_path')}` |",
        "",
        "## 0. 結論",
        "",
        f"- 推奨シナリオ: **{rec.get('label')}** (`{rec.get('key')}`)",
        f"- 2025通年: **{rec.get('year_2025_recovery_rate_pct')}%** · "
        f"Q3 Δ: **{rec.get('q3_vs_fpa009_delta_pt')} pt** · "
        f"全体: **{rec.get('overall_recovery_rate_pct')}%**",
        f"- 次: {rec.get('recommended_next_step')}",
        "",
        "## 1. シナリオ比較 (主要スライス)",
        "",
        "| シナリオ | 全体 % | 2025通年 % | Q3 % | Q3 Δ pt | 除外点数 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in scenario_rows:
        if not isinstance(row, dict):
            continue
        r = cast(dict[str, object], row)
        slices = r.get("slices")
        slice_list = slices if isinstance(slices, list) else []
        by_id = {
            cast(dict[str, object], s).get("slice_id"): cast(dict[str, object], s)
            for s in slice_list
            if isinstance(s, dict)
        }
        overall = (by_id.get("overall") or {}).get("recovery_rate_pct")
        y2025 = (by_id.get("year_2025") or {}).get("recovery_rate_pct")
        q3 = (by_id.get("q_2025_q3") or {}).get("recovery_rate_pct")
        lines.append(
            f"| {r.get('label')} | "
            f"{overall if overall is not None else '—'} | "
            f"{y2025 if y2025 is not None else '—'} | "
            f"{q3 if q3 is not None else '—'} | "
            f"{r.get('q3_vs_fpa009_delta_pt') if r.get('q3_vs_fpa009_delta_pt') is not None else '—'} | "
            f"{r.get('bets_removed_vs_baseline')} |"
        )

    lines.extend(
        [
            "",
            "## 2. FPA009 基準",
            "",
            f"- 全体: {fpa009.get('overall_recovery_rate_pct')}%",
            f"- 2025通年: {fpa009.get('year_2025_recovery_rate_pct')}%",
            f"- Q3: {fpa009.get('q_2025_q3_recovery_rate_pct')}%",
            "",
            "## 3. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-deploy-q3-gate-sensitivity",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    artifact = run_q3_gate_sensitivity(
        purchased_cache=args.purchased_cache,
        output_root=args.output_root,
    )
    review_path = _write_review(args.review_md, artifact)
    artifact["review_md_path"] = str(review_path)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("Q3 ゲート感度試算に失敗", error=str(exc))
        sys.exit(1)
