"""Phase Q4: プリセット · selector 再設計バッチ."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_q4_preset_selector import (
    DEFAULT_JSON,
    DEFAULT_MD,
    run_phase_q4_preset_batch,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase Q4 プリセット · selector 再設計 BT")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = run_phase_q4_preset_batch(json_path=args.json_path, md_path=args.md_path)
    g_q4 = as_dict(artifact.get("g_q4"))
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"G-Q4 verdict={g_q4.get('verdict')}")  # noqa: T201


if __name__ == "__main__":
    main()
