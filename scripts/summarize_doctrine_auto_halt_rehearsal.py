"""Gate 1 リハーサル JSON から auto-halt precheck 集計を出力する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

HALT_TRIGGERS = (
    "consecutive_losses_20",
    "rolling_50_roi_below_0_85",
    "rolling_100_drawdown_25pct",
)
WARN_TRIGGERS = ("weekly_roi_below_0_7",)


def summarize_rehearsal(*, rehearsal_json: Path) -> dict[str, Any]:
    payload = json.loads(rehearsal_json.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    trigger_hits: dict[str, int] = {name: 0 for name in (*HALT_TRIGGERS, *WARN_TRIGGERS)}

    for stratum_name, stratum in payload.get("strata", {}).items():
        for week in stratum.get("weeks", []):
            for lane in ("prod", "shadow"):
                variant = week.get(lane, {})
                triggered = tuple(variant.get("triggered", [])) if isinstance(variant, dict) else ()
                if not triggered and variant.get("halt_precheck_path"):
                    precheck = json.loads(Path(str(variant["halt_precheck_path"])).read_text(encoding="utf-8"))
                    triggered = tuple(precheck.get("triggered", []))
                for name in triggered:
                    if name in trigger_hits:
                        trigger_hits[name] += 1
                rows.append(
                    {
                        "stratum": stratum_name,
                        "week_label": week["week_label"],
                        "lane": lane,
                        "status": variant.get("auto_halt_status", "unknown"),
                        "triggered": list(triggered),
                    }
                )

    return {
        "source": str(rehearsal_json),
        "rows": rows,
        "trigger_hits": trigger_hits,
        "summary": {
            "n_checks": len(rows),
            "halt_weeks": sum(1 for row in rows if row["status"] == "halt"),
            "warn_weeks": sum(1 for row in rows if row["status"] == "warn"),
            "all_halt_triggers_observed": all(trigger_hits[name] > 0 for name in HALT_TRIGGERS),
            "warn_trigger_observed": trigger_hits["weekly_roi_below_0_7"] > 0,
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 リハーサル JSON から auto-halt 集計を出力する")
    parser.add_argument(
        "--rehearsal-json",
        type=Path,
        default=Path("artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/auto_halt_rehearsal_summary.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    summary = summarize_rehearsal(rehearsal_json=args.rehearsal_json)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary["summary"], ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
