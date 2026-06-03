"""Phase I2: I2-0 / I2-1 / I2-2 multi-stage Layer1 比較レポート生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i2_comparison import (
    DEFAULT_MULTI_JSON,
    DEFAULT_MULTI_MD,
    build_layer1_t6_i2_multi_comparison_artifact,
    render_layer1_t6_i2_multi_comparison_markdown,
    save_layer1_t6_i2_multi_comparison_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I2 multi-stage Layer1 比較")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_MULTI_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MULTI_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_i2_multi_comparison_artifact()
    save_layer1_t6_i2_multi_comparison_artifact(artifact, args.json_path)
    md = render_layer1_t6_i2_multi_comparison_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    judgment = artifact.get("judgment", {})
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    if isinstance(judgment, dict):
        print(f"recommendation={judgment.get('recommendation')}")  # noqa: T201


if __name__ == "__main__":
    main()
