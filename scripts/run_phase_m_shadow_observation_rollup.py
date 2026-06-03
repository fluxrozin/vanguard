"""Phase M shadow 観測メトリクスの横断 rollup を再生成."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_shadow_run_observation import (
    DEFAULT_ROLLUP_JSON,
    DEFAULT_ROLLUP_MD,
    build_observation_rollup,
    render_observation_rollup_markdown,
    save_observation_rollup,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase M shadow observation rollup")
    parser.add_argument(
        "--output-json",
        type=str,
        default=str(DEFAULT_ROLLUP_JSON),
        help="Output rollup JSON path",
    )
    parser.add_argument(
        "--output-md",
        type=str,
        default=str(DEFAULT_ROLLUP_MD),
        help="Output rollup evidence Markdown path",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    rollup = build_observation_rollup()
    json_path = Path(args.output_json)
    md_path = Path(args.output_md)
    save_observation_rollup(rollup, json_path)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_observation_rollup_markdown(rollup), encoding="utf-8")
    summary = as_dict(rollup.get("summary"))
    print(f"wrote {json_path}")  # noqa: T201
    print(f"wrote {md_path}")  # noqa: T201
    print(f"n_runs={rollup.get('n_runs')} operational_pass={summary.get('operational_pass_runs')}")  # noqa: T201
    print("Phase M observation rollup completed")  # noqa: T201


if __name__ == "__main__":
    main()
