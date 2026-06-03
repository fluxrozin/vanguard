"""Phase I2: baseline vs candidate Layer1 比較レポート生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i2_comparison import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i2_comparison_artifact,
    render_layer1_t6_i2_comparison_markdown,
    save_layer1_t6_i2_comparison_artifact,
)
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_I2_1,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I2 Layer1 stage 比較")
    parser.add_argument("--baseline-manifest", type=Path, default=DEFAULT_MANIFEST_PATH_FULL)
    parser.add_argument("--candidate-manifest", type=Path, default=DEFAULT_MANIFEST_PATH_I2_1)
    parser.add_argument("--baseline-mode", type=str, default="full")
    parser.add_argument("--candidate-mode", type=str, default="i2_1")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_i2_comparison_artifact(
        baseline_manifest=args.baseline_manifest,
        candidate_manifest=args.candidate_manifest,
        baseline_mode=args.baseline_mode,
        candidate_mode=args.candidate_mode,
    )
    save_layer1_t6_i2_comparison_artifact(artifact, args.json_path)
    md = render_layer1_t6_i2_comparison_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    perf = artifact.get("performance", {})
    delta = perf.get("delta_candidate_minus_baseline", {}) if isinstance(perf, dict) else {}
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    if isinstance(delta, dict):
        print(f"win_auc_delta={delta.get('win_auc')}")  # noqa: T201


if __name__ == "__main__":
    main()
