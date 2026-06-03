"""Phase I4: odds drift / EV 再スケール診断バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_i4_ev_rescale import (
    DEFAULT_JSON,
    DEFAULT_MD,
    build_layer1_t6_i4_ev_rescale_artifact,
    render_layer1_t6_i4_ev_rescale_markdown,
    save_layer1_t6_i4_ev_rescale_artifact,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I4 odds drift / EV 再スケール診断")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-funnel", action="store_true", help="D6 funnel 再評価をスキップ")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_layer1_t6_i4_ev_rescale_artifact(with_funnel=not args.skip_funnel)
    save_layer1_t6_i4_ev_rescale_artifact(artifact, args.json_path)
    md = render_layer1_t6_i4_ev_rescale_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    judgment = artifact.get("judgment", {})
    if isinstance(judgment, dict):
        print(f"best_pattern={judgment.get('best_pattern')}")  # noqa: T201
        print(f"proceed_i5={judgment.get('proceed_i5_if_ev_monotonic_improves')}")  # noqa: T201
    print("Phase I4 odds drift / EV rescale batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
