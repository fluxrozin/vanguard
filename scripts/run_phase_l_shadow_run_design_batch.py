"""Phase L0.2: フル BT shadow run design 診断バッチ."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    ALL_SCENARIOS,
    DEFAULT_JSON,
    DEFAULT_MD,
    build_l_shadow_run_design_artifact,
    render_l_shadow_run_design_markdown,
    save_l_shadow_run_design_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase L full BT shadow run design diagnostics")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    parser.add_argument(
        "--require-l02-complete",
        action="store_true",
        help="Exit non-zero if L0.2 sanity checks do not all pass",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_l_shadow_run_design_artifact(max_races_per_window=args.max_races_per_window)
    save_l_shadow_run_design_artifact(artifact, args.json_path)
    md = render_l_shadow_run_design_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    l02 = as_dict(artifact.get("l02_full_bt"))
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"scenarios={list(ALL_SCENARIOS)}")  # noqa: T201
    print(f"comparison_rows={len(as_list(artifact.get('comparison_table')))}")  # noqa: T201
    print(f"l02_complete={l02.get('l02_complete')} ({l02.get('passed_count')}/{l02.get('total_checks')})")  # noqa: T201
    print("Phase L0.2 full BT shadow run design batch completed")  # noqa: T201
    if args.require_l02_complete and l02.get("l02_complete") is not True:
        sys.exit(1)


if __name__ == "__main__":
    main()
