#!/usr/bin/env python3
"""P4-4 本番近似: 単列 ablation の Stage1 predictions からメタ鎖を実行する.

各 Run は `profitability_runner` 済みの `artifacts/backtest/<run_name>/<timestamp>/predictions.csv` を入力に、
`build_meta_dataset` (当該 ablation TOML で特徴整合) から `meta_model_runner`
(主レーン meta TOML を複製し input_path のみ差し替え) を順に実行する。
本番週次の 8 券種ポートフォリオまでは含まないが、**第2段メタ**までを単列ごとに揃えた比較ができる。

使用例:
  uv run python scripts/p44_run_ablation_meta_chain.py --dry-run
  uv run python scripts/p44_run_ablation_meta_chain.py --fair-compare
  uv run python scripts/p44_run_ablation_meta_chain.py \\
    --manifest configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv \\
    --include-baseline --fair-compare
  uv run task analysis:p44-ablation-meta-chain
"""

from __future__ import annotations

import argparse
import csv
import subprocess
from pathlib import Path

import structlog

logger = structlog.get_logger()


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
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("configs/backtest/generated_p44_sc_ablation/manifest.csv"),
        help="generate_p44_structured_comment_ablation_configs の manifest.csv",
    )
    parser.add_argument("--backtest-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--base-meta-toml",
        type=Path,
        default=Path("configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml"),
        help="本番主レーンに近いメタ TOML ([run.name] / [data.input_path] を上書き)",
    )
    parser.add_argument(
        "--meta-dataset-dir",
        type=Path,
        default=Path("artifacts/meta_dataset/p44_ablation_from_stage1"),
        help="build_meta_dataset の出力先",
    )
    parser.add_argument(
        "--meta-generated-dir",
        type=Path,
        default=Path("artifacts/p44_ablation_meta_generated"),
        help="生成メタ TOML の出力先",
    )
    parser.add_argument(
        "--meta-output-root",
        type=Path,
        default=Path("artifacts/meta_model/p44_sc_ablation_chain"),
        help="meta_model_runner の --output-root",
    )
    parser.add_argument(
        "--confirmed-odds-source",
        type=Path,
        default=Path("artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv"),
        help="build_meta_dataset の Split Odds 用 (A0 鎖と同系の正本パス)",
    )
    parser.add_argument(
        "--fair-compare",
        action="store_true",
        help="meta_model_runner に --fair-compare (週次推奨オフ・横比較向け)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="コマンドのみ表示",
    )
    parser.add_argument(
        "--include-baseline",
        action="store_true",
        help=(
            "先に A0 (unified_opt_best_t67_fsd21) の最新 predictions で build_meta + meta を実行する "
            "(fair_compare 指定時は単列 Run と同条件の対照用)"
        ),
    )
    args = parser.parse_args()

    root = args.repo_root.resolve()
    manifest_path = args.manifest if args.manifest.is_absolute() else root / args.manifest
    if not manifest_path.is_file():
        msg = f"manifest が見つからない: {manifest_path}"
        raise FileNotFoundError(msg)

    co_path = args.confirmed_odds_source
    if not co_path.is_absolute():
        co_path = root / co_path
    if not co_path.is_file():
        msg = f"確定オッズ CSV が見つからない: {co_path}"
        raise FileNotFoundError(msg)

    base_meta_text = (root / args.base_meta_toml).read_text(encoding="utf-8")
    (root / args.meta_dataset_dir).mkdir(parents=True, exist_ok=True)
    (root / args.meta_generated_dir).mkdir(parents=True, exist_ok=True)
    (root / args.meta_output_root).mkdir(parents=True, exist_ok=True)

    with manifest_path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    jobs: list[tuple[str, str]] = [(r["run_name"], r["config_path"]) for r in rows]
    if args.include_baseline:
        jobs.insert(
            0,
            ("unified_opt_best_t67_fsd21", "configs/backtest/unified_opt_best_t67_fsd21.toml"),
        )

    if not jobs:
        msg = "処理対象が空である。--manifest を指定するか --include-baseline を付けること"
        raise ValueError(msg)

    for run_name, profit_rel in jobs:
        pred = _latest_predictions(root / args.backtest_root, run_name)
        if pred is None:
            logger.warning("skip no predictions", run_name=run_name)
            continue

        out_csv = (root / args.meta_dataset_dir / f"{run_name}_meta_dataset.csv").resolve()
        meta_key = run_name if run_name != "unified_opt_best_t67_fsd21" else "baseline_unified_opt_best_t67_fsd21"
        meta_name = f"meta_p44_{meta_key}_fair" if args.fair_compare else f"meta_p44_{meta_key}"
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
            str((root / profit_rel).resolve()),
            "--confirmed-odds-source",
            str(co_path.resolve()),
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
            logger.info("dry_run build_meta_dataset", cmd=" ".join(build_cmd))
            logger.info("dry_run meta_model_runner", cmd=" ".join(meta_cmd))
            continue

        _run(build_cmd, cwd=root)
        meta_body = _patch_meta_toml(base_meta_text, run_name=meta_name, input_path=rel_input)
        meta_path.write_text(meta_body, encoding="utf-8")
        _run(meta_cmd, cwd=root)

    logger.info("p44 ablation meta chain 完了", n_jobs=len(jobs), dry_run=args.dry_run)


if __name__ == "__main__":
    main()
