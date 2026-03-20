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
    parser.add_argument(
        "--output-no-bet-detail-csv-path",
        default="artifacts/monitoring/mvp_weekly/no_bet_reason_by_type_detail.csv",
    )
    parser.add_argument("--week-label-regex", default=r"^\d{4}[wW]\d{2}$", help="集計対象の週ラベル正規表現")
    return parser.parse_args()


BET_TYPE_KEYS = ("win", "show", "wide")
METRICS_KEYS = ("n_bets", "roi", "hit_rate")


def _flatten_metrics_by_bet_type(mbt: object) -> dict[str, object]:
    """metrics_by_bet_type を比較表のフラット列に展開する."""
    flat: dict[str, object] = {}
    mbt_dict = {str(k): v for k, v in mbt.items()} if isinstance(mbt, dict) else {}
    for bt in BET_TYPE_KEYS:
        m_raw = mbt_dict.get(bt, {})
        m = {str(k): v for k, v in m_raw.items()} if isinstance(m_raw, dict) else {}
        for mk in METRICS_KEYS:
            col = f"{bt}_{mk}"
            flat[col] = m.get(mk, "")
    return flat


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
    detail_rows: list[dict[str, object]] = []
    for e in entries:
        week_label = str(e.get("week_label", ""))
        if not pattern.match(week_label):
            continue
        traceability = e.get("traceability", {})
        data_range = traceability.get("data_range", {}) if isinstance(traceability, dict) else {}
        op = e.get("operation_recommendation", {})
        slippage = e.get("slippage_band_monitoring", {})
        no_bet_monitoring = e.get("no_bet_monitoring", {})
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
                "no_bet_rate": float(e.get("no_bet_rate", 0.0)),
                "no_bet_rate_by_bet_type": json.dumps(
                    e.get("no_bet_rate_by_bet_type", {}),
                    ensure_ascii=False,
                    sort_keys=True,
                ),
                "no_bet_reason_top": str(e.get("no_bet_reason_top", "")),
                "consecutive_no_bet_races": int(e.get("consecutive_no_bet_races", 0)),
                "no_bet_warn_bet_types": json.dumps(
                    e.get("no_bet_warn_bet_types", []),
                    ensure_ascii=False,
                ),
                "no_bet_stop_bet_types": json.dumps(
                    e.get("no_bet_stop_bet_types", []),
                    ensure_ascii=False,
                ),
                "no_bet_reason_distribution_by_bet_type": (
                    json.dumps(
                        no_bet_monitoring.get("no_bet_reason_distribution_by_bet_type", {}),
                        ensure_ascii=False,
                        sort_keys=True,
                    )
                    if isinstance(no_bet_monitoring, dict)
                    else "{}"
                ),
                "cg1_count_eligible": bool(e.get("cg1_count_eligible", False)),
                "data_range_start": str(data_range.get("data_range_start", "")) if isinstance(data_range, dict) else "",
                "data_range_end": str(data_range.get("data_range_end", "")) if isinstance(data_range, dict) else "",
                **_flatten_metrics_by_bet_type(e.get("metrics_by_bet_type", {})),
            }
        )
        if isinstance(no_bet_monitoring, dict):
            by_bet_type = no_bet_monitoring.get("no_bet_reason_distribution_by_bet_type", {})
            if isinstance(by_bet_type, dict):
                for bet_type, reason_map in by_bet_type.items():
                    if not isinstance(reason_map, dict):
                        continue
                    for reason, count in reason_map.items():
                        detail_rows.append(
                            {
                                "week_label": week_label,
                                "bet_type": str(bet_type),
                                "reason": str(reason),
                                "count": int(count),
                            }
                        )

    df = pd.DataFrame(rows).sort_values("week_label").reset_index(drop=True) if rows else pd.DataFrame()
    detail_df = (
        pd.DataFrame(detail_rows).sort_values(["week_label", "bet_type", "reason"]).reset_index(drop=True)
        if detail_rows
        else pd.DataFrame(columns=["week_label", "bet_type", "reason", "count"])
    )
    out_csv = Path(args.output_csv_path)
    out_md = Path(args.output_md_path)
    out_detail_csv = Path(args.output_no_bet_detail_csv_path)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_detail_csv.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    detail_df.to_csv(out_detail_csv, index=False)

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
        detail_rows=len(detail_df),
        output_csv_path=str(out_csv),
        output_md_path=str(out_md),
        output_no_bet_detail_csv_path=str(out_detail_csv),
    )


if __name__ == "__main__":
    main()
