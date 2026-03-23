"""shadow A/B 比較の週次結果を横断集計する."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="shadow A/B 比較の週次横断レポートを生成する")
    parser.add_argument(
        "--input-dir",
        default="artifacts/monitoring/mvp_weekly/shadow_comparison",
        help="週次 shadow 比較CSVのディレクトリ",
    )
    parser.add_argument(
        "--output-summary-csv-path",
        default="artifacts/monitoring/mvp_weekly/shadow_comparison/summary.csv",
        help="集計サマリCSVの出力先",
    )
    parser.add_argument(
        "--output-summary-md-path",
        default="artifacts/monitoring/mvp_weekly/shadow_comparison/summary.md",
        help="集計サマリMarkdownの出力先",
    )
    parser.add_argument(
        "--output-detail-csv-path",
        default="artifacts/monitoring/mvp_weekly/shadow_comparison/detail_all_weeks.csv",
        help="詳細行CSVの出力先",
    )
    parser.add_argument(
        "--min-weeks-for-decision",
        type=int,
        default=4,
        help="判定に必要な最低週数",
    )
    parser.add_argument(
        "--adopt-min-roi-not-worse-rate",
        type=float,
        default=0.70,
        help="候補(維持可): roi 非劣化週の割合の下限 (合議 D2 緩和後の既定 0.70)",
    )
    parser.add_argument(
        "--adopt-min-n-bets-not-worse-rate",
        type=float,
        default=0.25,
        help="候補(維持可): n_bets 非劣化週の割合の下限 (合議 D2 緩和後の既定 0.25)",
    )
    parser.add_argument(
        "--adopt-min-max-drawdown-not-worse-rate",
        type=float,
        default=0.70,
        help="候補(維持可): max_drawdown 非劣化週の割合の下限 (合議 D2 緩和後の既定 0.70)",
    )
    return parser.parse_args()


def _load_shadow_rows(input_dir: Path) -> pd.DataFrame:
    csv_paths = sorted(input_dir.glob("*_shadow_comparison.csv"))
    if not csv_paths:
        return pd.DataFrame()

    frames: list[pd.DataFrame] = []
    for path in csv_paths:
        df = pd.read_csv(path)
        if df.empty:
            continue
        df["source_path"] = str(path)
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    out["week_label"] = out["week_label"].astype(str)
    out["variant_label"] = out["variant_label"].astype(str)
    out["is_primary"] = out["is_primary"].astype(bool)
    return out


def _build_summary(
    detail_df: pd.DataFrame,
    *,
    min_weeks_for_decision: int,
    adopt_min_roi_not_worse_rate: float,
    adopt_min_n_bets_not_worse_rate: float,
    adopt_min_max_drawdown_not_worse_rate: float,
) -> pd.DataFrame:
    variant_df = detail_df[~detail_df["is_primary"]].copy()
    if variant_df.empty:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for variant_label, group in variant_df.groupby("variant_label", sort=True):
        weeks_observed = int(group["week_label"].nunique())
        roi_delta = pd.to_numeric(group["delta_roi_proxy_corrected_vs_primary"], errors="coerce")
        n_bets_delta = pd.to_numeric(group["delta_n_bets_vs_primary"], errors="coerce")
        max_dd_delta = pd.to_numeric(group["delta_max_drawdown_vs_primary"], errors="coerce")

        roi_not_worse_count = int((roi_delta >= 0).sum())
        roi_better_count = int((roi_delta > 0).sum())
        n_bets_not_worse_count = int((n_bets_delta >= 0).sum())
        dd_not_worse_count = int((max_dd_delta >= 0).sum())

        roi_not_worse_rate = roi_not_worse_count / weeks_observed if weeks_observed > 0 else 0.0
        n_bets_not_worse_rate = n_bets_not_worse_count / weeks_observed if weeks_observed > 0 else 0.0
        dd_not_worse_rate = dd_not_worse_count / weeks_observed if weeks_observed > 0 else 0.0

        if weeks_observed < min_weeks_for_decision:
            decision = "保留(週数不足)"
        elif (
            roi_not_worse_rate >= float(adopt_min_roi_not_worse_rate)
            and n_bets_not_worse_rate >= float(adopt_min_n_bets_not_worse_rate)
            and dd_not_worse_rate >= float(adopt_min_max_drawdown_not_worse_rate)
        ):
            decision = "候補(維持可)"
        else:
            decision = "候補(不利)"

        rows.append(
            {
                "variant_label": variant_label,
                "weeks_observed": weeks_observed,
                "roi_not_worse_weeks": roi_not_worse_count,
                "roi_better_weeks": roi_better_count,
                "n_bets_not_worse_weeks": n_bets_not_worse_count,
                "max_drawdown_not_worse_weeks": dd_not_worse_count,
                "mean_delta_roi_proxy_corrected_vs_primary": float(roi_delta.mean()),
                "median_delta_roi_proxy_corrected_vs_primary": float(roi_delta.median()),
                "mean_delta_n_bets_vs_primary": float(n_bets_delta.mean()),
                "median_delta_n_bets_vs_primary": float(n_bets_delta.median()),
                "mean_delta_max_drawdown_vs_primary": float(max_dd_delta.mean()),
                "median_delta_max_drawdown_vs_primary": float(max_dd_delta.median()),
                "roi_not_worse_rate": roi_not_worse_rate,
                "n_bets_not_worse_rate": n_bets_not_worse_rate,
                "max_drawdown_not_worse_rate": dd_not_worse_rate,
                "decision": decision,
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["decision", "mean_delta_roi_proxy_corrected_vs_primary", "mean_delta_n_bets_vs_primary"],
        ascending=[True, False, False],
    )


def _to_markdown(df: pd.DataFrame, *, title: str) -> str:
    if df.empty:
        return f"# {title}\n\n対象データが存在しない。\n"
    cols = list(df.columns)
    header = "| " + " | ".join(cols) + " |"
    sep = "| " + " | ".join(["---"] * len(cols)) + " |"
    body_lines = []
    for row in df.itertuples(index=False):
        body_lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return f"# {title}\n\n" + "\n".join([header, sep, *body_lines]) + "\n"


def main() -> None:
    args = _parse_args()
    input_dir = Path(args.input_dir)
    out_summary_csv = Path(args.output_summary_csv_path)
    out_summary_md = Path(args.output_summary_md_path)
    out_detail_csv = Path(args.output_detail_csv_path)

    out_summary_csv.parent.mkdir(parents=True, exist_ok=True)
    out_summary_md.parent.mkdir(parents=True, exist_ok=True)
    out_detail_csv.parent.mkdir(parents=True, exist_ok=True)

    detail_df = _load_shadow_rows(input_dir)
    if detail_df.empty:
        pd.DataFrame().to_csv(out_detail_csv, index=False)
        pd.DataFrame().to_csv(out_summary_csv, index=False)
        out_summary_md.write_text(_to_markdown(pd.DataFrame(), title="Shadow Comparison Summary"), encoding="utf-8")
        logger.warning("shadow比較入力がないため空レポートを出力", input_dir=str(input_dir))
        return

    detail_df = detail_df.sort_values(["week_label", "variant_label"]).reset_index(drop=True)
    summary_df = _build_summary(
        detail_df,
        min_weeks_for_decision=max(1, int(args.min_weeks_for_decision)),
        adopt_min_roi_not_worse_rate=float(args.adopt_min_roi_not_worse_rate),
        adopt_min_n_bets_not_worse_rate=float(args.adopt_min_n_bets_not_worse_rate),
        adopt_min_max_drawdown_not_worse_rate=float(args.adopt_min_max_drawdown_not_worse_rate),
    )

    detail_df.to_csv(out_detail_csv, index=False)
    summary_df.to_csv(out_summary_csv, index=False)
    out_summary_md.write_text(_to_markdown(summary_df, title="Shadow Comparison Summary"), encoding="utf-8")
    logger.info(
        "shadow比較週次レポートを生成",
        input_dir=str(input_dir),
        output_summary_csv_path=str(out_summary_csv),
        output_summary_md_path=str(out_summary_md),
        output_detail_csv_path=str(out_detail_csv),
        detail_rows=len(detail_df),
        summary_rows=len(summary_df),
    )


if __name__ == "__main__":
    main()
