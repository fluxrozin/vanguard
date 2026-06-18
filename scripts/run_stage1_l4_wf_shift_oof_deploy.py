#!/usr/bin/env python3
"""L4-WF-2 — OOF/deploy 再生成 · 70 列整合ゲート."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_l4_wf_shift_oof_deploy import (
    PIPELINE_WF2_REVIEW_ID,
    WORK_PACKAGE_WF2_ID,
    build_l4_wf_shift_paths,
    run_l4_wf_wf2_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-2 — OOF/deploy 再生成 · 70 列ゲート")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--skip-rescore", action="store_true", help="再スコア済み CSV があるときゲートのみ")
    parser.add_argument("--no-resume", action="store_true", help="再スコアを先頭からやり直す")
    parser.add_argument(
        "--max-races",
        type=int,
        default=None,
        help="再スコア上限レース数 (スパイク用)",
    )
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_WF2_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    paths_raw = manifest.get("paths")
    paths = cast(dict[str, object], paths_raw) if isinstance(paths_raw, dict) else {}
    gates_raw = step_map.get("gates")
    gates = cast(dict[str, object], gates_raw) if isinstance(gates_raw, dict) else {}
    column_raw = gates.get("column_alignment_gate")
    column_gate = cast(dict[str, object], column_raw) if isinstance(column_raw, dict) else {}
    rescore_raw = gates.get("rescore_gate")
    rescore_gate = cast(dict[str, object], rescore_raw) if isinstance(rescore_raw, dict) else {}

    lines = [
        "# L4-WF-2 — OOF/deploy 再生成 · 70 列整合ゲート",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_WF2_REVIEW_ID}` |",
        f"| WP | `{WORK_PACKAGE_WF2_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        "- WF OOF に **deploy 再スコア列** を付与し、70 列整合 + 0% 失敗ゲートを評価する",
        "- 本番 `artifacts/models` は **触らない** — レーン models のみ使用",
        "",
        "## 1. ゲート",
        "",
        "| ゲート | pass | 詳細 |",
        "| --- | --- | --- |",
        f"| 70 列整合 | {column_gate.get('pass')} | "
        f"lane={column_gate.get('lane_n_columns')} · canon={column_gate.get('canonical_n_columns')} |",
        f"| rescore 0% | {rescore_gate.get('pass')} | "
        f"失敗行={rescore_gate.get('rescore_failure_rows')} / {rescore_gate.get('n_rows')} |",
        f"| **総合** | {gates.get('pass')} | — |",
        "",
        "## 2. 主要パス",
        "",
        f"- oof_deploy_rescore: `{paths.get('oof_deploy_rescore_csv')}`",
        f"- failures: `{paths.get('rescore_failures_json')}`",
        "",
        "## 3. 再現",
        "",
        "```bash",
        "uv run task analysis:stage1-l4-wf-shift-oof-deploy",
        "",
        "# 途中再開",
        "uv run task analysis:stage1-l4-wf-shift-oof-deploy",
        "",
        "# ゲートのみ",
        "uv run task analysis:stage1-l4-wf-shift-oof-deploy -- --skip-rescore",
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_l4_wf_shift_paths(work_root=args.work_root)
    manifest = run_l4_wf_wf2_pipeline(
        paths=paths,
        skip_rescore=args.skip_rescore,
        max_races=args.max_races,
        resume=not args.no_resume,
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("L4-WF-2 パイプラインに失敗", error=str(exc))
        sys.exit(1)
