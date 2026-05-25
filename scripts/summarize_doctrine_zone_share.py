"""Gate 1 リハーサル JSON から zone_share WF 集計を出力する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

DEFAULT_ANCHORS: dict[str, tuple[float, float]] = {
    "A": (0.10, 0.40),
    "B": (0.30, 0.70),
    "C": (0.00, 0.20),
}


def zone_share_within_anchor(zone_share: dict[str, float], anchors: dict[str, tuple[float, float]]) -> bool:
    for label, (lo, hi) in anchors.items():
        share = float(zone_share.get(label, 0.0))
        if share < lo or share > hi:
            return False
    return True


def summarize_rehearsal(*, rehearsal_json: Path, anchors: dict[str, tuple[float, float]]) -> dict[str, Any]:
    payload = json.loads(rehearsal_json.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    for stratum_name, stratum in payload.get("strata", {}).items():
        for week in stratum.get("weeks", []):
            zs = week["prod"]["zone_share"]
            rows.append(
                {
                    "stratum": stratum_name,
                    "week_label": week["week_label"],
                    "zone_share": zs,
                    "within_anchor": zone_share_within_anchor(zs, anchors),
                }
            )

    within_count = sum(1 for row in rows if row["within_anchor"])
    return {
        "source": str(rehearsal_json),
        "anchor": {k: {"min": v[0], "max": v[1]} for k, v in anchors.items()},
        "weeks": rows,
        "summary": {
            "n_weeks": len(rows),
            "within_anchor_weeks": within_count,
            "outside_anchor_weeks": len(rows) - within_count,
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 リハーサル JSON から zone_share 集計を出力する")
    parser.add_argument(
        "--rehearsal-json",
        type=Path,
        default=Path("artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/zone_share_wf_summary.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    summary = summarize_rehearsal(rehearsal_json=args.rehearsal_json, anchors=DEFAULT_ANCHORS)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["summary"], ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
