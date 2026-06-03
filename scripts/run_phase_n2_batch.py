"""Phase N2: I5 凍結 OOF + J3/K/L basket overlay オフライン BT."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_n2_basket_overlay import (
    DEFAULT_I5_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    build_n2_basket_overlay_artifact,
    render_layer1_t6_n2_basket_overlay_markdown,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase N2: basket overlay offline BT (frozen I5 OOF)")
    parser.add_argument("--i5-json-path", type=Path, default=DEFAULT_I5_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_n2_basket_overlay_artifact(
        i5_json_path=args.i5_json_path,
        json_path=args.json_path,
    )
    md = render_layer1_t6_n2_basket_overlay_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"n2_verdict={artifact.get('n2_verdict')}")  # noqa: T201
    print(f"diagnostic_only={artifact.get('diagnostic_only')}")  # noqa: T201
    print("Phase N2 basket overlay batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
