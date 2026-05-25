"""Doctrine Gate 1 層 A forward 進捗を週次 JSON から集計する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from vanguard.analysis.doctrine_gate1_forward import summarize_gate1_forward
from vanguard.analysis.doctrine_layer_a_config import MVP_WEEKLY_DIR


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 層 A forward 進捗集計")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json"),
    )
    parser.add_argument("--mvp-weekly-dir", type=Path, default=MVP_WEEKLY_DIR)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    payload = summarize_gate1_forward(mvp_dir=args.mvp_weekly_dir)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
