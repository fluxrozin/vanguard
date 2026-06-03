"""Phase I1b: legacy_odds vs t6_odds 同一窓 WF 比較レポート生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i1b_comparison import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i1b_comparison_artifact,
    render_layer1_t6_i1b_comparison_markdown,
    save_layer1_t6_i1b_comparison_artifact,
)
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I1b legacy vs t6 同一窓 WF 比較")
    parser.add_argument("--legacy-manifest", type=Path, default=DEFAULT_MANIFEST_PATH_LEGACY_ODDS)
    parser.add_argument("--t6-manifest", type=Path, default=DEFAULT_MANIFEST_PATH_FULL)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_i1b_comparison_artifact(
        legacy_odds_manifest=args.legacy_manifest,
        t6_odds_manifest=args.t6_manifest,
    )
    save_layer1_t6_i1b_comparison_artifact(artifact, args.json_path)
    md = render_layer1_t6_i1b_comparison_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    interp = artifact.get("interpretation", {})
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    if isinstance(interp, dict):
        print(f"primary_hypothesis={interp.get('primary_hypothesis')}")  # noqa: T201


if __name__ == "__main__":
    main()
