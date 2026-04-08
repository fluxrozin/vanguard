#!/usr/bin/env python3
"""P4-5 棚卸し: feature_column_inventory と data_loader / get_feature_columns のギャップを CSV に出す.

inventory は全テーブル行を `p45_feature_inventory_vs_loader_all_tables.csv` に出力する。
`race_entry_stats` は従来どおり `referenced_as_res_column` 付きで
`p45_race_entry_stats_inventory_vs_loader_res.csv` にも出力する。

DB 接続不要。成果物は `artifacts/feature_exploration/` に書き込む。

Examples:
    uv run python scripts/report_feature_inventory_loader_gap.py
    uv run python scripts/report_feature_inventory_loader_gap.py \\
        --inventory artifacts/feature_exploration/feature_column_inventory.csv \\
        --output-dir artifacts/feature_exploration
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import structlog

from vanguard.analysis.features import get_feature_columns, get_target_encoding_columns
from vanguard.analysis.inventory_loader_reference import inventory_column_match_in_loader, load_data_loader_source
from vanguard.analysis.loader_merged_column_sets import (
    ENTRY_STATS_LOADER_OUTPUT_COLUMNS,
    EXPANDED_STATS_LOADER_OUTPUT_COLUMNS,
    PREV_K_POSITION_PILOT_COLUMNS,
)

logger = structlog.get_logger()


def _max_static_model_columns() -> list[str]:
    """オプションをすべて有効化したときの静的特徴名 (TE 除く)."""
    return get_feature_columns(
        include_odds=True,
        expanded=True,
        tier2=True,
        include_structured_comment=True,
        include_structured_comment_split=True,
        include_mining=True,
        include_burden=True,
        include_cross=True,
        include_sire_stats=True,
        include_synthetic=True,
    )


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--inventory",
        type=Path,
        default=Path("artifacts/feature_exploration/feature_column_inventory.csv"),
        help="feature_column_inventory CSV のパス",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/feature_exploration"),
        help="出力 CSV を置くディレクトリ",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="リポジトリルート (省略時は自動推定)",
    )
    args = parser.parse_args()

    repo_root = args.repo_root
    if repo_root is None:
        repo_root = Path(__file__).resolve().parents[1]

    inv_path = args.inventory if args.inventory.is_absolute() else repo_root / args.inventory
    out_dir = args.output_dir if args.output_dir.is_absolute() else repo_root / args.output_dir

    loader_raw = load_data_loader_source(repo_root)

    max_model = set(_max_static_model_columns())
    te_cols = set(get_target_encoding_columns(expanded=False)) | set(get_target_encoding_columns(expanded=True))
    max_model_with_te = max_model | te_cols

    entry_out = set(ENTRY_STATS_LOADER_OUTPUT_COLUMNS)
    expanded_out = set(EXPANDED_STATS_LOADER_OUTPUT_COLUMNS)
    prev_k_out = set(PREV_K_POSITION_PILOT_COLUMNS)
    merged_from_stats_loaders = entry_out | expanded_out | prev_k_out

    rows_res_only: list[dict[str, str]] = []
    rows_all: list[dict[str, str]] = []
    if inv_path.is_file():
        with inv_path.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                table = (row.get("table_name") or "").strip()
                col = (row.get("column_name") or "").strip()
                if not table or not col:
                    continue
                matched, detail = inventory_column_match_in_loader(table, col, loader_source=loader_raw)
                leak = (row.get("leak_risk") or "").strip()
                scope = (row.get("candidate_scope") or "").strip()
                rows_all.append(
                    {
                        "table_name": table,
                        "column_name": col,
                        "referenced_in_loader_sql": str(matched),
                        "loader_match_detail": detail,
                        "leak_risk": leak,
                        "candidate_scope": scope,
                    }
                )
                if table == "race_entry_stats":
                    rows_res_only.append(
                        {
                            "table_name": table,
                            "column_name": col,
                            "referenced_as_res_column": str(matched and detail.startswith("alias:res")),
                            "leak_risk": leak,
                            "candidate_scope": scope,
                        }
                    )
    _write_csv(out_dir / "p45_feature_inventory_vs_loader_all_tables.csv", rows_all)
    _write_csv(out_dir / "p45_race_entry_stats_inventory_vs_loader_res.csv", rows_res_only)

    rows_loader_to_model: list[dict[str, str]] = []
    for name in sorted(merged_from_stats_loaders):
        rows_loader_to_model.append(
            {
                "loader_column": name,
                "from_entry_stats_sql": str(name in entry_out),
                "from_expanded_stats_sql": str(name in expanded_out),
                "in_get_feature_columns_all_on": str(name in max_model),
                "in_model_effective_max_including_te": str(name in max_model_with_te),
            }
        )
    _write_csv(out_dir / "p45_loader_output_vs_get_feature_columns.csv", rows_loader_to_model)

    uncovered = sorted(merged_from_stats_loaders - max_model - te_cols)
    note = "ローダ出力だが get_feature_columns(全オン) と TE に含まれない"
    rows_uncovered: list[dict[str, str]] = [{"loader_column": c, "note": note} for c in uncovered]
    _write_csv(out_dir / "p45_loader_columns_not_in_model_allowlist.csv", rows_uncovered)

    logger.info(
        "P4-5 棚卸しレポートを出力",
        inventory_all_tables=str(out_dir / "p45_feature_inventory_vs_loader_all_tables.csv"),
        inventory_vs_res=str(out_dir / "p45_race_entry_stats_inventory_vs_loader_res.csv"),
        loader_vs_model=str(out_dir / "p45_loader_output_vs_get_feature_columns.csv"),
        uncovered=str(out_dir / "p45_loader_columns_not_in_model_allowlist.csv"),
        all_tables_inventory_rows=len(rows_all),
        race_entry_stats_inventory_rows=len(rows_res_only),
        loader_columns_not_in_allowlist=len(uncovered),
    )


if __name__ == "__main__":
    main()
