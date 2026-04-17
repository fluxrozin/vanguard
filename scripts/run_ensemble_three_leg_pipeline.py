#!/usr/bin/env python3
"""P4-1 フォロー: 3 脚オフライン実験をフェーズ順に実行する (DB が要るステップあり).

ステップ:
  phase0     — `profitability_runner` スモーク TOML (1x1 戦略)
  screening  — `screening_ensemble.py --include-xgboost` (Stage A 粗スクリーニング)
  generate   — `generate_ensemble_three_leg_profitability_configs.py` (格子 TOML + manifest)
  phase2     — manifest の各 `config_path` で `profitability_runner` (コスト大)

Examples:
    uv run python scripts/run_ensemble_three_leg_pipeline.py --dry-run
    uv run python scripts/run_ensemble_three_leg_pipeline.py --steps screening,generate
    uv run task analysis:ensemble-three-leg-pipeline -- --steps phase0 --dry-run
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from pathlib import Path

import structlog

logger = structlog.get_logger()

_PHASE0_CONFIG = "configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml"
_DEFAULT_SCREENING_OUT = "artifacts/feature_exploration/ensemble_screening_3leg"
_DEFAULT_GENERATED_DIR = "configs/backtest/generated_ensemble_three_leg"
_DEFAULT_BACKTEST_ROOT = "artifacts/backtest"


def _run(
    cmd: list[str],
    *,
    cwd: Path,
    dry_run: bool,
) -> None:
    logger.info("実行予定", cmd=" ".join(cmd))
    if dry_run:
        return
    subprocess.run(cmd, check=True, cwd=cwd)


def _phase0(cwd: Path, *, output_root: str, dry_run: bool) -> None:
    cfg = cwd / _PHASE0_CONFIG
    cmd = [
        sys.executable,
        "-m",
        "vanguard.analysis.profitability_runner",
        "--config",
        str(cfg),
        "--output-root",
        output_root,
    ]
    _run(cmd, cwd=cwd, dry_run=dry_run)


def _screening(cwd: Path, *, out_dir: str, dry_run: bool) -> None:
    script = cwd / "scripts" / "screening_ensemble.py"
    cmd = [
        sys.executable,
        str(script),
        "--include-xgboost",
        "--lgbm-weights",
        "0.7",
        "0.8",
        "0.9",
        "0.92",
        "0.94",
        "0.96",
        "0.98",
        "--catboost-share-grid",
        "0.3",
        "0.5",
        "0.7",
        "--output-dir",
        out_dir,
    ]
    _run(cmd, cwd=cwd, dry_run=dry_run)


def _generate(cwd: Path, *, strategy_1x1: bool, dry_run: bool) -> None:
    script = cwd / "scripts" / "generate_ensemble_three_leg_profitability_configs.py"
    cmd = [sys.executable, str(script)]
    if strategy_1x1:
        cmd.append("--strategy-1x1")
    _run(cmd, cwd=cwd, dry_run=dry_run)


def _phase2_from_manifest(
    cwd: Path,
    *,
    manifest: Path,
    output_root: str,
    offset: int,
    limit: int,
    dry_run: bool,
) -> None:
    if not manifest.is_file():
        if dry_run:
            logger.warning("phase2: manifest 未生成のためスキップ", path=str(manifest))
            return
        msg = f"manifest が無い: {manifest} (先に generate ステップを実行する)"
        raise FileNotFoundError(msg)
    with manifest.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if offset > 0:
        rows = rows[offset:]
    if limit >= 0 and limit < 999999:
        rows = rows[:limit]
    for row in rows:
        rel = row.get("config_path", "").strip()
        if not rel:
            continue
        cfg_path = cwd / rel
        cmd = [
            sys.executable,
            "-m",
            "vanguard.analysis.profitability_runner",
            "--config",
            str(cfg_path),
            "--output-root",
            output_root,
        ]
        _run(cmd, cwd=cwd, dry_run=dry_run)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--steps",
        default="screening,generate",
        help="カンマ区切り: phase0, screening, generate, phase2",
    )
    parser.add_argument("--dry-run", action="store_true", help="コマンドをログするのみ実行しない")
    parser.add_argument("--repo-root", type=Path, default=None, help="リポジトリルート (省略時はカレント)")
    parser.add_argument("--output-root", default=_DEFAULT_BACKTEST_ROOT, help="profitability_runner の --output-root")
    parser.add_argument("--screening-output-dir", default=_DEFAULT_SCREENING_OUT)
    parser.add_argument("--manifest", type=Path, default=None, help="phase2 用 manifest (既定: generated 配下)")
    parser.add_argument(
        "--phase2-limit",
        type=int,
        default=0,
        help="phase2 で実行する manifest 行数の上限 (0= phase2 をスキップ, -1= offset 以降すべて)",
    )
    parser.add_argument(
        "--phase2-offset",
        type=int,
        default=0,
        help="スキップする manifest 先頭行数 (再開用。例: 先に 3 本走らせたら 3)",
    )
    parser.add_argument(
        "--no-strategy-1x1",
        action="store_true",
        help="generate 時に --strategy-1x1 を付けない (本番相当の戦略グリッド)",
    )
    args = parser.parse_args()

    cwd = (args.repo_root or Path.cwd()).resolve()
    steps = [s.strip() for s in args.steps.split(",") if s.strip()]
    valid = {"phase0", "screening", "generate", "phase2"}
    unknown = set(steps) - valid
    if unknown:
        msg = f"未知のステップ: {unknown}"
        raise SystemExit(msg)

    manifest = args.manifest
    if manifest is None:
        manifest = cwd / _DEFAULT_GENERATED_DIR / "manifest.csv"
    manifest = manifest.resolve()

    logger.info("パイプライン開始", steps=steps, dry_run=args.dry_run, cwd=str(cwd))

    for step in steps:
        if step == "phase0":
            _phase0(cwd, output_root=args.output_root, dry_run=args.dry_run)
        elif step == "screening":
            _screening(cwd, out_dir=args.screening_output_dir, dry_run=args.dry_run)
        elif step == "generate":
            _generate(cwd, strategy_1x1=not args.no_strategy_1x1, dry_run=args.dry_run)
        elif step == "phase2":
            lim = args.phase2_limit
            if lim == 0:
                if args.dry_run:
                    lim = -1
                else:
                    logger.info(
                        "phase2-limit=0 のため phase2 をスキップ",
                        hint="--phase2-limit -1 または正の整数、または --dry-run でコマンド列を表示",
                    )
                    continue
            if lim < 0:
                lim = 999999
            _phase2_from_manifest(
                cwd,
                manifest=manifest,
                output_root=args.output_root,
                offset=max(0, args.phase2_offset),
                limit=lim,
                dry_run=args.dry_run,
            )

    logger.info("パイプライン完了", steps=steps, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
