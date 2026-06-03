"""Phase K: prototype shadow 診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_list
from vanguard.analysis.t6_native_ev_prototype_shadow_diagnostic import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_k_shadow_diagnostic_artifact,
    render_k_shadow_diagnostic_markdown,
    save_k_shadow_diagnostic_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase K prototype shadow diagnostics")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--max-races-per-window", type=int, default=0)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_k_shadow_diagnostic_artifact(max_races_per_window=args.max_races_per_window)
    save_k_shadow_diagnostic_artifact(artifact, args.json_path)
    md = render_k_shadow_diagnostic_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"comparison_rows={len(as_list(artifact.get('comparison_table')))}")  # noqa: T201
    conclusion = artifact.get("phase_k_conclusion")
    print(f"phase_k_conclusion={conclusion}")  # noqa: T201
    print("Phase K prototype shadow diagnostic batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
