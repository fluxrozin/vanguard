#!/usr/bin/env python3
"""P4-5: ベースライン TOML の seed スイープと test_end 短縮・延長 (期間感度) を連続実行する.

各ジョブは `artifacts/backtest/<run.name>/` に別ディレクトリとして出力する。
`--run-name-suffix` は `profitability_runner` が `[run].name` に追記する (例: `_p45sens_seed43`)。

前提: PostgreSQL 等、profitability_runner と同一の実行環境である。

完了後の集約: `uv run task analysis:p45-aggregate-sensitivity`

シナリオ固定 seed 感度:
`--fixed-scenario-from-latest-canonical-run` または
`--single-ev-threshold` + `--single-slippage-rate`。
出力 run 名は `*_p45sens_fs_seed*`。
`--seed-test-end-shift-days` で各 seed ジョブだけ `[period].test_end` をずらすと
`*_p45sens_fs_tem28_seed*` 等になる (別窓試行・§5.2 事前登録用)。
集約は `uv run task analysis:p45-aggregate-sensitivity-fs` (ベース窓) または
試行ごとの `--run-name-substring` (例: `p45sens_fs_tem28_`)。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()

# 受理基準の変動幅を見るため、相関の低い整数を多めに並べる (増やす場合はここを正本とする)。
_DEFAULT_SEEDS = (7, 11, 21, 42, 99, 314, 777, 1337, 2024, 2025, 12345, 65535)


def _runner_cmd(
    *,
    repo_root: Path,
    config: Path,
    output_root: Path,
    extra: list[str],
) -> list[str]:
    return [
        sys.executable,
        "-m",
        "vanguard.analysis.profitability_runner",
        "--config",
        str(config),
        "--output-root",
        str(output_root),
        *extra,
    ]


def _run_name_from_toml(config_path: Path) -> str:
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    raw = data.get("run", {}).get("name")
    if not isinstance(raw, str) or not raw.strip():
        msg = f"[run].name が無い: {config_path}"
        raise ValueError(msg)
    return raw.strip()


def _latest_canonical_run_dir(backtest_root: Path, run_name: str) -> Path:
    """`p45sens_` 等のサフィックス無しの最新タイムスタンプ run (scenario_summary あり)."""
    base = backtest_root / run_name
    if not base.is_dir():
        msg = f"run ディレクトリが無い: {base}"
        raise FileNotFoundError(msg)
    candidates = sorted(
        (p for p in base.iterdir() if p.is_dir() and (p / "scenario_summary.csv").is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        msg = f"scenario_summary を含むタイムスタンプが無い: {base}"
        raise FileNotFoundError(msg)
    return candidates[0]


def _best_ev_slippage_from_scenario_summary(run_dir: Path) -> tuple[float, float]:
    path = run_dir / "scenario_summary.csv"
    df = pd.read_csv(path)
    if "selection_score" not in df.columns:
        msg = f"selection_score 列が無い: {path}"
        raise ValueError(msg)
    best = df.sort_values("selection_score", ascending=False).iloc[0]
    return float(best["ev_threshold"]), float(best["slippage_rate"])


def _parse_test_end(config_path: Path) -> date:
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    raw = data.get("period", {}).get("test_end")
    if not isinstance(raw, str):
        msg = f"test_end が文字列でない: {config_path}"
        raise ValueError(msg)
    return date.fromisoformat(raw)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/backtest/unified_opt_best_t67_fsd21.toml"),
    )
    parser.add_argument(
        "--backtest-root",
        type=Path,
        default=Path("artifacts/backtest"),
        help="canonical run を探すルート (--fixed-scenario-from-latest-canonical-run 時)",
    )
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--seeds",
        default=",".join(str(s) for s in _DEFAULT_SEEDS),
        help=f"カンマ区切り seed 一覧 (既定: {len(_DEFAULT_SEEDS)} 本、スクリプト内 _DEFAULT_SEEDS)",
    )
    parser.add_argument(
        "--period-shift-days-short",
        type=int,
        default=28,
        help="test_end をこの日数だけ短縮する感度 (0 でスキップ)",
    )
    parser.add_argument(
        "--period-shift-days-long",
        type=int,
        default=14,
        help="test_end をこの日数だけ延長する感度 (0 でスキップ)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--skip-seeds",
        action="store_true",
        help="seed スイープを行わない",
    )
    parser.add_argument(
        "--skip-period",
        action="store_true",
        help="期間感度 (短縮・延長) を行わない",
    )
    parser.add_argument(
        "--fixed-scenario-from-latest-canonical-run",
        action="store_true",
        help=(
            "[run].name の素のディレクトリ (サフィックス無し) の最新 run から "
            "selection_score 最大行の ev/slippage に固定する"
        ),
    )
    parser.add_argument(
        "--single-ev-threshold",
        type=float,
        default=None,
        help="シナリオ固定: ev_threshold を手動指定 (--single-slippage-rate と併用。--fixed-scenario-* より優先)",
    )
    parser.add_argument(
        "--single-slippage-rate",
        type=float,
        default=None,
        help="シナリオ固定: slippage を手動指定 (--single-ev-threshold と併用)",
    )
    parser.add_argument(
        "--seed-test-end-shift-days",
        type=int,
        default=None,
        help=(
            "各 seed ジョブにだけ --test-end を付与する (TOML の test_end + この日数)。"
            " run_name_suffix は p45sens_fs_tem28_seed7 のように変化 (--skip-period と併用しがち)"
        ),
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()
    cfg_path = (root / args.config).resolve() if not args.config.is_absolute() else args.config
    out_root = root / args.output_root

    fixed_ev: float | None = args.single_ev_threshold
    fixed_slip: float | None = args.single_slippage_rate
    if (fixed_ev is None) ^ (fixed_slip is None):
        msg = "--single-ev-threshold と --single-slippage-rate は両方指定すること"
        raise ValueError(msg)
    if args.seed_test_end_shift_days is not None and args.skip_seeds:
        msg = "--seed-test-end-shift-days は seed ジョブと併用するため --skip-seeds と同時に指定できない"
        raise ValueError(msg)

    if fixed_ev is not None and fixed_slip is not None:
        pass
    elif args.fixed_scenario_from_latest_canonical_run:
        run_name = _run_name_from_toml(cfg_path)
        canon = _latest_canonical_run_dir(root / args.backtest_root, run_name)
        fixed_ev, fixed_slip = _best_ev_slippage_from_scenario_summary(canon)
        logger.info(
            "シナリオ固定 (canonical)",
            canonical_run_dir=str(canon),
            ev_threshold=fixed_ev,
            slippage_rate=fixed_slip,
        )
    else:
        fixed_ev, fixed_slip = None, None

    fixed_extra: list[str] = []
    if fixed_ev is not None and fixed_slip is not None:
        fixed_extra = [
            "--single-ev-threshold",
            str(fixed_ev),
            "--single-slippage-rate",
            str(fixed_slip),
        ]

    jobs: list[tuple[str, list[str]]] = []
    if not args.skip_seeds:
        for s in (int(x.strip()) for x in args.seeds.split(",") if x.strip()):
            seed_tag = f"p45sens_fs_seed{s}" if fixed_extra else f"p45sens_seed{s}"
            period_extra: list[str] = []
            te_adj: date | None = None
            if args.seed_test_end_shift_days is not None:
                te0 = _parse_test_end(cfg_path)
                te_adj = te0 + timedelta(days=args.seed_test_end_shift_days)
                period_extra = ["--test-end", te_adj.isoformat()]
                shift = args.seed_test_end_shift_days
                frag = f"tem{abs(shift)}" if shift < 0 else f"tep{shift}"
                seed_tag = f"p45sens_fs_{frag}_seed{s}" if fixed_extra else f"p45sens_{frag}_seed{s}"
            label_seed = f"seed={s}"
            if te_adj is not None:
                label_seed += f" test_end_shift={args.seed_test_end_shift_days}d -> {te_adj}"
            jobs.append(
                (
                    label_seed,
                    [
                        *fixed_extra,
                        *period_extra,
                        "--seed",
                        str(s),
                        "--run-name-suffix",
                        seed_tag,
                    ],
                )
            )

    if not args.skip_period:
        te = _parse_test_end(cfg_path)
        if args.period_shift_days_short > 0:
            te_short = te - timedelta(days=args.period_shift_days_short)
            _m = args.period_shift_days_short
            suf = f"p45sens_fs_te_m{_m}" if fixed_extra else f"p45sens_te_m{_m}"
            jobs.append(
                (
                    f"test_end short -{args.period_shift_days_short}d -> {te_short}",
                    [
                        *fixed_extra,
                        "--test-end",
                        te_short.isoformat(),
                        "--run-name-suffix",
                        suf,
                    ],
                )
            )
        if args.period_shift_days_long > 0:
            te_long = te + timedelta(days=args.period_shift_days_long)
            _p = args.period_shift_days_long
            suf = f"p45sens_fs_te_p{_p}" if fixed_extra else f"p45sens_te_p{_p}"
            jobs.append(
                (
                    f"test_end long +{args.period_shift_days_long}d -> {te_long}",
                    [
                        *fixed_extra,
                        "--test-end",
                        te_long.isoformat(),
                        "--run-name-suffix",
                        suf,
                    ],
                )
            )

    for label, extra in jobs:
        cmd = _runner_cmd(repo_root=root, config=cfg_path, output_root=out_root, extra=extra)
        logger.info("p45 感度ジョブ", label=label, cmd=" ".join(cmd))
        if args.dry_run:
            continue
        subprocess.run(cmd, cwd=root, check=True)

    if args.dry_run:
        logger.info("dry_run のため subprocess は未実行", n_jobs=len(jobs))
    else:
        logger.info("p45 感度ジョブ完了", n_jobs=len(jobs))


if __name__ == "__main__":
    main()
