"""Phase J: t6-native EV 再設計診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.t6_native_ev_redesign import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_t6_native_ev_redesign_artifact,
    render_t6_native_ev_redesign_markdown,
    save_t6_native_ev_redesign_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase J t6-native EV 再設計診断")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-ticket-scan", action="store_true", help="券種別・funnel 診断をスキップ")
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_t6_native_ev_redesign_artifact(
        max_races_per_window=args.max_races_per_window,
        skip_ticket_scan=args.skip_ticket_scan,
    )
    save_t6_native_ev_redesign_artifact(artifact, args.json_path)
    md = render_t6_native_ev_redesign_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    adoption = as_dict(artifact.get("adoption"))
    print(f"monotonic_candidates={len(as_list(adoption.get('monotonic_score_candidates')))}")  # noqa: T201
    print("Phase J t6-native EV redesign batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
