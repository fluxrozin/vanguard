"""Phase J3.0: 券種別 native EV score 診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.t6_native_ev_bet_type_native_score import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_j3_native_score_artifact,
    render_j3_native_score_markdown,
    save_j3_native_score_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase J3.0 bet-type native EV score diagnostics")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_j3_native_score_artifact(max_races_per_window=args.max_races_per_window)
    save_j3_native_score_artifact(artifact, args.json_path)
    md = render_j3_native_score_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    sanity = as_dict(artifact.get("sanity_check"))
    status = as_dict(artifact.get("framework_status"))
    print(f"j3_0_complete={status.get('j3_0_complete')}")  # noqa: T201
    print(f"sanity_passed={sanity.get('passed')}")  # noqa: T201
    print(f"issues={len(as_list(sanity.get('issues')))}")  # noqa: T201
    print("Phase J3.0 native score diagnostic batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
