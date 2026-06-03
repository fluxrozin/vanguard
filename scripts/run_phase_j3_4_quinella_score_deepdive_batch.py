"""Phase J3.4: 馬連 score 深掘り診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_quinella_score_deepdive import (
    DEFAULT_JSON,
    DEFAULT_MD,
    QUINELLA_PRIMARY_SCORES,
    build_j34_quinella_deepdive_artifact,
    render_j34_quinella_deepdive_markdown,
    save_j34_quinella_deepdive_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase J3.4 quinella score deepdive diagnostics")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_j34_quinella_deepdive_artifact(max_races_per_window=args.max_races_per_window)
    save_j34_quinella_deepdive_artifact(artifact, args.json_path)
    md = render_j34_quinella_deepdive_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"quinella_tickets={artifact.get('quinella_ticket_count')}")  # noqa: T201
    verdict = as_dict(artifact.get("quinella_verdict"))
    print(f"quinella_verdict={verdict.get('quinella')}")  # noqa: T201
    for score_id in QUINELLA_PRIMARY_SCORES:
        print(f"{score_id}={verdict.get('quinella')}")  # noqa: T201
    print("Phase J3.4 quinella score deepdive batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
