#!/usr/bin/env python3
"""P4-5: `p45_run_baseline_sensitivity.py` が出力した `*_p45sens_*` run を集約し、確定合成倍率の安定性を算出する.

`p45_collect_t5_decision_metrics._stage1_metrics_for_run` を importlib で再利用する。
シナリオ固定の運用判断用ゲートは `p45_t5_acceptance_criteria.md` §5.1。ログの 0.02/0.05 は旧参照用。
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import statistics
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

logger = structlog.get_logger()


def _load_collect_module(scripts_dir: Path) -> object:
    path = scripts_dir / "p45_collect_t5_decision_metrics.py"
    spec = importlib.util.spec_from_file_location("p45_collect_t5_decision_metrics", path)
    if spec is None or spec.loader is None:
        msg = f"モジュールを読めない: {path}"
        raise RuntimeError(msg)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--backtest-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--base-run-name",
        default="unified_opt_best_t67_fsd21",
        help="感度 run のプレフィックス (サフィックス _p45sens_* が付いたディレクトリを列挙)",
    )
    parser.add_argument(
        "--confirmed-odds-csv",
        type=Path,
        default=Path("artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv"),
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("artifacts/p45_runs/p45_baseline_sensitivity_summary.csv"),
    )
    parser.add_argument(
        "--run-name-substring",
        default="",
        help="ディレクトリ名に含まれる場合のみ集約する (例: p45sens_fs_ でシナリオ固定 seed のみ)",
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()
    scripts_dir = Path(__file__).resolve().parent
    mod = cast(Any, _load_collect_module(scripts_dir))
    latest_run_dir = mod._latest_run_dir
    stage1_metrics = mod._stage1_metrics_for_run

    bt = root / args.backtest_root
    prefix = f"{args.base_run_name}_p45sens_"
    sub = str(args.run_name_substring or "").strip()
    sens_dirs = sorted(
        p for p in bt.iterdir() if p.is_dir() and p.name.startswith(prefix) and (not sub or sub in p.name)
    )
    if not sens_dirs:
        logger.warning(
            "感度 run ディレクトリが無い (先に p45_run_baseline_sensitivity を実行)",
            pattern=prefix,
            substring_filter=sub or "(なし)",
        )
        return

    conf_path = root / args.confirmed_odds_csv
    confirmed = pd.read_csv(conf_path)
    rows: list[dict[str, object]] = []
    mults: list[float] = []
    for d in sens_dirs:
        run_dir = latest_run_dir(bt, d.name)
        row = stage1_metrics(run_dir=run_dir, confirmed_odds=confirmed, repo_root=root)
        rows.append(row)
        m = float(row["return_multiple_confirmed_div7_synth"])
        mults.append(m)
        logger.info("感度行", run_name=d.name, return_multiple_confirmed=m)

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    stdev = statistics.stdev(mults) if len(mults) > 1 else 0.0
    rng = max(mults) - min(mults) if mults else 0.0
    ok_std = stdev < 0.02
    ok_rng = rng < 0.05
    logger.info(
        "感度集約完了",
        path=str(args.output_csv),
        n=len(mults),
        stdev=stdev,
        range=rng,
        acceptance_std_under_002=ok_std,
        acceptance_range_under_005=ok_rng,
        acceptance_or_criterion=ok_std or ok_rng,
    )


if __name__ == "__main__":
    main()
