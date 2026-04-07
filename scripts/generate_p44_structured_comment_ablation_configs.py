#!/usr/bin/env python3
"""P4-4 段階 1 用: 本番 `sc_only` 相当の母集団から 1 列ずつ落とした `custom` ablation TOML を生成する.

`structured_comment_ablation = "custom"` と `structured_comment_keep_features` を書き込む。
ベース TOML は `structured_comment_ablation = "sc_only"` を 1 箇所含むことが前提である。

Examples:
    uv run python scripts/generate_p44_structured_comment_ablation_configs.py
    uv run task analysis:generate-p44-structured-comment-ablation-configs
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import structlog

from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.structured_comment_ablation_toml import (
    STRUCTURED_COMMENT_SC_ONLY_BASELINE,
    inject_structured_comment_custom_block,
    replace_run_section_name,
)

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-config",
        type=Path,
        default=Path("configs/backtest/unified_opt_best_t67_fsd21.toml"),
        help="structured_comment_ablation=sc_only のベース TOML",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("configs/backtest/generated_p44_sc_ablation"),
        help="生成 TOML と manifest を出力するディレクトリ",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="リポジトリルート (省略時はカレント)",
    )
    args = parser.parse_args()
    root = args.repo_root or Path.cwd()
    base_path = args.base_config if args.base_config.is_absolute() else root / args.base_config
    out_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir

    base_text = base_path.read_text(encoding="utf-8")
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_rows: list[dict[str, str]] = []
    base_stem = base_path.stem

    for dropped in STRUCTURED_COMMENT_SC_ONLY_BASELINE:
        keep = [c for c in STRUCTURED_COMMENT_SC_ONLY_BASELINE if c != dropped]
        patched = inject_structured_comment_custom_block(base_text, keep)
        new_name = f"{base_stem}_p44_drop_{dropped}"
        patched = replace_run_section_name(patched, new_name)
        out_path = out_dir / f"{new_name}.toml"
        out_path.write_text(patched, encoding="utf-8")
        load_config(out_path)
        try:
            rel = str(out_path.resolve().relative_to(root.resolve()))
        except ValueError:
            rel = str(out_path.resolve())
        manifest_rows.append(
            {
                "dropped_column": dropped,
                "config_path": rel,
                "run_name": new_name,
            }
        )

    manifest_path = out_dir / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dropped_column", "config_path", "run_name"])
        w.writeheader()
        w.writerows(manifest_rows)

    logger.info(
        "P4-4 sc 単列落とし TOML を生成",
        n_configs=len(manifest_rows),
        manifest=str(manifest_path),
        output_dir=str(out_dir),
    )


if __name__ == "__main__":
    main()
