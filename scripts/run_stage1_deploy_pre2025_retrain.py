#!/usr/bin/env python3
"""pre-2025 単一窓 deploy 再学習パイプライン."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_pre2025_retrain import (
    DEFAULT_OOF_INPUT,
    DEFAULT_WORK_ROOT,
    FPA011_REVIEW_ID,
    PIPELINE_REVIEW_ID,
    build_pre2025_retrain_paths,
    run_pre2025_retrain_pipeline,
)

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="pre-2025 単一窓 deploy 再学習")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--oof-input", type=Path, default=DEFAULT_OOF_INPUT)
    parser.add_argument("--skip-train", action="store_true")
    parser.add_argument("--skip-rescore", action="store_true")
    parser.add_argument("--skip-calibration", action="store_true")
    parser.add_argument("--skip-diagnostics", action="store_true")
    parser.add_argument("--skip-audit", action="store_true")
    parser.add_argument(
        "--rescore-max-races",
        type=int,
        default=None,
        help="スパイク用 rescore 上限",
    )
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

    lines = [
        "# pre-2025 単一窓 deploy 再学習",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_REVIEW_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        f"| FPA011 | `{FPA011_REVIEW_ID}` |",
        "| 見積 | ~5.2 h 機械 + 2 h 人手 |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        "- pre-2025 (〜2024-12-31) 単一窓で Stage1 を再学習し、deploy 再スコア → v3 校正 → FPA011 監査まで実行する",
        "- 本番 `artifacts/models` は **バックアップ後に復元** — レーン内 models のみ使用",
        "- 採用判定は FPA011 監査後 — **本番反映は別判断**",
        "",
        "## 1. ステップ状態",
        "",
        "| ステップ | 状態 |",
        "| --- | --- |",
    ]
    for key in ("train", "rescore", "calibration", "diagnostics", "fpa011_audit"):
        block = step_map.get(key)
        status = (cast(dict[str, object], block).get("status") if isinstance(block, dict) else None) or "completed"
        lines.append(f"| {key} | {status} |")

    fpa011_raw = step_map.get("fpa011_audit")
    fpa011 = cast(dict[str, object], fpa011_raw) if isinstance(fpa011_raw, dict) else {}
    if fpa011.get("review_dir"):
        lines.extend(
            [
                "",
                f"FPA011 review: `{fpa011.get('review_dir')}`",
            ]
        )

    lines.extend(
        [
            "",
            "## 2. 主要パス",
            "",
            f"- work_root: `{paths.get('work_root')}`",
            f"- retrained_models: `{paths.get('retrained_models')}`",
            f"- audit_oof: `{paths.get('audit_oof_csv')}`",
            "",
            "## 3. 再現",
            "",
            "```bash",
            "uv run task analysis:stage1-deploy-pre2025-retrain",
            "",
            "# 途中再開 (学習済み)",
            "uv run task analysis:stage1-deploy-pre2025-retrain -- --skip-train",
            "```",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_pre2025_retrain_paths(work_root=args.work_root)
    manifest = run_pre2025_retrain_pipeline(
        paths=paths,
        oof_input=args.oof_input,
        skip_train=args.skip_train,
        skip_rescore=args.skip_rescore,
        skip_calibration=args.skip_calibration,
        skip_diagnostics=args.skip_diagnostics,
        skip_audit=args.skip_audit,
        rescore_max_races=args.rescore_max_races,
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        logger.error("pre-2025 再学習パイプラインに失敗", error=str(exc))
        sys.exit(1)
