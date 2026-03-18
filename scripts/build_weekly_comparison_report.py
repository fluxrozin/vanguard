"""週次サマリJSONを横断して比較レポートを生成する."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="週次比較レポートを生成する")
    parser.add_argument("--progress-path", default="artifacts/monitoring/mvp_weekly/progress.json")
    parser.add_argument("--output-csv-path", default="artifacts/monitoring/mvp_weekly/weekly_comparison.csv")
    parser.add_argument("--output-md-path", default="artifacts/monitoring/mvp_weekly/weekly_comparison.md")
    parser.add_argument("--week-label-regex", default=r"^\d{4}[wW]\d{2}$", help="集計対象の週ラベル正規表現")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    progress_path = Path(args.progress_path)
    if not progress_path.exists():
        msg = f"progress が存在しない: {progress_path}"
        raise FileNotFoundError(msg)

    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    entries = progress.get("entries", [])
    pattern = re.compile(args.week_label_regex)

    rows: list[dict[str, object]] = []
    for e in entries:
        week_label = str(e.get("week_label", ""))
        if not pattern.match(week_label):
            continue
        traceability = e.get("traceability", {})
        data_range = traceability.get("data_range", {}) if isinstance(traceability, dict) else {}
        op = e.get("operation_recommendation", {})
        slippage = e.get("slippage_band_monitoring", {})
        rows.append(
            {
                "week_label": week_label,
                "n_bets": int(e.get("n_bets", 0)),
                "roi_proxy_corrected": float(e.get("roi_proxy_corrected", 0.0)),
                "max_drawdown": float(e.get("max_drawdown", 0.0)),
                "cf_drift_status": str(e.get("cf_drift_status", "")),
                "cf_drift_rate": float(e.get("cf_drift_rate", 0.0)),
                "recommended_action": str(op.get("action", "")) if isinstance(op, dict) else "",
                "recommended_bet_size_scale": (
                    float(op.get("recommended_bet_size_scale", 1.0)) if isinstance(op, dict) else 1.0
                ),
                "worst_slippage_band": (str(slippage.get("worst_band", "")) if isinstance(slippage, dict) else ""),
                "worst_slippage_impact_band": (
                    float(slippage.get("worst_slippage_impact_band", 0.0)) if isinstance(slippage, dict) else 0.0
                ),
                "cg1_count_eligible": bool(e.get("cg1_count_eligible", False)),
                "data_range_start": str(data_range.get("data_range_start", "")) if isinstance(data_range, dict) else "",
                "data_range_end": str(data_range.get("data_range_end", "")) if isinstance(data_range, dict) else "",
            }
        )

    df = pd.DataFrame(rows).sort_values("week_label").reset_index(drop=True) if rows else pd.DataFrame()
    out_csv = Path(args.output_csv_path)
    out_md = Path(args.output_md_path)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)

    if df.empty:
        md = "# Weekly Comparison\n\n対象週データが存在しない。\n"
    else:
        cols = list(df.columns)
        header = "| " + " | ".join(cols) + " |"
        sep = "| " + " | ".join(["---"] * len(cols)) + " |"
        body_lines = []
        for row in df.itertuples(index=False):
            body_lines.append("| " + " | ".join(str(v) for v in row) + " |")
        md = "# Weekly Comparison\n\n" + "\n".join([header, sep, *body_lines]) + "\n"
    out_md.write_text(md, encoding="utf-8")

    logger.info(
        "週次比較レポート生成が完了",
        rows=len(df),
        output_csv_path=str(out_csv),
        output_md_path=str(out_md),
    )


if __name__ == "__main__":
    main()
