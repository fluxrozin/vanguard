"""Phase J2: 券種別 EV 診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.t6_native_ev_bet_type_diagnostic import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_t6_native_ev_bet_type_diagnostic_artifact,
    render_t6_native_ev_bet_type_diagnostic_markdown,
    save_t6_native_ev_bet_type_diagnostic_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase J2 bet-type aware EV diagnostics")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_t6_native_ev_bet_type_diagnostic_artifact(max_races_per_window=args.max_races_per_window)
    save_t6_native_ev_bet_type_diagnostic_artifact(artifact, args.json_path)
    md = render_t6_native_ev_bet_type_diagnostic_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    judgment = artifact.get("judgment", {})
    if isinstance(judgment, dict):
        print(f"branch={judgment.get('recommended_branch')}")  # noqa: T201
    print("Phase J2 bet-type EV diagnostic batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
