#!/usr/bin/env python3
"""L4-WF-1 — Layer1 16 fold walk-forward 再学習."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_l4_wf_shift_retrain import (
    DEFAULT_TRAIN_CONFIG,
    DEFAULT_WORK_ROOT,
    PIPELINE_REVIEW_ID,
    WORK_PACKAGE_ID,
    build_l4_wf_shift_paths,
    run_l4_wf_wf1_pipeline,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-1 — Layer1 16 fold WF 再学習")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--config", type=Path, default=DEFAULT_TRAIN_CONFIG)
    parser.add_argument("--skip-train", action="store_true", help="学習済み models があるとき再開")
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    paths_raw = manifest.get("paths")
    paths = cast(dict[str, object], paths_raw) if isinstance(paths_raw, dict) else {}
    train_raw = step_map.get("train")
    train = cast(dict[str, object], train_raw) if isinstance(train_raw, dict) else {}

    lines = [
        "# L4-WF-1 — Layer1 16 fold walk-forward 再学習",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_REVIEW_ID}` |",
        f"| WP | `{WORK_PACKAGE_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        "| 見積 | ~40h 機械 (16 fold x ~2.5h) |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        "- L4-WF レーンの **Layer1 16 fold WF 再学習** を実行する",
        "- 本番 `artifacts/models` は **バックアップ後に復元** — レーン内 models のみ使用",
        "- OOF/deploy 70 列ゲートは **L4-WF-2** — 本番 TOML 自動反映 **禁止**",
        "",
        "## 1. 学習状態",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| status | {train.get('status', 'completed')} |",
        f"| n_folds | {train.get('n_folds', '—')} |",
        f"| fold_warning | {train.get('fold_warning') or '—'} |",
        f"| run_dir | `{train.get('run_dir', '—')}` |",
        "",
        "## 2. 主要パス",
        "",
        f"- work_root: `{paths.get('work_root')}`",
        f"- retrained_models: `{paths.get('retrained_models')}`",
        f"- predictions_csv: `{paths.get('predictions_csv')}`",
        "",
        "## 3. 再現",
        "",
        "```bash",
        "uv run task analysis:stage1-l4-wf-shift-retrain",
        "",
        "# 途中再開 (学習済み)",
        "uv run task analysis:stage1-l4-wf-shift-retrain -- --skip-train",
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_l4_wf_shift_paths(work_root=args.work_root)
    manifest = run_l4_wf_wf1_pipeline(
        paths=paths,
        config_path=args.config,
        skip_train=args.skip_train,
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("L4-WF-1 パイプラインに失敗", error=str(exc))
        sys.exit(1)
