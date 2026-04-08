#!/usr/bin/env python3
"""P4-5 T5-5: Stage1 ベストシナリオの bets に確定オッズを突合し、メタ run_meta を集約する.

- Stage1: `scenario_summary.csv` の selection_score 最大行に対応する `bets_detail.csv` を使用し、
  同一 BET 集合上で div7 確定オッズを用いた合成 ROI / max_drawdown を算出する。
- メタ: `artifacts/meta_model/p45_chain/meta_p45_<run_name>/**/run_meta.json` の最新を読む。

確定オッズ CSV は `predictions` 全集に対して strict export 済みのものを正とする (BET 行はその部分集合)。

探索 run を既定 8 本に追加する場合: `--extra-stage1-run-names unified_opt_...,other_run` と
`--output-stage1-csv` で別 CSV を指定する。証跡: `p45_stage1_a_explore_preregister_20260409.md`。
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.profitability_runner import load_config

logger = structlog.get_logger()

# Step 3 で扱った Stage1 の [run].name (8 本)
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


def _daily_and_weekly_bets_quantiles(run_dir: Path) -> dict[str, float | int]:
    """`daily_summary.csv` から日次・ISO 週次の n_bets 下位分位を算出する (§3.1 下位分位の補助)."""
    daily_path = run_dir / "daily_summary.csv"
    nan = float("nan")
    empty: dict[str, float | int] = {
        "n_daily_rows": 0,
        "n_iso_weeks": 0,
        "daily_n_bets_min": nan,
        "daily_n_bets_p10": nan,
        "weekly_n_bets_sum_min": nan,
        "weekly_n_bets_sum_p10": nan,
        "weekly_n_bets_sum_median": nan,
    }
    if not daily_path.is_file():
        return empty
    df = pd.read_csv(daily_path)
    if "n_bets" not in df.columns or "race_date" not in df.columns:
        return empty
    df = df.copy()
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce")
    df = df.dropna(subset=["race_date"])
    nb = pd.to_numeric(df["n_bets"], errors="coerce").dropna()
    if nb.empty:
        return {**empty, "n_daily_rows": len(df)}
    arr_d = nb.to_numpy(dtype=float)
    ic = df["race_date"].dt.isocalendar()
    df = df.assign(_iy=ic.year.to_numpy(), _iw=ic.week.to_numpy())
    wk = df.groupby(["_iy", "_iw"], as_index=False)["n_bets"].sum()
    arr_w = pd.to_numeric(wk["n_bets"], errors="coerce").dropna().to_numpy(dtype=float)
    out: dict[str, float | int] = {
        "n_daily_rows": len(df),
        "n_iso_weeks": len(wk),
        "daily_n_bets_min": float(arr_d.min()),
        "daily_n_bets_p10": float(np.quantile(arr_d, 0.10)),
        "weekly_n_bets_sum_min": float(arr_w.min()) if arr_w.size else nan,
        "weekly_n_bets_sum_p10": float(np.quantile(arr_w, 0.10)) if arr_w.size else nan,
        "weekly_n_bets_sum_median": float(np.median(arr_w)) if arr_w.size else nan,
    }
    return out


def _max_drawdown_from_daily_profit(daily_profit: pd.Series, *, initial_capital: float = 100_000.0) -> float:
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_ratio = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown_ratio.min())


def _latest_run_dir(backtest_root: Path, run_name: str) -> Path:
    base = backtest_root / run_name
    if not base.is_dir():
        msg = f"run ディレクトリが存在しない: {base}"
        raise FileNotFoundError(msg)
    candidates = sorted(
        (p for p in base.iterdir() if p.is_dir() and (p / "bets_detail.csv").is_file()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        msg = f"bets_detail を含むタイムスタンプが無い: {base}"
        raise FileNotFoundError(msg)
    return candidates[0]


def _stage1_metrics_for_run(
    *,
    run_dir: Path,
    confirmed_odds: pd.DataFrame,
    repo_root: Path,
) -> dict[str, object]:
    run_meta_path = run_dir / "run_meta.json"
    if not run_meta_path.is_file():
        msg = f"run_meta.json が無い: {run_meta_path}"
        raise FileNotFoundError(msg)
    run_meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    cfg_path = Path(run_meta["config_path"])
    cfg = load_config(cfg_path if cfg_path.is_absolute() else repo_root / cfg_path)

    scenario = pd.read_csv(run_dir / "scenario_summary.csv")
    best = scenario.sort_values("selection_score", ascending=False).iloc[0]
    bet_type = str(best["bet_type"])
    if bet_type != "win":
        msg = f"win 以外のベストシナリオは未対応: {bet_type}"
        raise ValueError(msg)

    slippage = float(best["slippage_rate"])
    min_odds = float(cfg.strategy.min_odds)
    max_odds = float(cfg.strategy.max_odds)

    bets = pd.read_csv(run_dir / "bets_detail.csv")
    bets["race_id"] = bets["race_id"].astype(str)
    bets["horse_number"] = pd.to_numeric(bets["horse_number"], errors="coerce").astype(int)

    conf = confirmed_odds.rename(columns={"odds": "odds_confirmed_div7"}).copy()
    conf["race_id"] = conf["race_id"].astype(str)
    conf["horse_number"] = pd.to_numeric(conf["horse_number"], errors="coerce").astype(int)
    merged = bets.merge(conf, on=["race_id", "horse_number"], how="left", validate="one_to_one")
    oc = pd.to_numeric(merged["odds_confirmed_div7"], errors="coerce")
    miss = oc.isna() | (oc <= 0)
    if bool(miss.any()):
        msg = f"確定オッズ欠損: {int(miss.sum())} 行 ({run_dir.name})"
        raise ValueError(msg)

    oc = oc.astype(float)
    clipped = oc.clip(lower=min_odds, upper=max_odds)
    odds_adj_c = clipped * (1.0 - slippage)
    bet_amount = pd.to_numeric(merged["bet_amount"], errors="coerce")
    is_hit = pd.to_numeric(merged["is_hit"], errors="coerce").fillna(0).astype(int)
    payout_c = np.where(is_hit.to_numpy() == 1, bet_amount.to_numpy() * odds_adj_c.to_numpy(), 0.0)
    profit_c = payout_c - bet_amount.to_numpy()
    merged["profit_confirmed_synth"] = profit_c

    total_bet = int(bet_amount.sum())
    # scenario_summary の roi は total_return / total_bet (払戻倍率。1.0 が損益分岐)
    payout_reported = pd.to_numeric(merged["payout"], errors="coerce").to_numpy()
    return_multiple_reported = float(payout_reported.sum() / total_bet) if total_bet > 0 else 0.0
    return_multiple_confirmed = float(payout_c.sum() / total_bet) if total_bet > 0 else 0.0
    ratio_point = (
        float(return_multiple_reported / return_multiple_confirmed) if return_multiple_confirmed > 0 else float("nan")
    )

    daily = merged.groupby("race_date", as_index=False)["profit_confirmed_synth"].sum().sort_values("race_date")
    max_dd_c = _max_drawdown_from_daily_profit(daily["profit_confirmed_synth"])

    profit_sum = float(pd.to_numeric(merged["profit"], errors="coerce").sum())
    profit_roi_reported = float(profit_sum / total_bet) if total_bet > 0 else 0.0

    wq = _daily_and_weekly_bets_quantiles(run_dir)
    base = {
        "run_name": run_dir.parent.name,
        "run_timestamp_dir": run_dir.name,
        "config_path": str(run_meta["config_path"]),
        "best_bet_type": bet_type,
        "best_slippage_rate": slippage,
        "best_ev_threshold": float(best["ev_threshold"]),
        "n_bets": int(best["n_bets"]),
        "return_multiple_reported": return_multiple_reported,
        "profit_roi_reported": profit_roi_reported,
        "max_drawdown_reported": float(best["max_drawdown"]),
        "return_multiple_confirmed_div7_synth": return_multiple_confirmed,
        "max_drawdown_confirmed_synth": max_dd_c,
        "ratio_return_multiple_reported_over_confirmed": ratio_point,
    }
    return {**base, **wq}


def _meta_metrics(meta_root: Path, stage1_run_name: str, *, repo_root: Path) -> dict[str, object]:
    empty: dict[str, object] = {
        "run_name": stage1_run_name,
        "meta_run_dir": "",
        "meta_error": "",
        "best_roi_proxy_corrected": None,
        "meta_return_multiple": None,
        "meta_n_bets": None,
        "meta_max_drawdown": None,
        "meta_slippage_rate": None,
        "meta_threshold": None,
        "meta_scenario_rows": None,
        "meta_scenario_max_n_bets": None,
    }
    base = meta_root / f"meta_p45_{stage1_run_name}"
    if not base.is_dir():
        empty["meta_error"] = f"dir missing: {base}"
        return empty
    metas = sorted(base.glob("*/run_meta.json"), key=lambda p: p.parent.name, reverse=True)
    if not metas:
        empty["meta_error"] = f"no run_meta under {base}"
        return empty
    latest = metas[0]
    run_parent = latest.parent
    try:
        meta_dir_rel = str(run_parent.resolve().relative_to(repo_root.resolve()))
    except ValueError:
        meta_dir_rel = str(run_parent)
    data = json.loads(latest.read_text(encoding="utf-8"))
    bs = data.get("best_scenario") or {}
    scen_path = run_parent / "scenario_summary.csv"
    scen_rows: int | None = None
    scen_max_nb: int | None = None
    if scen_path.is_file():
        sdf = pd.read_csv(scen_path)
        scen_rows = len(sdf)
        if "n_bets" in sdf.columns:
            mx = pd.to_numeric(sdf["n_bets"], errors="coerce").max()
            scen_max_nb = int(mx) if pd.notna(mx) else None

    return {
        "run_name": stage1_run_name,
        "meta_run_dir": meta_dir_rel,
        "meta_error": "",
        "best_roi_proxy_corrected": data.get("best_roi_proxy_corrected"),
        "meta_return_multiple": bs.get("roi"),
        "meta_n_bets": bs.get("n_bets"),
        "meta_max_drawdown": bs.get("max_drawdown"),
        "meta_slippage_rate": bs.get("slippage_rate"),
        "meta_threshold": bs.get("threshold"),
        "meta_scenario_rows": scen_rows,
        "meta_scenario_max_n_bets": scen_max_nb,
    }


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
        "--meta-root",
        type=Path,
        default=Path("artifacts/meta_model/p45_chain"),
    )
    parser.add_argument(
        "--output-stage1-csv",
        type=Path,
        default=Path("artifacts/p45_runs/t5_stage1_confirmed_roi_summary.csv"),
    )
    parser.add_argument(
        "--output-meta-csv",
        type=Path,
        default=Path("artifacts/p45_runs/t5_meta_roi_summary.csv"),
    )
    parser.add_argument(
        "--extra-stage1-run-names",
        default="",
        help="カンマ区切りの [run].name を追加 (A ベース探索 run 等)。既定の 8 本の後に行を追加する。",
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()

    conf_path = root / args.confirmed_odds_csv
    confirmed = pd.read_csv(conf_path)
    if not {"race_id", "horse_number", "odds"}.issubset(confirmed.columns):
        msg = f"確定オッズ CSV に race_id, horse_number, odds が必要: {conf_path}"
        raise ValueError(msg)

    extra_names = tuple(s.strip() for s in args.extra_stage1_run_names.split(",") if s.strip())
    stage1_names: tuple[str, ...] = _STAGE1_RUN_NAMES + extra_names

    stage1_rows: list[dict[str, object]] = []
    for name in stage1_names:
        run_dir = _latest_run_dir(root / args.backtest_root, name)
        row = _stage1_metrics_for_run(run_dir=run_dir, confirmed_odds=confirmed, repo_root=root)
        stage1_rows.append(row)
        logger.info(
            "stage1 t5 行を算出",
            run_name=name,
            return_multiple_confirmed=row["return_multiple_confirmed_div7_synth"],
        )

    args.output_stage1_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_stage1_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(stage1_rows[0].keys()))
        w.writeheader()
        w.writerows(stage1_rows)

    meta_rows = [_meta_metrics(root / args.meta_root, name, repo_root=root) for name in stage1_names]
    with args.output_meta_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(meta_rows[0].keys()))
        w.writeheader()
        w.writerows(meta_rows)

    logger.info(
        "T5 指標集約完了",
        stage1_csv=str(args.output_stage1_csv),
        meta_csv=str(args.output_meta_csv),
    )


if __name__ == "__main__":
    main()
