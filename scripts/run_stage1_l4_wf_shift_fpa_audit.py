#!/usr/bin/env python3
"""L4-WF-4 — 4961 窓 MILP キャッシュ再生成 + FPA 再監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_fpa015_audit import DEFAULT_L4_GATE_OUTPUT_ROOT
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import (
    DEFAULT_FPA015_BASELINE_JSON,
    FPA017_REVIEW_ID,
    PIPELINE_WF4_REVIEW_ID,
    WORK_PACKAGE_WF4_ID,
    build_l4_wf_shift_wf4_paths,
    run_l4_wf_wf4_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-4 — MILP キャッシュ + FPA 再監査")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--l4-gate-output-root", type=Path, default=DEFAULT_L4_GATE_OUTPUT_ROOT)
    parser.add_argument("--remediation-config", type=Path, default=DEFAULT_REMEDIATION_CONFIG)
    parser.add_argument("--fpa015-baseline-json", type=Path, default=DEFAULT_FPA015_BASELINE_JSON)
    parser.add_argument("--skip-milp-cache", action="store_true")
    parser.add_argument("--skip-fpa-audit", action="store_true")
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_WF4_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    paths_raw = manifest.get("paths")
    paths = cast(dict[str, object], paths_raw) if isinstance(paths_raw, dict) else {}
    adoption_raw = step_map.get("adoption_criteria")
    adoption = cast(dict[str, object], adoption_raw) if isinstance(adoption_raw, dict) else {}
    fpa_raw = step_map.get("fpa_audit")
    fpa = cast(dict[str, object], fpa_raw) if isinstance(fpa_raw, dict) else {}
    goals_raw = fpa.get("goal_assessment")
    goals = cast(dict[str, object], goals_raw) if isinstance(goals_raw, dict) else {}

    lines = [
        "# L4-WF-4 — MILP キャッシュ + FPA 再監査",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| review_id | `{PIPELINE_WF4_REVIEW_ID}` |",
        f"| WP | `{WORK_PACKAGE_WF4_ID}` |",
        f"| FPA | `{FPA017_REVIEW_ID}` |",
        f"| 生成 | {manifest.get('generated_at')} |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        "",
        "## 0. 結論",
        "",
        "- 新 WF OOF 上で L4 MILP 購入キャッシュを再生成し、FPA015 型 3 系監査を実行する",
        "- 採用判定は FPA015 baseline 対比 + Phase 0 2025 非劣化",
        "",
        "## 1. FPA ゴール",
        "",
        f"- G-ROI: {goals.get('g_roi')}",
        f"- G-YEAR: {goals.get('g_year')}",
        f"- Tier: {fpa.get('adoption_tier')}",
        "",
        "## 2. L4-WF 採用判定",
        "",
        f"- pass: {adoption.get('pass')}",
        "",
        "## 3. 主要パス",
        "",
        f"- audit_oof: `{paths.get('audit_oof_csv')}`",
        f"- milp_cache: `{paths.get('l4_milp_cache_root')}`",
        f"- fpa_json: `{paths.get('fpa_audit_json')}`",
        "",
        "## 4. 再現",
        "",
        "```bash",
        "uv run task analysis:stage1-l4-wf-shift-fpa-audit",
        "```",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    paths = build_l4_wf_shift_wf4_paths(work_root=args.work_root)
    manifest = run_l4_wf_wf4_pipeline(
        paths=paths,
        l4_gate_output_root=args.l4_gate_output_root,
        remediation_config_path=args.remediation_config,
        fpa015_baseline_json=args.fpa015_baseline_json,
        skip_milp_cache=args.skip_milp_cache,
        skip_fpa_audit=args.skip_fpa_audit,
    )
    review_path = _write_review(args.review_md, manifest)
    manifest["review_md_path"] = str(review_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-WF-4 パイプラインに失敗", error=str(exc))
        sys.exit(1)
