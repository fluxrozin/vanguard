"""Phase N0: I5 合議 · Phase I クローズ · Phase N 分岐固定."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_n0_consensus import (
    DEFAULT_FAILURE_JSON,
    DEFAULT_I5_JSON,
    DEFAULT_J35_JSON,
    DEFAULT_JSON,
    DEFAULT_L_JSON,
    DEFAULT_MD,
    build_n0_consensus_artifact,
    render_layer1_t6_n0_consensus_markdown,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase N0: I5 合議 · Phase N 分岐固定")
    parser.add_argument("--i5-path", type=Path, default=DEFAULT_I5_JSON)
    parser.add_argument("--failure-path", type=Path, default=DEFAULT_FAILURE_JSON)
    parser.add_argument("--j35-path", type=Path, default=DEFAULT_J35_JSON)
    parser.add_argument("--l-path", type=Path, default=DEFAULT_L_JSON)
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_n0_consensus_artifact(
        i5_path=args.i5_path,
        failure_path=args.failure_path,
        j35_path=args.j35_path,
        l_path=args.l_path,
        json_path=args.json_path,
    )
    md = render_layer1_t6_n0_consensus_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"proceed_phase_n={artifact.get('proceed_phase_n')}")  # noqa: T201
    print(f"next_action={artifact.get('next_action')}")  # noqa: T201
    print("Phase N0 consensus batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
