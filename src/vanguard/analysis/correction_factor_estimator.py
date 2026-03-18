"""T-30/確定オッズの補正係数を推定するランナー.

同一BETリストを先に確定し、精算時のオッズのみを
T-30 と 確定オッズで分岐させて correction_factor を推定する。
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.meta_model_runner import StrategyConfig, evaluate_meta_scenario

logger = structlog.get_logger()

SLIPPAGE_BANDS: list[tuple[str, float, float]] = [
    ("3.5-10", 3.5, 10.0),
    ("10-30", 10.0, 30.0),
    ("30+", 30.0, 75.0),
]


@dataclass(frozen=True)
class SettlementMetrics:
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi: float
    max_drawdown: float
    sharpe_ratio: float


def _compute_drawdown(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown_ratio = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown_ratio.min())


def _compute_sharpe_ratio(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    denom = float(max(initial_capital, 1.0))
    daily_return = daily_profit.astype(float) / denom
    mean_ret = float(daily_return.mean())
    std_ret = float(daily_return.std(ddof=0))
    if std_ret <= 1e-12:
        return 0.0
    return mean_ret / std_ret * float(np.sqrt(365.0))


def _aggregate_daily(df: pd.DataFrame, *, payout_col: str, profit_col: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["race_date", "n_bets", "bet_amount_sum", "payout_sum", "profit_sum", "roi_day"])
    daily = (
        df.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=(payout_col, "sum"),
            profit_sum=(profit_col, "sum"),
        )
        .sort_values("race_date")
    )
    daily["roi_day"] = np.where(daily["bet_amount_sum"] > 0, daily["payout_sum"] / daily["bet_amount_sum"], 0.0)
    return daily


def _to_metrics(df: pd.DataFrame, *, payout_col: str, profit_col: str) -> SettlementMetrics:
    total_bet = int(df["bet_amount"].sum()) if not df.empty else 0
    total_return = int(df[payout_col].sum()) if not df.empty else 0
    total_profit = total_return - total_bet
    n_bets = len(df)
    n_hits = int(df["is_hit"].sum()) if not df.empty else 0
    hit_rate = n_hits / n_bets if n_bets > 0 else 0.0
    roi = total_return / total_bet if total_bet > 0 else 0.0
    daily = _aggregate_daily(df, payout_col=payout_col, profit_col=profit_col)
    max_dd = _compute_drawdown(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    sharpe = _compute_sharpe_ratio(daily["profit_sum"], initial_capital=100_000.0) if not daily.empty else 0.0
    return SettlementMetrics(
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=float(hit_rate),
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        roi=float(roi),
        max_drawdown=float(max_dd),
        sharpe_ratio=float(sharpe),
    )


def _to_band_label(odds_t30: float) -> str | None:
    for label, lower, upper in SLIPPAGE_BANDS:
        if label == "30+":
            if lower <= odds_t30 <= upper:
                return label
            continue
        if lower <= odds_t30 < upper:
            return label
    return None


def _build_slippage_band_rows(
    *,
    bets_t30: pd.DataFrame,
    bets_confirmed: pd.DataFrame,
    run_name: str,
    run_date: str,
    correction_factor_conservative: float,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for label, _lower, _upper in SLIPPAGE_BANDS:
        t30_band = bets_t30.loc[bets_t30["slippage_band"] == label].copy()
        conf_band = bets_confirmed.loc[bets_confirmed["slippage_band"] == label].copy()
        m_t30 = _to_metrics(t30_band, payout_col="payout", profit_col="profit")
        m_conf = _to_metrics(conf_band, payout_col="payout_confirmed", profit_col="profit_confirmed")
        rows.append(
            {
                "run_date": run_date,
                "run_name": run_name,
                "band": label,
                "n_bets": int(m_t30.n_bets),
                "hit_rate": float(m_t30.hit_rate),
                "roi_t30_band": float(m_t30.roi),
                "roi_confirmed_band": float(m_conf.roi),
                "slippage_impact_band": float(m_t30.roi - m_conf.roi),
                "real_confirmed_bets": int((conf_band["confirmed_is_proxy"] == 0).sum()),
                "proxy_confirmed_bets": int((conf_band["confirmed_is_proxy"] == 1).sum()),
                "real_confirmed_ratio": float((conf_band["confirmed_is_proxy"] == 0).mean())
                if len(conf_band) > 0
                else 0.0,
                "correction_factor_conservative": float(correction_factor_conservative),
            }
        )
    return rows


def _bootstrap_ci(
    values: np.ndarray,
    *,
    n_bootstrap: int,
    alpha: float,
    seed: int,
) -> tuple[float, float]:
    if values.size == 0:
        return float("nan"), float("nan")
    if values.size < 3:
        m = float(values.mean())
        return m, m
    rng = np.random.default_rng(seed)
    means = np.empty(n_bootstrap, dtype=float)
    n = values.size
    for i in range(n_bootstrap):
        sample = rng.choice(values, size=n, replace=True)
        means[i] = float(sample.mean())
    lo = float(np.quantile(means, alpha / 2))
    hi = float(np.quantile(means, 1.0 - alpha / 2))
    return lo, hi


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="T-30/確定オッズの補正係数を推定する")
    parser.add_argument("--predictions-path", required=True, help="meta_model_runner の predictions_meta.csv")
    parser.add_argument(
        "--confirmed-odds-column",
        default="odds_confirmed",
        help="predictions-path 側に既に存在する確定オッズ列名",
    )
    parser.add_argument(
        "--confirmed-odds-source",
        default=None,
        help="確定オッズを補完するCSV(race_id, horse_number, odds を含む)",
    )
    parser.add_argument("--threshold", type=float, required=True, help="執行閾値")
    parser.add_argument(
        "--trigger-mode",
        default="absolute",
        choices=["absolute", "race_top1", "race_topk", "daily_top_ratio"],
        help="執行モード",
    )
    parser.add_argument("--trigger-topk", type=int, default=1, help="race_topk 時の k")
    parser.add_argument("--trigger-daily-top-ratio", type=float, default=0.05, help="daily_top_ratio")
    parser.add_argument("--max-bets-per-race", type=int, default=3, help="レース内最大購入点数")
    parser.add_argument("--slippage-rate", type=float, default=0.03, help="スリッページ率")
    parser.add_argument("--min-odds", type=float, default=1.1, help="下限オッズ")
    parser.add_argument("--max-odds", type=float, default=80.0, help="上限オッズ")
    parser.add_argument("--fixed-bet-amount", type=int, default=100, help="固定購入額")
    parser.add_argument("--n-bootstrap", type=int, default=2000, help="ブートストラップ回数")
    parser.add_argument("--alpha", type=float, default=0.05, help="信頼区間の片側有意水準")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument("--factor-clip-min", type=float, default=0.5, help="係数クリップ下限")
    parser.add_argument("--factor-clip-max", type=float, default=1.5, help="係数クリップ上限")
    parser.add_argument("--roi-confirmed-long", type=float, default=None, help="長期窓の確定オッズROI(任意)")
    parser.add_argument("--run-name", default="correction_factor_t30_vs_confirmed", help="実行名")
    parser.add_argument("--output-root", default="artifacts/correction_factor", help="出力ルート")
    return parser.parse_args()


def _load_predictions(args: argparse.Namespace) -> pd.DataFrame:
    df = pd.read_csv(args.predictions_path).copy()
    required_cols = {"race_id", "horse_number", "race_date", "target_win", "pred_return", "odds_t30"}
    missing = sorted(required_cols - set(df.columns))
    if missing:
        msg = f"predictions に必須列が不足: {missing}"
        raise ValueError(msg)
    df["race_id"] = df["race_id"].astype(str)
    df["horse_number"] = pd.to_numeric(df["horse_number"], errors="coerce").astype("Int64")
    df = df.dropna(subset=["horse_number"]).copy()
    df["horse_number"] = df["horse_number"].astype(int)
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce").dt.normalize()
    df = df.dropna(subset=["race_date"]).copy()

    if args.confirmed_odds_column not in df.columns:
        if args.confirmed_odds_source is None:
            msg = "確定オッズ列が predictions に存在しない。--confirmed-odds-source を指定すること。"
            raise ValueError(msg)
        df[args.confirmed_odds_column] = np.nan
        if "odds_source" not in df.columns:
            df["odds_source"] = "missing"
    else:
        df[args.confirmed_odds_column] = pd.to_numeric(df[args.confirmed_odds_column], errors="coerce")
        if "odds_source" not in df.columns:
            df["odds_source"] = "predictions.odds_confirmed"

    if args.confirmed_odds_source is not None:
        src_raw = pd.read_csv(args.confirmed_odds_source).copy()
        use_cols = ["race_id", "horse_number", "odds"]
        if "odds_source" in src_raw.columns:
            use_cols.append("odds_source")
        src = src_raw[use_cols].copy()
        src["race_id"] = src["race_id"].astype(str)
        src["horse_number"] = pd.to_numeric(src["horse_number"], errors="coerce").astype("Int64")
        src = src.dropna(subset=["horse_number"]).copy()
        src["horse_number"] = src["horse_number"].astype(int)
        src["odds"] = pd.to_numeric(src["odds"], errors="coerce")
        src = src.rename(columns={"odds": "__confirmed_from_source"})
        if "odds_source" in src.columns:
            src = src.rename(columns={"odds_source": "__odds_source_from_source"})
        else:
            src["__odds_source_from_source"] = "confirmed_odds_source"
        src = src.drop_duplicates(["race_id", "horse_number"])
        df = df.merge(src, on=["race_id", "horse_number"], how="left")

        source_mask = df["__confirmed_from_source"].notna() & (df["__confirmed_from_source"] > 0)
        df.loc[source_mask, args.confirmed_odds_column] = df.loc[source_mask, "__confirmed_from_source"]
        df.loc[source_mask, "odds_source"] = df.loc[source_mask, "__odds_source_from_source"].astype(str)
        df = df.drop(columns=["__confirmed_from_source", "__odds_source_from_source"], errors="ignore")

    df["odds_source"] = df["odds_source"].astype(str)
    return df


def run(args: argparse.Namespace) -> Path:
    predictions = _load_predictions(args)
    strategy = StrategyConfig(
        thresholds=[float(args.threshold)],
        odds_slippage_rates=[float(args.slippage_rate)],
        max_bets_per_race=max(1, int(args.max_bets_per_race)),
        min_odds=float(args.min_odds),
        max_odds=float(args.max_odds),
        fixed_bet_amount=int(args.fixed_bet_amount),
        trigger_mode=args.trigger_mode,
        trigger_topk=max(1, int(args.trigger_topk)),
        trigger_daily_top_ratio=float(args.trigger_daily_top_ratio),
    )

    _t30_result, bets = evaluate_meta_scenario(
        predictions,
        threshold=float(args.threshold),
        slippage_rate=float(args.slippage_rate),
        strategy=strategy,
    )
    if bets.empty:
        msg = "BETが0件であるため補正係数を推定できない"
        raise ValueError(msg)

    missing_confirmed = bets[args.confirmed_odds_column].isna() | (bets[args.confirmed_odds_column] <= 0)
    if bool(missing_confirmed.any()):
        msg = "同一BETリスト上で確定オッズ欠損が存在するため補正係数を推定できない"
        raise ValueError(msg)

    settled = bets.copy()
    settled["confirmed_odds_adj"] = settled[args.confirmed_odds_column] * (1.0 - float(args.slippage_rate))
    settled["payout_confirmed"] = np.where(
        settled["is_hit"] == 1,
        settled["bet_amount"] * settled["confirmed_odds_adj"],
        0.0,
    )
    settled["profit_confirmed"] = settled["payout_confirmed"] - settled["bet_amount"]
    proxy_sources = {"predictions.odds_t30", "predictions.odds", "unknown", "missing"}
    settled["confirmed_is_proxy"] = settled["odds_source"].isin(proxy_sources).astype(int)
    settled["odds_t30"] = pd.to_numeric(settled["odds_t30"], errors="coerce")
    settled["slippage_band"] = settled["odds_t30"].apply(lambda x: _to_band_label(float(x)) if pd.notna(x) else None)

    t30_metrics = _to_metrics(bets, payout_col="payout", profit_col="profit")
    confirmed_metrics = _to_metrics(settled, payout_col="payout_confirmed", profit_col="profit_confirmed")
    point_factor = float(t30_metrics.roi / confirmed_metrics.roi) if confirmed_metrics.roi > 0 else float("nan")

    daily_t30 = _aggregate_daily(bets, payout_col="payout", profit_col="profit")
    daily_conf = _aggregate_daily(settled, payout_col="payout_confirmed", profit_col="profit_confirmed")
    daily = daily_t30.merge(daily_conf, on="race_date", suffixes=("_t30", "_confirmed"), how="inner")
    daily["ratio_day"] = np.where(
        daily["roi_day_confirmed"] > 0,
        daily["roi_day_t30"] / daily["roi_day_confirmed"],
        np.nan,
    )
    ratio_values = daily["ratio_day"].replace([np.inf, -np.inf], np.nan).dropna().to_numpy(dtype=float)

    ci_lo, ci_hi = _bootstrap_ci(
        ratio_values,
        n_bootstrap=max(100, int(args.n_bootstrap)),
        alpha=float(args.alpha),
        seed=int(args.seed),
    )
    conservative = float(np.clip(ci_lo, float(args.factor_clip_min), float(args.factor_clip_max)))
    roi_proxy_corrected = float(args.roi_confirmed_long) * conservative if args.roi_confirmed_long is not None else None

    started_at = datetime.now()
    run_dir = Path(args.output_root) / args.run_name / started_at.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)

    band_rows = _build_slippage_band_rows(
        bets_t30=settled,
        bets_confirmed=settled,
        run_name=args.run_name,
        run_date=started_at.strftime("%Y-%m-%d"),
        correction_factor_conservative=conservative,
    )
    band_df = pd.DataFrame(band_rows)

    bets.to_csv(run_dir / "bets_t30.csv", index=False)
    settled.to_csv(run_dir / "bets_confirmed.csv", index=False)
    daily.to_csv(run_dir / "daily_correction.csv", index=False)
    band_df.to_csv(run_dir / "slippage_band_audit.csv", index=False)

    weekly_audit_path = Path(args.output_root) / "weekly" / f"slippage_band_audit_{started_at.strftime('%Y%m%d')}.csv"
    weekly_audit_path.parent.mkdir(parents=True, exist_ok=True)
    if weekly_audit_path.exists():
        previous = pd.read_csv(weekly_audit_path)
        pd.concat([previous, band_df], ignore_index=True).to_csv(weekly_audit_path, index=False)
    else:
        band_df.to_csv(weekly_audit_path, index=False)

    summary = {
        "run_name": args.run_name,
        "predictions_path": args.predictions_path,
        "confirmed_odds_source": args.confirmed_odds_source,
        "confirmed_odds_column": args.confirmed_odds_column,
        "threshold": float(args.threshold),
        "trigger_mode": args.trigger_mode,
        "trigger_topk": int(args.trigger_topk),
        "trigger_daily_top_ratio": float(args.trigger_daily_top_ratio),
        "max_bets_per_race": int(args.max_bets_per_race),
        "slippage_rate": float(args.slippage_rate),
        "roi_t30_overlap": t30_metrics.roi,
        "roi_confirmed_overlap": confirmed_metrics.roi,
        "correction_factor_point": point_factor,
        "correction_factor_ci95": {"lower": ci_lo, "upper": ci_hi},
        "correction_factor_conservative": conservative,
        "correction_factor_clip": {"min": float(args.factor_clip_min), "max": float(args.factor_clip_max)},
        "ratio_days_used": int(ratio_values.size),
        "roi_confirmed_long": float(args.roi_confirmed_long) if args.roi_confirmed_long is not None else None,
        "roi_proxy_corrected": roi_proxy_corrected,
        "metrics_t30": asdict(t30_metrics),
        "metrics_confirmed": asdict(confirmed_metrics),
        "confirmed_odds_source_breakdown": {
            str(k): int(v) for k, v in settled["odds_source"].value_counts(dropna=False).to_dict().items()
        },
        "proxy_confirmed_ratio": float(settled["confirmed_is_proxy"].mean()) if len(settled) > 0 else 0.0,
        "slippage_band_audit": band_rows,
        "slippage_band_audit_path": str(weekly_audit_path),
        "started_at": started_at.isoformat(),
        "finished_at": datetime.now().isoformat(),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (run_dir / "run_meta.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    report = [
        f"# Correction Factor Report: {args.run_name}",
        "",
        "## Overlap ROI",
        "",
        f"- roi_t30_overlap: `{t30_metrics.roi:.6f}`",
        f"- roi_confirmed_overlap: `{confirmed_metrics.roi:.6f}`",
        f"- correction_factor_point: `{point_factor:.6f}`",
        f"- correction_factor_ci95: `[{ci_lo:.6f}, {ci_hi:.6f}]`",
        f"- correction_factor_conservative: `{conservative:.6f}`",
        f"- ratio_days_used: `{int(ratio_values.size)}`",
    ]
    if roi_proxy_corrected is not None:
        report.append(f"- roi_proxy_corrected: `{roi_proxy_corrected:.6f}`")
    (run_dir / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    logger.info("補正係数推定が完了", run_dir=str(run_dir), correction_factor=conservative)
    return run_dir


def main() -> None:
    args = _parse_args()
    run(args)


if __name__ == "__main__":
    main()
