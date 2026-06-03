"""Phase I3b: calibration 本検証バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i3b_calibration import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i3b_calibration_artifact,
    render_layer1_t6_i3b_calibration_markdown,
    save_layer1_t6_i3b_calibration_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I3b calibration 本検証")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-backtest", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_i3b_calibration_artifact(with_backtest=not args.skip_backtest)
    save_layer1_t6_i3b_calibration_artifact(artifact, args.json_path)
    md = render_layer1_t6_i3b_calibration_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    judgment = artifact.get("adoption", {})
    if isinstance(judgment, dict):
        j = judgment.get("judgment")
        if isinstance(j, dict):
            print(f"best_d6={j.get('best_method_by_d6')} roi={j.get('best_d6_roi')}")  # noqa: T201
    print("Phase I3b calibration batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
