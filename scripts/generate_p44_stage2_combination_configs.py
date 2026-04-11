#!/usr/bin/env python3
"""P4-4 段階 2: sc_only 母集団から複数列同時落とし TOML を生成する.

事前登録した組み合わせのみ出力する (枚数上限)。
段階 1 ジェネレータと同じベース TOML 契約を用いる。

Examples:
    uv run python scripts/generate_p44_stage2_combination_configs.py
    uv run task analysis:generate-p44-stage2-combination-configs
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

# (combo_id, 落とす列名のタプル) — 証跡に枚数上限として固定
_STAGE2_COMBOS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "c01_equipment_rest",
        ("sc_equipment_change", "sc_rest_context_ord"),
    ),
    (
        "c02_prev_excuse_pair",
        ("sc_prev_excuse", "sc_prev_excuse_type_ord"),
    ),
    (
        "c03_equipment_rest_gate",
        ("sc_equipment_change", "sc_rest_context_ord", "sc_gate_concern"),
    ),
)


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
        default=Path("configs/backtest/generated_p44_sc_ablation_stage2"),
        help="生成 TOML と manifest を出力するディレクトリ",
    )
    parser.add_argument("--repo-root", type=Path, default=None, help="リポジトリルート (省略時はカレント)")
    args = parser.parse_args()
    root = args.repo_root or Path.cwd()
    base_path = args.base_config if args.base_config.is_absolute() else root / args.base_config
    out_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir

    base_text = base_path.read_text(encoding="utf-8")
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_rows: list[dict[str, str]] = []
    base_stem = base_path.stem

    for combo_id, dropped in _STAGE2_COMBOS:
        unknown = set(dropped) - set(STRUCTURED_COMMENT_SC_ONLY_BASELINE)
        if unknown:
            msg = f"未知の列: {unknown}"
            raise ValueError(msg)
        keep = [c for c in STRUCTURED_COMMENT_SC_ONLY_BASELINE if c not in dropped]
        patched = inject_structured_comment_custom_block(base_text, keep)
        new_name = f"{base_stem}_p44_stage2_{combo_id}"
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
                "combo_id": combo_id,
                "dropped_columns": " ".join(dropped),
                "config_path": rel,
                "run_name": new_name,
            }
        )

    manifest_path = out_dir / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["combo_id", "dropped_columns", "config_path", "run_name"])
        w.writeheader()
        w.writerows(manifest_rows)

    logger.info(
        "P4-4 段階2 組み合わせ TOML を生成",
        n_configs=len(manifest_rows),
        manifest=str(manifest_path),
    )


if __name__ == "__main__":
    main()
