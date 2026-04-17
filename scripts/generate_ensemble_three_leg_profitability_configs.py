#!/usr/bin/env python3
"""P4-1 フォロー: ツリーアンサンブル (2 / 3 脚) の profitability_runner 用 TOML を格子生成する.

ベース TOML の [run] / [period] / [model] (ensemble 未設定) を複製し、`ensemble_*` を注入する。
T1-5 を満たさない (w_lgb, share) はスキップする。

Examples:
    uv run python scripts/generate_ensemble_three_leg_profitability_configs.py
    uv run task analysis:generate-ensemble-three-leg-configs
    uv run python scripts/generate_ensemble_three_leg_profitability_configs.py --only-run-names CELL_ID --strategy-1x1
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import structlog

from vanguard.analysis.model import _ensemble_tree_weights
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.structured_comment_ablation_toml import replace_run_section_name

logger = structlog.get_logger()

_DEFAULT_W_LGB = (0.7, 0.8, 0.9, 0.92, 0.94, 0.96, 0.98)
_DEFAULT_SHARE = (0.3, 0.5, 0.7)


def _t1_5_ok(*, w_lgb: float, share: float, include_xgb: bool) -> bool:
    w_lgb_f, w_cat, w_xgb = _ensemble_tree_weights(
        ensemble_lgbm_weight=w_lgb,
        ensemble_catboost_share_of_secondary=share,
        ensemble_include_xgboost=include_xgb,
    )
    tol = 1e-9
    cat_ok = not (w_cat > tol and w_lgb_f + tol < w_cat)
    xgb_ok = not (w_xgb > tol and w_lgb_f + tol < w_xgb)
    return cat_ok and xgb_ok


def _inject_ensemble(
    text: str,
    *,
    w_lgb: float,
    share: float,
    include_xgboost: bool,
) -> str:
    if "ensemble = " in text:
        msg = "ベース TOML に既に ensemble キーがある。未設定の母 TOML を指定すること。"
        raise ValueError(msg)
    needle = "lgbm_params = "
    pos = text.find(needle)
    if pos < 0:
        msg = "lgbm_params 行が見つからない"
        raise ValueError(msg)
    line_end = text.find("\n", pos)
    if line_end < 0:
        line_end = len(text)
    block = f"""
ensemble = true
ensemble_mode = "blend"
ensemble_include_xgboost = {str(include_xgboost).lower()}
ensemble_lgbm_weight = {w_lgb}
ensemble_catboost_share_of_secondary = {share}
"""
    return text[: line_end + 1] + block + text[line_end + 1 :]


def _optional_strategy_1x1(text: str) -> str:
    """戦略を EV 0.30 とスリッページ 3% の 1x1 のみに縮小 (試行コスト削減用)。"""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("ev_thresholds = "):
            out.append("ev_thresholds = [0.30]\n")
        elif stripped.startswith("odds_slippage_rates = "):
            out.append("odds_slippage_rates = [0.03]\n")
        else:
            out.append(line)
    return "".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base-config",
        type=Path,
        default=Path("configs/backtest/unified_opt_best_t67_fsd21.toml"),
        help="ensemble 未設定のベース TOML",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("configs/backtest/generated_ensemble_three_leg"),
        help="生成先 (manifest.csv を含む)",
    )
    parser.add_argument(
        "--lgbm-weights",
        nargs="+",
        type=float,
        default=list(_DEFAULT_W_LGB),
        metavar="W",
        help="ensemble_lgbm_weight のグリッド",
    )
    parser.add_argument(
        "--catboost-share-grid",
        nargs="+",
        type=float,
        default=list(_DEFAULT_SHARE),
        metavar="S",
        help="3 脚時: ensemble_catboost_share_of_secondary のグリッド",
    )
    parser.add_argument(
        "--two-leg-only",
        action="store_true",
        help="ensemble_include_xgboost=false (LGBM+Cat のみ)",
    )
    parser.add_argument(
        "--strategy-1x1",
        action="store_true",
        help="ev_thresholds と odds_slippage_rates を 1x1 に上書き",
    )
    parser.add_argument(
        "--only-run-names",
        nargs="+",
        default=None,
        metavar="RUN_NAME",
        help="指定時は run_name が一致するセルのみ生成する (フェーズ 2 続きの部分格子用)",
    )
    parser.add_argument("--repo-root", type=Path, default=None, help="リポジトリルート (省略時はカレント)")
    args = parser.parse_args()

    root = args.repo_root or Path.cwd()
    base_path = args.base_config if args.base_config.is_absolute() else root / args.base_config
    out_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir

    include_xgb = not args.two_leg_only
    for s in args.catboost_share_grid:
        if not 0.0 <= s <= 1.0:
            msg = f"share は 0〜1 が必要: {s}"
            raise SystemExit(msg)

    base_text = base_path.read_text(encoding="utf-8")
    base_stem = base_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_rows: list[dict[str, str]] = []
    only_names: set[str] | None = set(args.only_run_names) if args.only_run_names else None

    share_loop = (0.5,) if not include_xgb else tuple(args.catboost_share_grid)

    for w_lgb in args.lgbm_weights:
        for share in share_loop:
            if not _t1_5_ok(w_lgb=w_lgb, share=share, include_xgb=include_xgb):
                logger.info("T1-5 によりスキップ", w_lgb=w_lgb, share=share, three_leg=include_xgb)
                continue
            w_lgb_f, w_cat, w_xgb = _ensemble_tree_weights(
                ensemble_lgbm_weight=w_lgb,
                ensemble_catboost_share_of_secondary=share,
                ensemble_include_xgboost=include_xgb,
            )
            leg_tag = "2leg" if not include_xgb else "3leg"
            wi = round(w_lgb * 100)
            si = round(share * 100)
            run_name = f"{base_stem}_{leg_tag}_w{wi:03d}_s{si:03d}"
            if only_names is not None and run_name not in only_names:
                continue
            patched = _inject_ensemble(base_text, w_lgb=w_lgb, share=share, include_xgboost=include_xgb)
            patched = replace_run_section_name(patched, run_name)
            if args.strategy_1x1:
                patched = _optional_strategy_1x1(patched)
            out_path = out_dir / f"{run_name}.toml"
            out_path.write_text(patched, encoding="utf-8")
            load_config(out_path)
            try:
                rel = str(out_path.resolve().relative_to(root.resolve()))
            except ValueError:
                rel = str(out_path.resolve())
            manifest_rows.append(
                {
                    "cell_id": run_name,
                    "w_lgb": str(w_lgb_f),
                    "w_cat": str(w_cat),
                    "w_xgb": str(w_xgb),
                    "ensemble_catboost_share_of_secondary": str(share),
                    "three_leg": str(include_xgb).lower(),
                    "config_path": rel,
                    "run_name": run_name,
                }
            )
            logger.info("生成", path=str(out_path), w_lgb=w_lgb, share=share, three_leg=include_xgb)

    manifest_path = out_dir / "manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        fieldnames = [
            "cell_id",
            "w_lgb",
            "w_cat",
            "w_xgb",
            "ensemble_catboost_share_of_secondary",
            "three_leg",
            "config_path",
            "run_name",
        ]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(manifest_rows)

    if only_names is not None:
        produced = {r["run_name"] for r in manifest_rows}
        missing = sorted(only_names - produced)
        if missing:
            logger.warning("only-run-names の一部が格子に存在しない", missing=missing)
        if not manifest_rows:
            msg = "--only-run-names に一致するセルが0件である"
            raise SystemExit(msg)

    logger.info("完了", n_configs=len(manifest_rows), manifest=str(manifest_path))


if __name__ == "__main__":
    main()
