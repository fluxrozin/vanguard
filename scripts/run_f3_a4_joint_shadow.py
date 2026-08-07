#!/usr/bin/env python3
"""F3 / A4-2 joint shadow ランナー — 既存 WP-5 JSON から 3 段対比を書き出す."""

from __future__ import annotations

import argparse
from pathlib import Path

import structlog

from vanguard.analysis.f3_a4_joint_shadow import DEFAULT_OUTPUT, DEFAULT_WP5_SOURCES, build_joint_shadow_artifact

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description="F3/A4-2 joint shadow 集計")
    parser.add_argument(
        "--sources",
        nargs="+",
        type=Path,
        default=None,
        help="WP-5 観測 JSON (省略時は r3+r4 正本)",
    )
    parser.add_argument("--json-path", type=Path, default=DEFAULT_OUTPUT, help="出力 JSON")
    args = parser.parse_args()

    sources = list(args.sources) if args.sources else list(DEFAULT_WP5_SOURCES)
    artifact = build_joint_shadow_artifact(sources=sources, output_path=args.json_path)
    stages = artifact.get("stages_by_variant", {})
    wf = stages.get("wf_default", {}) if isinstance(stages, dict) else {}
    ev = stages.get("eval_lomo_platt", {}) if isinstance(stages, dict) else {}
    logger.info(
        "A4-2 joint shadow 完了",
        n_races=artifact.get("n_races"),
        wf_gap_pass_rate=wf.get("gap_pass_rate") if isinstance(wf, dict) else None,
        eval_gap_pass_rate=ev.get("gap_pass_rate") if isinstance(ev, dict) else None,
        wf_final_bet_rate=wf.get("final_bet_rate") if isinstance(wf, dict) else None,
        eval_final_bet_rate=ev.get("final_bet_rate") if isinstance(ev, dict) else None,
        json_path=str(args.json_path),
    )


if __name__ == "__main__":
    main()
