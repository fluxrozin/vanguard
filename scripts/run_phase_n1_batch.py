"""Phase N1: I5 凍結 OOF 上の D6 funnel counterfactual 診断."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_n1_funnel_counterfactual import (
    DEFAULT_I5_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    build_n1_funnel_counterfactual_artifact,
    render_layer1_t6_n1_funnel_counterfactual_markdown,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase N1: D6 funnel counterfactual (frozen I5 OOF)")
    parser.add_argument("--i5-json-path", type=Path, default=DEFAULT_I5_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_n1_funnel_counterfactual_artifact(
        i5_json_path=args.i5_json_path,
        json_path=args.json_path,
    )
    md = render_layer1_t6_n1_funnel_counterfactual_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"n1_verdict={artifact.get('n1_verdict')}")  # noqa: T201
    print(f"diagnostic_only={artifact.get('diagnostic_only')}")  # noqa: T201
    print("Phase N1 funnel counterfactual batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
