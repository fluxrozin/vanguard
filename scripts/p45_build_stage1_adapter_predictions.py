#!/usr/bin/env python3
"""Stage1 の predictions.csv を correction_factor_estimator 入力形式に変換する.

`pred_return` は `profitability_runner.evaluate_scenario` と同様に
`pred_proba * clip(odds)*(1-slippage) - 1` とする。執行はメタの `absolute` + `max_bets_per_race`
(EV 降順) に合わせる。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from vanguard.analysis.profitability_runner import load_config


def build_adapter(
    *,
    predictions_path: Path,
    run_meta_path: Path,
    scenario_best: pd.Series,
    repo_root: Path,
) -> pd.DataFrame:
    meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    cfg_path = Path(meta["config_path"])
    cfg = load_config(cfg_path if cfg_path.is_absolute() else repo_root / cfg_path)

    slip = float(scenario_best["slippage_rate"])
    min_o = float(cfg.strategy.min_odds)
    max_o = float(cfg.strategy.max_odds)

    df = pd.read_csv(predictions_path)
    odds = pd.to_numeric(df["odds"], errors="coerce")
    p = pd.to_numeric(df["pred_proba"], errors="coerce")
    odds_adj = odds.clip(lower=min_o, upper=max_o) * (1.0 - slip)
    df = df.copy()
    df["odds_t30"] = odds
    df["pred_return"] = p * odds_adj - 1.0
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce").dt.normalize()
    df["race_id"] = df["race_id"].astype(str)
    df["horse_number"] = pd.to_numeric(df["horse_number"], errors="coerce").astype("Int64")
    df["target_win"] = pd.to_numeric(df["target_win"], errors="coerce").fillna(0).astype(int)
    df = df.dropna(subset=["race_date", "horse_number"])
    df["horse_number"] = df["horse_number"].astype(int)
    req = {"race_id", "horse_number", "race_date", "target_win", "pred_return", "odds_t30"}
    missing = req - set(df.columns)
    if missing:
        msg = f"必須列が不足: {sorted(missing)}"
        raise ValueError(msg)
    return df[list(req)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--run-dir", type=Path, required=True, help="Stage1 run ディレクトリ (…/backtest/<name>/<ts>/)")
    parser.add_argument("--output-csv", type=Path, required=True)
    args = parser.parse_args()
    root = args.repo_root.resolve()
    run_dir = args.run_dir.resolve()
    scenario = pd.read_csv(run_dir / "scenario_summary.csv")
    best = scenario.sort_values("selection_score", ascending=False).iloc[0]
    pred = run_dir / "predictions.csv"
    out = build_adapter(
        predictions_path=pred,
        run_meta_path=run_dir / "run_meta.json",
        scenario_best=best,
        repo_root=root,
    )
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(args.output_csv, index=False)


if __name__ == "__main__":
    main()
