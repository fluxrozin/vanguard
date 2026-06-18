#!/usr/bin/env python3
"""L4-WF-L2-3 — Optuna 上位候補 FPA combo 監査."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import cast

import structlog

from vanguard.analysis.stage1_l4_wf_l2_fpa_combo_audit import (
    FPA018_REVIEW_ID,
    PIPELINE_L2_3_REVIEW_ID,
    WORK_PACKAGE_L2_3_ID,
    build_l4_wf_l2_fpa_paths,
    run_l4_wf_l2_fpa_combo_pipeline,
)
from vanguard.analysis.stage1_l4_wf_shift_fpa_audit import DEFAULT_FPA015_BASELINE_JSON
from vanguard.analysis.stage1_l4_wf_shift_retrain import DEFAULT_WORK_ROOT

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="L4-WF-L2-3 — FPA combo 監査")
    parser.add_argument("--work-root", type=Path, default=DEFAULT_WORK_ROOT)
    parser.add_argument("--fpa015-baseline-json", type=Path, default=DEFAULT_FPA015_BASELINE_JSON)
    parser.add_argument("--max-optuna-candidates", type=int, default=3)
    parser.add_argument("--no-references", action="store_true")
    parser.add_argument(
        "--review-md",
        type=Path,
        default=Path(f"docs/review/{PIPELINE_L2_3_REVIEW_ID}/review.md"),
    )
    return parser.parse_args()


def _write_review(path: Path, manifest: dict[str, object]) -> Path:
    steps = manifest.get("steps")
    step_map = cast(dict[str, object], steps) if isinstance(steps, dict) else {}
    audit_raw = step_map.get("fpa_combo_audit")
    audit = cast(dict[str, object], audit_raw) if isinstance(audit_raw, dict) else {}
    summary_raw = audit.get("summary")
    summary = cast(dict[str, object], summary_raw) if isinstance(summary_raw, dict) else {}
    paths_raw = manifest.get("paths")
    paths = cast(dict[str, object], paths_raw) if isinstance(paths_raw, dict) else {}
    lines = [
        f"# {WORK_PACKAGE_L2_3_ID} — FPA combo 監査",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| WP | `{WORK_PACKAGE_L2_3_ID}` |",
        f"| FPA | `{FPA018_REVIEW_ID}` |",
        f"| tier_s pass | **{summary.get('tier_s_pass_count', 0)}** |",
        f"| stop | `{summary.get('stop_condition')}` |",
        f"| manifest | `{manifest.get('manifest_json')}` |",
        f"| fpa_json | `{paths.get('fpa_audit_json')}` |",
        f"| comparison | `{paths.get('comparison_md')}` |",
        "",
        "**本番 TOML 自動反映禁止**",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> None:
    args = _parse_args()
    manifest = run_l4_wf_l2_fpa_combo_pipeline(
        paths=build_l4_wf_l2_fpa_paths(work_root=args.work_root),
        fpa015_baseline_json=args.fpa015_baseline_json,
        max_optuna_candidates=int(args.max_optuna_candidates),
        include_references=not args.no_references,
    )
    _write_review(args.review_md, manifest)
    print(json.dumps(manifest, ensure_ascii=False, indent=2, default=str))  # noqa: T201


if __name__ == "__main__":
    try:
        main()
    except (FileNotFoundError, ValueError, OSError) as exc:
        logger.error("L4-WF-L2-3 FPA combo 監査に失敗", error=str(exc))
        sys.exit(1)
