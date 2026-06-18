#!/usr/bin/env python3
"""L4-WF-5 — 新 OOF 上 MILP/ゲート Tier S 再監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_l4_fpa015_audit import DEFAULT_L4_GATE_OUTPUT_ROOT
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import DEFAULT_FPA015_BASELINE_JSON
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT
from vanguard.analysis.stage1_l4_wf_shift_tier_s_audit import (
    PIPELINE_WF5_REVIEW_ID,
    WF5_VARIANT_ORDER,
    WORK_PACKAGE_WF5_ID,
    build_l4_wf_shift_wf5_paths,
    run_l4_wf_wf5_pipeline,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-5 — Tier S 再監査")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--l4-gate-output-root", type=Path, default=DEFAULT_L4_GATE_OUTPUT_ROOT)
    parser.add_argument("--fpa015-baseline-json", type=Path, default=DEFAULT_FPA015_BASELINE_JSON)
    parser.add_argument(
        "--variants",
        nargs="+",
        default=list(WF5_VARIANT_ORDER),
        help="評価する variant_id 一覧",
    )
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_WF5_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    audit_raw = step_map.get("tier_s_audit")
    audit = cast(dict[str, object], audit_raw) if isinstance(audit_raw, dict) else {}
    summary_raw = audit.get("summary")
    summary = cast(dict[str, object], summary_raw) if isinstance(summary_raw, dict) else {}
    variants_raw = audit.get("variants")
    variants = variants_raw if isinstance(variants_raw, list) else []

    lines = [
        "# L4-WF-5 — Tier S 再監査",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_WF5_REVIEW_ID}` |",
        f"| WP | `{WORK_PACKAGE_WF5_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        f"- tier_s pass 数: **{summary.get('tier_s_pass_count')}**",
        f"- 停止条件: **{summary.get('stop_condition')}**",
        "",
        "## 1. variant 結果",
        "",
        "| variant | Tier | tier_s |",
        "| --- | --- | --- |",
    ]
    for item in variants:
        if not isinstance(item, dict):
            continue
        row = cast(dict[str, object], item)
        lines.append(f"| {row.get('variant_id')} | {row.get('adoption_tier')} | {row.get('tier_s_pass')} |")
    lines.extend(
        [
            "",
            "## 2. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-l4-wf-shift-tier-s-audit",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_l4_wf_shift_wf5_paths(work_root=args.work_root)
    manifest = run_l4_wf_wf5_pipeline(
        paths=paths,
        l4_gate_output_root=args.l4_gate_output_root,
        fpa015_baseline_json=args.fpa015_baseline_json,
        variant_ids=tuple(args.variants),
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-WF-5 パイプラインに失敗", error=str(exc))
        sys.exit(1)
