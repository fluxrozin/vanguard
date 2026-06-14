#!/usr/bin/env python3
"""deploy Stage1 校正 (L4) 期間別診断を実行する."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_deploy_calibration import DEFAULT_COMPARISON_END, DEFAULT_COMPARISON_START
from vanguard.analysis.stage1_deploy_calibration_diagnostics import (
    DEFAULT_INPUT_PATH,
    DEFAULT_OUTPUT_ROOT,
    run_deploy_calibration_diagnostics,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="deploy Stage1 L4 期間別校正診断")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_PATH)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--comparison-start", default=DEFAULT_COMPARISON_START)
    parser.add_argument("--comparison-end", default=DEFAULT_COMPARISON_END)
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path("artifacts/monitoring/stage1_deploy_calibration_diagnostics/review_summary.md"),
        help="診断サマリー Markdown 出力先 (docs/review の正本は手動維持)",
    )
    return parser.parse_args()


def _write_review_markdown(path: Path, artifact: dict[str, Any]) -> Path:
    drift_raw = artifact.get("period_calibration_drift")
    drift = drift_raw if isinstance(drift_raw, dict) else {}
    drift_summary_raw = drift.get("drift_summary")
    drift_summary: dict[str, Any] = drift_summary_raw if isinstance(drift_summary_raw, dict) else {}
    conclusions_raw = artifact.get("conclusions")
    conclusions: dict[str, Any] = conclusions_raw if isinstance(conclusions_raw, dict) else {}
    recal_raw = artifact.get("recalibration_scenarios")
    recal: dict[str, Any] = recal_raw if isinstance(recal_raw, dict) else {}

    lines = [
        "# deploy Stage1 校正 (L4) 期間別診断",
        "",
        f"- 生成: {artifact.get('generated_at')}",
        f"- 比較期間: {artifact.get('comparison_period')}",
        f"- 入力: `{artifact.get('input_path')}`",
        f"- JSON: `{artifact.get('json_path')}`",
        "",
        "## 1. 2025 vs 2026 校正ドリフト",
        "",
        "| 指標 | 値 |",
        "| --- | ---: |",
        f"| ECE delta (2026-2025) [pt] | {drift_summary.get('ece_pt_delta_2026_minus_2025')} |",
        f"| 高確率 bin gap 2025 [pt] | {drift_summary.get('high_bin_gap_pt_2025')} |",
        f"| 高確率 bin gap 2026 [pt] | {drift_summary.get('high_bin_gap_pt_2026')} |",
        f"| ドリフト有意 | {conclusions.get('period_drift_detected')} |",
        "",
        "## 2. EV 帯 1.25+ フラット買い (参考)",
        "",
        "| 期間 | 回収率 % | 校正 gap pt |",
        "| --- | ---: | ---: |",
    ]
    lines.append(f"| 2025年 | {conclusions.get('ev_band_125_roi_year_2025_pct')} | (JSON 参照) |")
    lines.append(f"| 2026 YTD | {conclusions.get('ev_band_125_roi_year_2026_ytd_pct')} | (JSON 参照) |")
    best_2025 = recal.get("best_ece_scenario_year_2025")
    best_2026 = recal.get("best_ece_scenario_year_2026_ytd")
    improves = conclusions.get("recalibration_improves_2025_ece")
    lines.extend(
        [
            "",
            "## 3. 再学習窓カウンターファクト",
            "",
            f"- 2025 ECE 最良: `{best_2025}`",
            f"- 2026 YTD ECE 最良: `{best_2026}`",
            f"- 2025 ECE 改善 (baseline 超): `{improves}`",
            "",
            "## 4. 次アクション",
            "",
            str(conclusions.get("recommended_next_step")),
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    artifact = run_deploy_calibration_diagnostics(
        input_path=args.input,
        output_root=args.output_root,
        comparison_start=str(args.comparison_start),
        comparison_end=str(args.comparison_end),
    )
    review_path = _write_review_markdown(args.review_md, artifact)
    artifact["review_md_path"] = str(review_path)
    print(json.dumps(artifact, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("deploy L4 診断に失敗", error=str(exc))
        sys.exit(1)
