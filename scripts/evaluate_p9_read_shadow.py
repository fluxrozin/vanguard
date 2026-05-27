"""P9 DECISION READ 01/02 層 B Shadow 評価 CLI."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import pandas as pd

from vanguard.analysis.decision_read_shadow import evaluate_decision_read_shadow_from_predictions

MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
MID4_WEEKS = ("2026w10", "2026w11", "2026w12", "2026w13")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="DECISION READ 01/02 Shadow 寄与を層 B で評価する")
    p.add_argument("--eval-id", default=datetime.now(tz=UTC).strftime("%Y%m%d"))
    p.add_argument("--weeks", default=",".join(MID4_WEEKS))
    p.add_argument("--predictions-root", type=Path, default=MVP_WEEKLY_DIR)
    p.add_argument("--output-root", type=Path, default=None)
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    week_labels = [w.strip() for w in str(args.weeks).split(",") if w.strip()]
    output_root = args.output_root or Path(f"artifacts/decision_shadow/p9_read_{args.eval_id}")
    output_root.mkdir(parents=True, exist_ok=True)

    weeks_payload: list[dict[str, object]] = []
    for week_label in week_labels:
        pred_path = args.predictions_root / f"{week_label}_predictions_meta_week.csv"
        if not pred_path.is_file():
            weeks_payload.append({"week_label": week_label, "status": "FAIL", "error": f"missing {pred_path}"})
            continue
        pred = pd.read_csv(pred_path)
        result = evaluate_decision_read_shadow_from_predictions(pred)
        weeks_payload.append({"week_label": week_label, "status": "PASS", **result})

    def _as_int(value: object) -> int:
        return int(value) if isinstance(value, (int, float, str)) else 0

    total_rows = sum(_as_int(w.get("n_predictions_rows", 0)) for w in weeks_payload if w.get("status") == "PASS")
    fired_01 = 0
    fired_02 = 0
    for w in weeks_payload:
        if w.get("status") != "PASS":
            continue
        shadow_raw = w.get("decision_read_shadow")
        if not isinstance(shadow_raw, dict):
            continue
        shadow = cast(dict[str, object], shadow_raw)
        fired_01 += _as_int(shadow.get("read_01_fired") or 0)
        fired_02 += _as_int(shadow.get("read_02_fired") or 0)
    summary = {
        "eval_id": str(args.eval_id),
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "week_labels": week_labels,
        "weeks": weeks_payload,
        "aggregate": {
            "n_predictions_rows": total_rows,
            "read_01_fired_total": fired_01,
            "read_02_fired_total": fired_02,
            "read_01_fire_rate": fired_01 / total_rows if total_rows else 0.0,
            "read_02_fire_rate": fired_02 / total_rows if total_rows else 0.0,
        },
        "status": "PASS" if all(w.get("status") == "PASS" for w in weeks_payload) else "FAIL",
        "prod_go": False,
        "p5_dependency": "decision_dataset v0.2 + race-meta (P5 Phase 5.A prep)",
    }
    out_path = output_root / f"p9_read_shadow_{args.eval_id}.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": summary["status"], "output": str(out_path)}, ensure_ascii=False))  # noqa: T201
    if summary["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
