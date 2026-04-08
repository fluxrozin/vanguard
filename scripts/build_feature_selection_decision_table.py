"""P1-1 Step4: 特徴量採用判定テーブルを生成するスクリプト."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()

DEFAULT_SINGLE_PATH = (
    "artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-193948.csv"
)
DEFAULT_GROUP_PATH = "artifacts/feature_exploration/meta_group_screening/group_screening_20260318-200039.csv"
DEFAULT_OUTPUT_DIR = "artifacts/feature_exploration/decision_tables"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="特徴量採用判定テーブル生成")
    parser.add_argument("--single-path", default=DEFAULT_SINGLE_PATH, help="単列ablation結果CSV")
    parser.add_argument("--group-path", default=DEFAULT_GROUP_PATH, help="グループablation結果CSV")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="判定テーブル出力先")
    return parser.parse_args()


def _single_decision(delta_roi: float) -> tuple[str, str]:
    if delta_roi >= 0.0:
        return "切り離し候補", "除外してもROI劣化がない"
    if delta_roi <= -0.15:
        return "採用維持(高)", "除外時のROI悪化が大きい"
    if delta_roi <= -0.05:
        return "採用維持", "除外時にROI悪化が確認できる"
    return "再検証", "寄与はあるが悪化幅が小さい"


def _group_decision(delta_roi: float) -> tuple[str, str]:
    if delta_roi >= 0.0:
        return "切り離し候補", "除外してもROI劣化がない"
    if delta_roi <= -0.10:
        return "採用維持(高)", "グループ除外でROIが大幅悪化する"
    if delta_roi <= -0.04:
        return "採用維持", "グループ除外でROI悪化が確認できる"
    return "再検証", "寄与はあるが悪化幅が小さい"


def _to_single_table(df: pd.DataFrame) -> pd.DataFrame:
    work = df[["candidate_column", "delta_roi_proxy_corrected", "delta_n_bets"]].copy()
    work = work.rename(columns={"candidate_column": "item_name"})
    work["item_type"] = "single_column"
    decisions = work["delta_roi_proxy_corrected"].map(_single_decision)
    work["decision"] = decisions.map(lambda x: x[0])
    work["decision_reason"] = decisions.map(lambda x: x[1])
    return work


def _to_group_table(df: pd.DataFrame) -> pd.DataFrame:
    work = df[["group_name", "delta_roi_proxy_corrected", "delta_n_bets", "dropped_count"]].copy()
    work = work.rename(columns={"group_name": "item_name"})
    work["item_type"] = "feature_group"
    decisions = work["delta_roi_proxy_corrected"].map(_group_decision)
    work["decision"] = decisions.map(lambda x: x[0])
    work["decision_reason"] = decisions.map(lambda x: x[1])
    return work


def _write_markdown(
    *,
    path: Path,
    single_table: pd.DataFrame,
    group_table: pd.DataFrame,
    merged: pd.DataFrame,
) -> None:
    lines: list[str] = []
    lines.append("# 特徴量採用判定テーブル")
    lines.append("")
    lines.append("## 判定サマリ")
    lines.append("")
    decision_counts = merged["decision"].value_counts().to_dict()
    for key in ("採用維持(高)", "採用維持", "再検証", "切り離し候補"):
        lines.append(f"- {key}: {decision_counts.get(key, 0)}")
    lines.append("")
    lines.append("## グループ判定")
    lines.append("")
    lines.append("| group_name | delta_roi_proxy_corrected | delta_n_bets | decision |")
    lines.append("| --- | ---: | ---: | --- |")
    for _, row in group_table.sort_values("delta_roi_proxy_corrected").iterrows():
        line = (
            f"| {row['item_name']} | "
            f"{row['delta_roi_proxy_corrected']:.6f} | "
            f"{int(row['delta_n_bets'])} | "
            f"{row['decision']} |"
        )
        lines.append(line)
    lines.append("")
    lines.append("## 単列判定(上位10)")
    lines.append("")
    lines.append("| column | delta_roi_proxy_corrected | delta_n_bets | decision |")
    lines.append("| --- | ---: | ---: | --- |")
    single_sorted = single_table.sort_values("delta_roi_proxy_corrected")
    for _, row in single_sorted.head(10).iterrows():
        line = (
            f"| {row['item_name']} | "
            f"{row['delta_roi_proxy_corrected']:.6f} | "
            f"{int(row['delta_n_bets'])} | "
            f"{row['decision']} |"
        )
        lines.append(line)
    lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = _parse_args()
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    single_df = pd.read_csv(args.single_path)
    group_df = pd.read_csv(args.group_path)

    single_table = _to_single_table(single_df)
    group_table = _to_group_table(group_df)
    merged = pd.concat([single_table, group_table], ignore_index=True)
    merged = merged.sort_values(
        ["decision", "delta_roi_proxy_corrected"],
        ascending=[True, True],
    ).reset_index(drop=True)

    csv_path = output_dir / f"feature_selection_decision_{ts}.csv"
    json_path = output_dir / f"feature_selection_decision_{ts}.json"
    md_path = output_dir / f"feature_selection_decision_{ts}.md"

    merged.to_csv(csv_path, index=False)
    summary = {
        "timestamp": ts,
        "single_path": args.single_path,
        "group_path": args.group_path,
        "output_csv_path": str(csv_path),
        "output_markdown_path": str(md_path),
        "counts": merged["decision"].value_counts().to_dict(),
    }
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_markdown(path=md_path, single_table=single_table, group_table=group_table, merged=merged)

    logger.info(
        "判定テーブル生成完了",
        output_csv_path=str(csv_path),
        output_json_path=str(json_path),
        output_markdown_path=str(md_path),
        total_rows=len(merged),
        decision_counts=summary["counts"],
    )


if __name__ == "__main__":
    main()
