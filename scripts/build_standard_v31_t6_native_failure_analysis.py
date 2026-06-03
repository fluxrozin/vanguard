"""Phase H: t6-native failure analysis レポート (MD + JSON) を生成する."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v31_t6_native_failure_analysis import (
    DEFAULT_G1_UNIFIED_JSON,
    DEFAULT_G2_UNIFIED_JSON,
    DEFAULT_JSON_OUT,
    DEFAULT_MD_OUT,
    build_failure_analysis_artifact,
    render_failure_analysis_markdown,
    save_failure_analysis_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase H t6-native failure analysis")
    parser.add_argument("--g1-unified-json", type=Path, default=DEFAULT_G1_UNIFIED_JSON)
    parser.add_argument("--g2-unified-json", type=Path, default=DEFAULT_G2_UNIFIED_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON_OUT)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD_OUT)
    parser.add_argument("--normalize-budget-jpy", type=int, default=3000)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--skip-collection",
        action="store_true",
        help="統合 BT 再収集をスキップ (JSON delta / model / odds drift のみ)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    cfg = LongtermRunConfig(
        normalize_budget_jpy=args.normalize_budget_jpy,
        max_races_per_window=args.max_races_per_window,
    )
    artifact = build_failure_analysis_artifact(
        g1_unified_json=args.g1_unified_json,
        g2_unified_json=args.g2_unified_json,
        cfg=cfg,
        skip_collection=args.skip_collection,
    )
    save_failure_analysis_artifact(artifact, args.json_path)
    md = render_failure_analysis_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    classification = artifact.get("classification", {})
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"primary_cause={classification.get('primary_cause')}")  # noqa: T201
    print(f"recommended_branch={classification.get('recommended_branch')}")  # noqa: T201


if __name__ == "__main__":
    main()
