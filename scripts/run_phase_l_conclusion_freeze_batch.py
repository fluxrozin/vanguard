"""Phase L0.4: Phase L 結論凍結バッチ."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vanguard.analysis.t6_native_ev_shadow_run_stability_review import (
    DEFAULT_JSON as L03_DEFAULT_JSON,
)
from vanguard.analysis.t6_native_ev_shadow_run_stability_review import (
    DEFAULT_L02_JSON,
    DEFAULT_L04_JSON,
    DEFAULT_L04_MD,
    build_l04_phase_l_conclusion_artifact,
    render_l04_phase_l_conclusion_markdown,
    save_l04_phase_l_conclusion_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase L0.4 Phase L conclusion freeze")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_L04_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_L04_MD)
    parser.add_argument("--l03-json-path", type=Path, default=L03_DEFAULT_JSON)
    parser.add_argument("--l02-json-path", type=Path, default=DEFAULT_L02_JSON)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    try:
        artifact = build_l04_phase_l_conclusion_artifact(
            max_races_per_window=args.max_races_per_window,
            l03_json_path=args.l03_json_path,
            l02_json_path=args.l02_json_path,
        )
    except ValueError as exc:
        print(f"error: {exc}")  # noqa: T201
        sys.exit(1)
    save_l04_phase_l_conclusion_artifact(artifact, args.json_path)
    md = render_l04_phase_l_conclusion_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print("Phase L0.4 conclusion freeze completed")  # noqa: T201


if __name__ == "__main__":
    main()
