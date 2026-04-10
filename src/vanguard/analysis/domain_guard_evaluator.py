"""敗北ドメイン由来ガード条件のアブレーション評価."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs
from vanguard.analysis.portfolio_optimizer import _params_from_dict
from vanguard.analysis.portfolio_simulator import PortfolioParams, SimulationMetrics, simulate_windows

logger = structlog.get_logger()


def _calc_metrics_from_tickets(tickets: pd.DataFrame, *, n_races: int) -> SimulationMetrics:
    if tickets.empty:
        return SimulationMetrics(
            roi_slippage_3pct=0.0,
            max_drawdown=0.0,
            sharpe_ratio=0.0,
            n_bets=0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            skip_rate=1.0,
            skipped_race_count=n_races,
            n_races=n_races,
            turnover=0.0,
        )

    out = tickets.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    daily = (
        out.groupby("race_date", as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            bet_amount_sum=("bet_amount", "sum"),
            payout_sum=("payout", "sum"),
            profit_sum=("profit", "sum"),
        )
        .sort_values("race_date")
    )
    total_bet = int(out["bet_amount"].sum())
    total_return = int(out["payout"].sum())
    total_profit = total_return - total_bet
    roi = total_return / total_bet if total_bet > 0 else 0.0
    equity = 100_000 + daily["profit_sum"].cumsum()
    peak = equity.cummax()
    drawdown = (equity - peak) / peak.where(peak > 0, 1.0)
    max_dd = float(drawdown.min()) if not drawdown.empty else 0.0
    dr = daily["profit_sum"] / 100_000.0
    sharpe = float((dr.mean() / dr.std(ddof=0)) * (365.0**0.5)) if float(dr.std(ddof=0)) > 1e-12 else 0.0
    n_bets = len(out)
    raced_bet_count = int(out["race_id"].nunique())
    skipped_races = max(n_races - raced_bet_count, 0)
    return SimulationMetrics(
        roi_slippage_3pct=float(roi),
        max_drawdown=max_dd,
        sharpe_ratio=sharpe,
        n_bets=n_bets,
        total_bet=total_bet,
        total_return=total_return,
        total_profit=total_profit,
        skip_rate=skipped_races / max(n_races, 1),
        skipped_race_count=skipped_races,
        n_races=n_races,
        turnover=total_bet / 100_000.0,
    )


def _apply_policy(tickets: pd.DataFrame, policy: str) -> pd.DataFrame:
    if tickets.empty or policy == "baseline":
        return tickets
    out = tickets.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    out["month"] = out["race_date"].dt.month
    out["venue_code"] = out["race_id"].astype(str).str.slice(8, 10)
    out["odds_band"] = pd.cut(
        pd.to_numeric(out["odds"], errors="coerce").fillna(0.0),
        bins=[0.0, 3.0, 5.0, 10.0, 20.0, 50.0, float("inf")],
        labels=["lt3", "3to5", "5to10", "10to20", "20to50", "ge50"],
        include_lowest=True,
    ).astype(str)
    out["popularity_band"] = pd.cut(
        pd.to_numeric(out["popularity"], errors="coerce").fillna(99.0),
        bins=[0.0, 3.0, 6.0, 9.0, 12.0, float("inf")],
        labels=["fav1_3", "pop4_6", "pop7_9", "pop10_12", "pop13_plus"],
        include_lowest=True,
    ).astype(str)

    if policy == "skip_month_2_9":
        return out[~out["month"].isin([2, 9])].copy()
    if policy == "skip_venue_10":
        return out[out["venue_code"] != "10"].copy()
    if policy == "decay_odds5to10_pop4to6":
        mask = (out["odds_band"] == "5to10") & (out["popularity_band"] == "pop4_6")
        out.loc[mask, "bet_amount"] = (out.loc[mask, "bet_amount"] * 0.5).astype(int)
        out = out[out["bet_amount"] > 0].copy()
        out.loc[mask, "payout"] = out.loc[mask, "payout"] * 0.5
        out["profit"] = out["payout"] - out["bet_amount"]
        return out
    msg = f"未知のpolicy: {policy}"
    raise ValueError(msg)


def run(*, params: PortfolioParams, input_2024: Path, input_2023: Path, output_path: Path) -> None:
    qb_odds_df = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (input_2024, input_2023),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したためドメインガード評価は近似オッズで継続", exc_info=True)
    base_results = simulate_windows(
        {"2024_2025": input_2024, "2023_2024": input_2023},
        params=params,
        quinella_bracket_odds=qb_odds_df,
    )
    policies = ["baseline", "skip_month_2_9", "skip_venue_10", "decay_odds5to10_pop4to6"]
    rows: list[dict[str, object]] = []
    for wr in base_results:
        n_races = wr.metrics.n_races
        for policy in policies:
            tickets = _apply_policy(wr.tickets, policy=policy)
            m = _calc_metrics_from_tickets(tickets, n_races=n_races)
            rows.append({"window": wr.window, "policy": policy, **asdict(m)})
    out_df = pd.DataFrame(rows).sort_values(["window", "policy"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_path, index=False)
    logger.info("ドメインガード評価が完了", output=str(output_path))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="敗北ドメイン由来ガード条件の比較評価")
    parser.add_argument(
        "--run-meta",
        type=Path,
        default=Path("artifacts/portfolio_opt/run_meta.json"),
        help="最適化run_meta.json",
    )
    parser.add_argument(
        "--input-2024",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
        help="2024-2025 OOF予測CSV",
    )
    parser.add_argument(
        "--input-2023",
        type=Path,
        default=Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
        help="2023-2024 OOF予測CSV",
    )
    parser.add_argument(
        "--output-path",
        type=Path,
        default=Path("artifacts/error_analysis/2023_2024/domain_guard_ablation.csv"),
        help="出力CSV",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_meta = json.loads(args.run_meta.read_text(encoding="utf-8"))
    params_raw = run_meta.get("params", {})
    if not isinstance(params_raw, dict):
        msg = f"run_meta の params が不正である: {args.run_meta}"
        raise ValueError(msg)
    no_bet_raw = params_raw.get("no_bet", {})
    params_dict = {k: v for k, v in params_raw.items() if k != "no_bet"}
    if isinstance(no_bet_raw, dict):
        params_dict.update(no_bet_raw)
    typed: dict[str, int | float] = {}
    for k, v in params_dict.items():
        if isinstance(v, (int, float)):
            typed[k] = v
    if "enable_domain_decay_odds5to10_pop4to6" not in typed:
        typed["enable_domain_decay_odds5to10_pop4to6"] = 0
    if "domain_decay_odds5to10_pop4to6" not in typed:
        typed["domain_decay_odds5to10_pop4to6"] = 1.0
    params = _params_from_dict(typed)
    run(
        params=params,
        input_2024=args.input_2024,
        input_2023=args.input_2023,
        output_path=args.output_path,
    )


if __name__ == "__main__":
    main()
