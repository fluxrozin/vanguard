"""Phase I3: Layer1 calibration 比較レポート生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i3_calibration import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i3_calibration_artifact,
    render_layer1_t6_i3_calibration_markdown,
    save_layer1_t6_i3_calibration_artifact,
)
from vanguard.analysis.object_coercion import as_dict


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I3 Layer1 calibration 比較")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--with-backtest", action="store_true")
    parser.add_argument(
        "--bt-methods",
        type=str,
        default="",
        help="BT 対象 method (カンマ区切り)。空なら --with-backtest 時は全 method",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    bt_methods = None
    if args.bt_methods.strip():
        bt_methods = tuple(m.strip() for m in args.bt_methods.split(",") if m.strip())  # type: ignore[assignment]
    artifact = build_layer1_t6_i3_calibration_artifact(
        with_backtest=args.with_backtest,
        bt_methods=bt_methods,
    )
    save_layer1_t6_i3_calibration_artifact(artifact, args.json_path)
    md = render_layer1_t6_i3_calibration_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    ranking = as_dict(artifact.get("ranking_by_source"))
    for source, rows in ranking.items():
        row_list = rows if isinstance(rows, list) else []
        if row_list:
            top = as_dict(row_list[0])
            print(f"best_{source}={top.get('method_id')}")  # noqa: T201


if __name__ == "__main__":
    main()
