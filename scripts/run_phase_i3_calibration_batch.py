"""Phase I3: calibration 比較バッチ (metrics + 参考 BT)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i3_calibration import (
    DEFAULT_JSON,
    DEFAULT_MD,
    I3_CALIBRATION_METHODS,
    build_layer1_t6_i3_calibration_artifact,
    render_layer1_t6_i3_calibration_markdown,
    save_layer1_t6_i3_calibration_artifact,
)

DEFAULT_BT_METHODS = (
    "c0_raw",
    "c1_platt",
    "c4_race_wise",
    "c5_odds_band",
    "c7_race_wise_odds_band",
    "c3_beta",
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I3 calibration バッチ")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-backtest", action="store_true")
    parser.add_argument("--all-bt", action="store_true", help="全9 method で BT (時間がかかる)")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    bt_methods = I3_CALIBRATION_METHODS if args.all_bt else DEFAULT_BT_METHODS
    artifact = build_layer1_t6_i3_calibration_artifact(
        with_backtest=not args.skip_backtest,
        bt_methods=bt_methods if not args.skip_backtest else None,
    )
    save_layer1_t6_i3_calibration_artifact(artifact, args.json_path)
    md = render_layer1_t6_i3_calibration_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print("Phase I3 calibration batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
