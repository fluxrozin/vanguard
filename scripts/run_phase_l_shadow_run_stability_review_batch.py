"""Phase L0.3: L1/L2 安定性レビューバッチ."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_shadow_run_stability_review import (
    DEFAULT_JSON,
    DEFAULT_L02_JSON,
    DEFAULT_MD,
    build_l03_stability_review_artifact,
    render_l03_stability_review_markdown,
    save_l03_stability_review_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase L0.3 L1/L2 stability review")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--l02-json-path", type=Path, default=DEFAULT_L02_JSON)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--require-l03-ready",
        action="store_true",
        help="Exit non-zero if not ready for L0.4",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_l03_stability_review_artifact(
        max_races_per_window=args.max_races_per_window,
        l02_json_path=args.l02_json_path,
    )
    save_l03_stability_review_artifact(artifact, args.json_path)
    md = render_l03_stability_review_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    readiness = as_dict(artifact.get("l03_readiness"))
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(  # noqa: T201
        f"ready_for_l04={readiness.get('ready_for_l04')} "
        f"({readiness.get('passed_count')}/{readiness.get('total_checks')})"
    )
    print("Phase L0.3 stability review batch completed")  # noqa: T201
    if args.require_l03_ready and readiness.get("ready_for_l04") is not True:
        sys.exit(1)


if __name__ == "__main__":
    main()
