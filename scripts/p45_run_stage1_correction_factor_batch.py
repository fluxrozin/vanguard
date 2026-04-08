#!/usr/bin/env python3
"""P4-5: Stage1 各 run に correction_factor_estimator をかけ、summary を 1 枚の CSV に集約する.

出力の `roi_proxy_corrected_approx` は `roi_confirmed_overlap * correction_factor_conservative`
(同一重複窓での補正近似。長期窓の `roi_confirmed_long` とは別定義である)。

前提: `p45_build_stage1_adapter_predictions.py` と同一の EV→pred_return 対応。
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import load_config

logger = structlog.get_logger()

_STAGE1_RUN_NAMES: tuple[str, ...] = (
    "unified_opt_best_t67_fsd21",
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off",
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off",
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off",
    "unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_b_expanded_off_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_c_odds_off_prev_k_pilot",
    "unified_opt_best_t67_fsd21_p45_cell_d_odds_off_expanded_off_prev_k_pilot",
)


def _latest_run_dir(backtest_root: Path, run_name: str) -> Path:
    base = backtest_root / run_name
    candidates = sorted(
        (p for p in base.iterdir() if p.is_dir() and (p / "predictions.csv").is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        msg = f"run が無い: {base}"
        raise FileNotFoundError(msg)
    return candidates[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--backtest-root", type=Path, default=Path("artifacts/backtest"))
    parser.add_argument(
        "--confirmed-odds-csv",
        type=Path,
        default=Path("artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv"),
    )
    parser.add_argument(
        "--adapter-dir",
        type=Path,
        default=Path("artifacts/p45_runs/correction_adapter_csv"),
    )
    parser.add_argument(
        "--correction-output-root",
        type=Path,
        default=Path("artifacts/p45_runs/correction_factor_stage1"),
    )
    parser.add_argument(
        "--output-summary-csv",
        type=Path,
        default=Path("artifacts/p45_runs/t5_stage1_correction_factor_summary.csv"),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = args.repo_root.resolve()

    rows: list[dict[str, object]] = []
    for name in _STAGE1_RUN_NAMES:
        run_dir = _latest_run_dir(root / args.backtest_root, name)
        scenario = pd.read_csv(run_dir / "scenario_summary.csv")
        best = scenario.sort_values("selection_score", ascending=False).iloc[0]
        adapter_path = root / args.adapter_dir / f"{name}_adapter.csv"
        if not args.dry_run:
            build_cmd = [
                sys.executable,
                str(root / "scripts/p45_build_stage1_adapter_predictions.py"),
                "--repo-root",
                str(root),
                "--run-dir",
                str(run_dir),
                "--output-csv",
                str(adapter_path),
            ]
            subprocess.run(build_cmd, cwd=root, check=True)

        meta = json.loads((run_dir / "run_meta.json").read_text(encoding="utf-8"))
        cfg_path = Path(meta["config_path"])
        cfg = load_config(cfg_path if cfg_path.is_absolute() else root / cfg_path)

        run_cf_name = f"p45_cf_{name}"
        cf_cmd = [
            sys.executable,
            "-m",
            "vanguard.analysis.correction_factor_estimator",
            "--predictions-path",
            str(adapter_path),
            "--confirmed-odds-source",
            str(root / args.confirmed_odds_csv),
            "--confirmed-odds-column",
            "odds_confirmed",
            "--threshold",
            str(float(best["ev_threshold"])),
            "--slippage-rate",
            str(float(best["slippage_rate"])),
            "--max-bets-per-race",
            str(int(cfg.strategy.max_bets_per_race)),
            "--min-odds",
            str(float(cfg.strategy.min_odds)),
            "--max-odds",
            str(float(cfg.strategy.max_odds)),
            "--fixed-bet-amount",
            str(int(cfg.staking.fixed_bet_amount)),
            "--trigger-mode",
            "absolute",
            "--run-name",
            run_cf_name,
            "--output-root",
            str(root / args.correction_output_root),
        ]
        if args.dry_run:
            logger.info("dry_run", cmd=" ".join(cf_cmd))
            continue

        subprocess.run(cf_cmd, cwd=root, check=True)

        cf_base = root / args.correction_output_root / run_cf_name
        subdirs = sorted([p for p in cf_base.iterdir() if p.is_dir()], key=lambda p: p.name, reverse=True)
        if not subdirs:
            msg = f"correction 出力が無い: {cf_base}"
            raise FileNotFoundError(msg)
        summary_path = subdirs[0] / "summary.json"
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        r_co = data.get("roi_confirmed_overlap")
        cfc = data.get("correction_factor_conservative")
        approx = None
        if isinstance(r_co, (int, float)) and isinstance(cfc, (int, float)):
            approx = float(r_co) * float(cfc)
        rows.append(
            {
                "run_name": name,
                "run_timestamp_dir": run_dir.name,
                "correction_run_dir": str(summary_path.parent.relative_to(root)),
                "roi_t30_overlap": data.get("roi_t30_overlap"),
                "roi_confirmed_overlap": r_co,
                "correction_factor_point": data.get("correction_factor_point"),
                "correction_factor_conservative": cfc,
                "ratio_days_used": data.get("ratio_days_used"),
                "roi_proxy_corrected_approx": approx,
                "n_bets_t30": (data.get("metrics_t30") or {}).get("n_bets"),
            }
        )
        logger.info("correction 完了", run_name=name, roi_proxy_corrected_approx=approx)

    if args.dry_run:
        return

    args.output_summary_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_summary_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    logger.info("集約完了", path=str(args.output_summary_csv))


if __name__ == "__main__":
    main()
