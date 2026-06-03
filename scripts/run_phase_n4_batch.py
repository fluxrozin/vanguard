"""Phase N4: D6 gate 再判定 · Phase N 正式クローズ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_n4_gate_decision import (
    DEFAULT_I5_JSON,
    DEFAULT_JSON,
    DEFAULT_MD,
    DEFAULT_N2_JSON,
    DEFAULT_N3_JSON,
    build_n4_gate_decision_artifact,
    render_layer1_t6_n4_gate_decision_markdown,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase N4: D6 gate re-evaluation and Phase N closure")
    parser.add_argument("--i5-json-path", type=Path, default=DEFAULT_I5_JSON)
    parser.add_argument("--n2-json-path", type=Path, default=DEFAULT_N2_JSON)
    parser.add_argument("--n3-json-path", type=Path, default=DEFAULT_N3_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_n4_gate_decision_artifact(
        i5_json_path=args.i5_json_path,
        n2_json_path=args.n2_json_path,
        n3_json_path=args.n3_json_path,
        json_path=args.json_path,
    )
    md = render_layer1_t6_n4_gate_decision_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"n4_verdict={artifact.get('n4_verdict')}")  # noqa: T201
    print(f"e5_reopen={artifact.get('e5_reopen')}")  # noqa: T201
    print(f"phase_n_closure={artifact.get('phase_n_closure')}")  # noqa: T201
    print("Phase N4 gate decision batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
