#!/usr/bin/env python3
"""P4-5 Step 3: 最新の Stage1 predictions から build_meta_dataset → meta_model_runner を実行する.

前提: Step 1 (および任意で Step 2) が済み、`artifacts/backtest/<run.name>/.../predictions.csv` が存在すること。
DB 接続が必要である (build_meta_dataset が odds_anomaly を参照するため)。

使用例:
  uv run python scripts/p45_run_step3_meta_chain.py --scenarios grid
  uv run python scripts/p45_run_step3_meta_chain.py --scenarios all --fair-compare
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import structlog

logger = structlog.get_logger()

# Stage1 の [run].name → build_meta_dataset --config 用 profitability TOML
_RUN_NAME_TO_PROFITABILITY_TOML: dict[str, str] = {
    "unified_opt_best_t67_fsd21": "configs/backtest/unified_opt_best_t67_fsd21.toml",
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot.toml"
    ),
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot": (
        "configs/backtest/unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot.toml"
    ),
}

_GRID_RUN_NAMES = (
    "unified_opt_best_t67_fsd21",
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off",
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off",
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off",
)

_PREVK_RUN_NAMES = (
    "unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot",
)


def _latest_predictions(backtest_root: Path, run_name: str) -> Path | None:
    base = backtest_root / run_name
    if not base.is_dir():
        return None
    candidates = sorted(
        (p for p in base.iterdir() if p.is_dir() and (p / "predictions.csv").is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        return None
    return candidates[0] / "predictions.csv"


def _patch_meta_toml(base_text: str, *, run_name: str, input_path: str) -> str:
    lines = base_text.splitlines()
    out: list[str] = []
    section = ""
    for line in lines:
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            section = s
        if section == "[run]" and s.startswith("name"):
            line = f'name = "{run_name}"'
        if section == "[data]" and s.startswith("input_path"):
            line = f'input_path = "{input_path}"'
        out.append(line)
    return "\n".join(out) + "\n"


def _run(cmd: list[str], *, cwd: Path) -> None:
    logger.info("subprocess", cmd=" ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--backtest-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--base-meta-toml",
        type=Path,
        default=Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"),
    )
    parser.add_argument(
        "--meta-dataset-dir",
        type=Path,
        default=Path("artifacts/meta_dataset/p45_from_stage1"),
        help="build_meta_dataset の出力先ディレクトリ",
    )
    parser.add_argument(
        "--meta-generated-dir",
        type=Path,
        default=Path("artifacts/p45_meta_generated"),
        help="上書きしたメタ TOML を置くディレクトリ",
    )
    parser.add_argument(
        "--meta-output-root",
        type=Path,
        default=Path("artifacts/meta_model/p45_chain"),
        help="meta_model_runner の --output-root",
    )
    parser.add_argument(
        "--scenarios",
        choices=("grid", "prevk", "all"),
        default="grid",
        help="grid=4 セルのみ / prevk=8 本のみ / all=両方",
    )
    parser.add_argument(
        "--fair-compare",
        action="store_true",
        help="meta_model_runner に --fair-compare を付与する (週次推奨オフ・横比較向け)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="コマンドを表示するのみ",
    )
    args = parser.parse_args()

    root = args.repo_root.resolve()
    if args.scenarios == "grid":
        names = list(_GRID_RUN_NAMES)
    elif args.scenarios == "prevk":
        names = list(_PREVK_RUN_NAMES)
    else:
        names = list(_GRID_RUN_NAMES) + list(_PREVK_RUN_NAMES)

    base_meta_text = (root / args.base_meta_toml).read_text(encoding="utf-8")

    (root / args.meta_dataset_dir).mkdir(parents=True, exist_ok=True)
    (root / args.meta_generated_dir).mkdir(parents=True, exist_ok=True)
    (root / args.meta_output_root).mkdir(parents=True, exist_ok=True)

    for run_name in names:
        profit_toml = _RUN_NAME_TO_PROFITABILITY_TOML.get(run_name)
        if profit_toml is None:
            logger.warning("skip unknown run_name", run_name=run_name)
            continue
        pred = _latest_predictions(root / args.backtest_root, run_name)
        if pred is None:
            logger.warning("skip no predictions", run_name=run_name)
            continue

        out_csv = (root / args.meta_dataset_dir / f"{run_name}_meta_dataset.csv").resolve()
        meta_name = f"meta_p45_{run_name}"
        meta_path = (root / args.meta_generated_dir / f"{meta_name}.toml").resolve()

        rel_input = out_csv.relative_to(root).as_posix()

        build_cmd = [
            "uv",
            "run",
            "python",
            "-m",
            "vanguard.analysis.build_meta_dataset",
            "--predictions-path",
            str(pred.resolve()),
            "--output-path",
            str(out_csv),
            "--config",
            str((root / profit_toml).resolve()),
        ]
        meta_cmd = [
            "uv",
            "run",
            "python",
            "-m",
            "vanguard.analysis.meta_model_runner",
            "--config",
            str(meta_path),
            "--output-root",
            str((root / args.meta_output_root).resolve()),
        ]
        if args.fair_compare:
            meta_cmd.append("--fair-compare")

        if args.dry_run:
            patched = _patch_meta_toml(base_meta_text, run_name=meta_name, input_path=rel_input)
            logger.info("dry_run build_meta_dataset", cmd=" ".join(build_cmd))
            logger.info("dry_run meta toml", path=str(meta_path), body_bytes=len(patched))
            logger.info("dry_run meta_model_runner", cmd=" ".join(meta_cmd))
            continue

        _run(build_cmd, cwd=root)
        meta_body = _patch_meta_toml(base_meta_text, run_name=meta_name, input_path=rel_input)
        meta_path.write_text(meta_body, encoding="utf-8")
        _run(meta_cmd, cwd=root)

    logger.info("p45 step3 meta chain 完了")


if __name__ == "__main__":
    main()
