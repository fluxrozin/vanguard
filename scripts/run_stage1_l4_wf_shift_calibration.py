#!/usr/bin/env python3
"""L4-WF-3 — 枠別 isotonic A/B + Decision 配線評価."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_l4_phase1_capability import DEFAULT_CACHE_ROOT
from vanguard.analysis.stage1_l4_wf_shift_calibration import (
    PIPELINE_WF3_REVIEW_ID,
    WORK_PACKAGE_WF3_ID,
    build_l4_wf_shift_wf3_paths,
    run_l4_wf_wf3_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-3 — 枠別 isotonic A/B + Decision 配線")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--cache-root", type=Path, default=DEFAULT_CACHE_ROOT)
    parser.add_argument("--skip-if-exists", action="store_true", help="manifest があるとき再実行をスキップ")
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_WF3_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    paths_raw = manifest.get("paths")
    paths = cast(dict[str, object], paths_raw) if isinstance(paths_raw, dict) else {}
    calib_raw = step_map.get("calibration_ab")
    calib = cast(dict[str, object], calib_raw) if isinstance(calib_raw, dict) else {}
    primary_raw = calib.get("primary_selection")
    primary = cast(dict[str, object], primary_raw) if isinstance(primary_raw, dict) else {}
    decision_raw = step_map.get("decision_wiring")
    decision = cast(dict[str, object], decision_raw) if isinstance(decision_raw, dict) else {}
    gates_raw = step_map.get("exit_gates")
    gates = cast(dict[str, object], gates_raw) if isinstance(gates_raw, dict) else {}

    gate1_raw = gates.get("gate1_rescore_failure_0pct")
    gate1 = cast(dict[str, object], gate1_raw) if isinstance(gate1_raw, dict) else {}
    gate1_pass = gate1.get("pass", "—")

    lines = [
        "# L4-WF-3 — 枠別 isotonic A/B + Decision 配線",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_WF3_REVIEW_ID}` |",
        f"| WP | `{WORK_PACKAGE_WF3_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        "- L4-WF-2 再スコア上で **3 系 isotonic A/B** を評価し、主系 focus の最良窓で校正 CSV を出力する",
        "- **Decision v0_2** を購入キャッシュへマージし ROI 参考比較を行う",
        "",
        "## 1. 校正選定 (focus)",
        "",
        f"- window: `{primary.get('window_key')}`",
        f"- 2025 ECE: {primary.get('year_2025_ece_pt')}",
        f"- 2025 EV1.25+ ROI %: {primary.get('year_2025_ev125_roi_pct')}",
        "",
        "## 2. Decision 配線",
        "",
        f"- status: {decision.get('status')}",
        f"- rows: {decision.get('decision_rows')}",
        "",
        "## 3. 出口ゲート(参考)",
        "",
        f"- rescore 0%: {gate1_pass}",
        "",
        "## 4. 主要パス",
        "",
        f"- calibrated_oof: `{paths.get('calibrated_csv')}`",
        f"- calibration_ab: `{paths.get('calibration_ab_json')}`",
        "",
        "## 5. 再現",
        "",
        "```bash",
        "uv run task analysis:stage1-l4-wf-shift-calibration",
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_l4_wf_shift_wf3_paths(work_root=args.work_root)
    manifest = run_l4_wf_wf3_pipeline(
        paths=paths,
        cache_root=args.cache_root,
        skip_if_manifest_exists=args.skip_if_exists,
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-WF-3 パイプラインに失敗", error=str(exc))
        sys.exit(1)
