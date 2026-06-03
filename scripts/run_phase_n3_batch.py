"""Phase N3: 戦略層統合 4 preset counterfactual 再 BT."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_n3_strategy_backtest import (
    DEFAULT_I5_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_N2_JSON,
    build_n3_strategy_backtest_artifact,
    render_layer1_t6_n3_strategy_backtest_markdown,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Phase N3: integrated 4-preset strategy counterfactual (frozen I5 OOF)",
    )
    parser.add_argument("--i5-json-path", type=Path, default=DEFAULT_I5_JSON)
    parser.add_argument("--n2-json-path", type=Path, default=DEFAULT_N2_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_n3_strategy_backtest_artifact(
        i5_json_path=args.i5_json_path,
        n2_json_path=args.n2_json_path,
        json_path=args.json_path,
    )
    md = render_layer1_t6_n3_strategy_backtest_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"n3_verdict={artifact.get('n3_verdict')}")  # noqa: T201
    print(f"diagnostic_only={artifact.get('diagnostic_only')}")  # noqa: T201
    print("Phase N3 strategy backtest batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
