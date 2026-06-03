"""Phase I: Layer1 t6 モデル再設計 — I1 診断レポート生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_model_diagnostic import (
    DEFAULT_FAILURE_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_model_diagnostic_artifact,
    render_layer1_t6_model_diagnostic_markdown,
    save_layer1_t6_model_diagnostic_artifact,
)
from vanguard.analysis.oof_baseline_t6_native import DEFAULT_MANIFEST_PATH_LEGACY_ODDS


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I1 Layer1 t6 モデル診断")
    parser.add_argument("--failure-json", type=Path, default=DEFAULT_FAILURE_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument(
        "--legacy-odds-manifest",
        type=Path,
        default=DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
        help="I1b legacy_odds manifest (存在時に i1b_comparison を統合)",
    )
    parser.add_argument("--skip-i1b", action="store_true", help="I1b 統合をスキップ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_model_diagnostic_artifact(
        failure_analysis_json=args.failure_json,
        legacy_odds_manifest_json=args.legacy_odds_manifest,
        include_i1b=not args.skip_i1b,
    )
    save_layer1_t6_model_diagnostic_artifact(artifact, args.json_path)
    md = render_layer1_t6_model_diagnostic_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    delta = artifact.get("model_comparison", {})
    if isinstance(delta, dict):
        d = delta.get("delta", {})
        print(f"wrote {args.json_path}")  # noqa: T201
        print(f"wrote {args.md_path}")  # noqa: T201
        if isinstance(d, dict):
            print(f"win_auc_delta={d.get('win_auc')}")  # noqa: T201


if __name__ == "__main__":
    main()
