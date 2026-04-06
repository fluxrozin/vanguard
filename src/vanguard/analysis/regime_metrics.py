"""レジーム判定向け指標を集計する CLI.

利益見積もりランナーの成果物(run_dir)を入力に、直近Nか月の判定指標を算出する。
"""

from __future__ import annotations

import argparse
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.pandas_datetime import as_normalized_timestamp

logger = structlog.get_logger()


@dataclass
class RegimeMetrics:
    """レジーム判定で使う集計指標."""

    window_start: pd.Timestamp
    window_end: pd.Timestamp
    n_months: int
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: float
    total_return: float
    roi: float
    max_drawdown: float
    avg_odds: float
    bet_density: float
    regime_score: float
    suggested_mode: str


@dataclass
class RegimeThresholds:
    """レジーム判定のしきい値."""

    winter_highev_min_score: float = 70.0
    neutral_min_score: float = 45.0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="直近Nか月のレジーム判定指標を集計する")
    parser.add_argument("--run-dir", required=True, help="profitability_runner の成果物ディレクトリ")
    parser.add_argument("--months", type=int, default=3, help="集計対象の直近月数")
    parser.add_argument("--output-dir", default=None, help="出力先ディレクトリ(省略時は run_dir)")
    parser.add_argument("--winter-min-score", type=float, default=70.0, help="winter_highev 判定しきい値")
    parser.add_argument("--neutral-min-score", type=float, default=45.0, help="neutral_hold 判定しきい値")
    return parser.parse_args()


def _load_csv(path: Path, *, date_col: str) -> pd.DataFrame:
    if not path.exists():
        msg = f"必須ファイルが存在しない: {path}"
        raise FileNotFoundError(msg)
    df = pd.read_csv(path)
    df[date_col] = pd.to_datetime(df[date_col]).dt.normalize()
    return df


def _load_initial_bankroll(run_dir: Path) -> float:
    """run_meta.json から設定ファイルを辿って初期資金を取得する."""
    default_bankroll = 100_000.0
    run_meta_path = run_dir / "run_meta.json"
    if not run_meta_path.exists():
        return default_bankroll

    meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
    config_path_raw = meta.get("config_path")
    if not isinstance(config_path_raw, str):
        return default_bankroll

    config_path = Path(config_path_raw)
    if not config_path.exists():
        return default_bankroll

    cfg = tomllib.loads(config_path.read_text(encoding="utf-8"))
    staking_obj = cfg.get("staking")
    if not isinstance(staking_obj, dict):
        return default_bankroll

    bankroll = staking_obj.get("initial_bankroll")
    if isinstance(bankroll, int | float) and bankroll > 0:
        return float(bankroll)
    return default_bankroll


def _compute_max_drawdown(daily_profit: pd.Series, *, initial_capital: float) -> float:
    if daily_profit.empty:
        return 0.0
    equity = initial_capital + daily_profit.cumsum()
    peak = equity.cummax()
    valid = peak > 0
    if not valid.any():
        return 0.0
    drawdown = (equity[valid] - peak[valid]) / peak[valid]
    return float(drawdown.min())


def _compute_regime_score(*, roi: float, max_drawdown: float, hit_rate: float, bet_density: float) -> float:
    """指標を0-100へ正規化した合成スコアを返す."""
    roi_score = float(np.clip((roi - 0.9) / 0.2, 0.0, 1.0))
    drawdown_score = float(np.clip(1.0 - (abs(max_drawdown) / 0.2), 0.0, 1.0))
    hit_score = float(np.clip(hit_rate / 0.30, 0.0, 1.0))
    density_score = float(np.clip(bet_density / 10.0, 0.0, 1.0))

    total = 100.0 * (0.40 * roi_score + 0.25 * drawdown_score + 0.20 * hit_score + 0.15 * density_score)
    return float(total)


def suggest_mode(score: float, *, thresholds: RegimeThresholds) -> str:
    if score >= thresholds.winter_highev_min_score:
        return "winter_highev"
    if score >= thresholds.neutral_min_score:
        return "neutral_hold"
    return "offseason_lowrisk"


def _aggregate_window(
    *,
    bets: pd.DataFrame,
    predictions: pd.DataFrame,
    daily: pd.DataFrame,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
    initial_bankroll: float,
    months: int,
    thresholds: RegimeThresholds,
) -> RegimeMetrics:
    mask_bets = (bets["race_date"] >= start_date) & (bets["race_date"] <= end_date)
    mask_pred = (predictions["race_date"] >= start_date) & (predictions["race_date"] <= end_date)
    mask_daily = (daily["race_date"] >= start_date) & (daily["race_date"] <= end_date)

    window_bets = bets.loc[mask_bets].copy()
    window_pred = predictions.loc[mask_pred].copy()
    window_daily = daily.loc[mask_daily].copy()

    n_bets = len(window_bets)
    n_hits = int(window_bets["is_hit"].sum()) if n_bets > 0 else 0
    total_bet = float(window_bets["bet_amount"].sum()) if n_bets > 0 else 0.0
    total_return = float(window_bets["payout"].sum()) if n_bets > 0 else 0.0
    hit_rate = (n_hits / n_bets) if n_bets > 0 else 0.0
    roi = (total_return / total_bet) if total_bet > 0 else 0.0
    avg_odds = float(window_bets["odds_adj"].mean()) if n_bets > 0 else 0.0
    max_drawdown = (
        _compute_max_drawdown(window_daily["profit_sum"], initial_capital=initial_bankroll)
        if not window_daily.empty
        else 0.0
    )

    n_pred_days = int(window_pred["race_date"].nunique()) if not window_pred.empty else 0
    bet_density = (n_bets / n_pred_days) if n_pred_days > 0 else 0.0

    score = _compute_regime_score(
        roi=roi,
        max_drawdown=max_drawdown,
        hit_rate=hit_rate,
        bet_density=bet_density,
    )
    return RegimeMetrics(
        window_start=start_date,
        window_end=end_date,
        n_months=months,
        n_bets=n_bets,
        n_hits=n_hits,
        hit_rate=hit_rate,
        total_bet=total_bet,
        total_return=total_return,
        roi=roi,
        max_drawdown=max_drawdown,
        avg_odds=avg_odds,
        bet_density=bet_density,
        regime_score=score,
        suggested_mode=suggest_mode(score, thresholds=thresholds),
    )


def _build_monthly_table(
    *,
    bets: pd.DataFrame,
    predictions: pd.DataFrame,
    daily: pd.DataFrame,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp,
    initial_bankroll: float,
    thresholds: RegimeThresholds,
) -> pd.DataFrame:
    month_starts = pd.date_range(start=start_date.to_period("M").start_time, end=end_date, freq="MS")
    rows: list[dict[str, object]] = []
    for month_start in month_starts:
        month_end = (month_start + pd.offsets.MonthEnd(1)).normalize()
        month_end = min(month_end, end_date)
        metrics = _aggregate_window(
            bets=bets,
            predictions=predictions,
            daily=daily,
            start_date=month_start.normalize(),
            end_date=month_end,
            initial_bankroll=initial_bankroll,
            months=1,
            thresholds=thresholds,
        )
        rows.append(
            {
                "month": month_start.strftime("%Y-%m"),
                "window_start": metrics.window_start.date().isoformat(),
                "window_end": metrics.window_end.date().isoformat(),
                "n_bets": metrics.n_bets,
                "n_hits": metrics.n_hits,
                "hit_rate": metrics.hit_rate,
                "total_bet": metrics.total_bet,
                "total_return": metrics.total_return,
                "roi": metrics.roi,
                "max_drawdown": metrics.max_drawdown,
                "avg_odds": metrics.avg_odds,
                "bet_density": metrics.bet_density,
                "regime_score": metrics.regime_score,
                "suggested_mode": metrics.suggested_mode,
            }
        )
    return pd.DataFrame(rows)


def run(
    run_dir: Path,
    *,
    months: int,
    output_dir: Path,
    thresholds: RegimeThresholds | None = None,
) -> RegimeMetrics:
    if months <= 0:
        msg = "--months は 1 以上である必要がある"
        raise ValueError(msg)

    active_thresholds = thresholds or RegimeThresholds()

    bets = _load_csv(run_dir / "bets_detail.csv", date_col="race_date")
    predictions = _load_csv(run_dir / "predictions.csv", date_col="race_date")
    daily = _load_csv(run_dir / "daily_summary.csv", date_col="race_date")
    initial_bankroll = _load_initial_bankroll(run_dir)

    end_date = as_normalized_timestamp(predictions["race_date"].max())
    start_date = as_normalized_timestamp(end_date - pd.DateOffset(months=months) + pd.Timedelta(days=1))

    summary = _aggregate_window(
        bets=bets,
        predictions=predictions,
        daily=daily,
        start_date=start_date,
        end_date=end_date,
        initial_bankroll=initial_bankroll,
        months=months,
        thresholds=active_thresholds,
    )
    monthly = _build_monthly_table(
        bets=bets,
        predictions=predictions,
        daily=daily,
        start_date=start_date,
        end_date=end_date,
        initial_bankroll=initial_bankroll,
        thresholds=active_thresholds,
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_df = pd.DataFrame(
        [
            {
                "window_start": summary.window_start.date().isoformat(),
                "window_end": summary.window_end.date().isoformat(),
                "n_months": summary.n_months,
                "n_bets": summary.n_bets,
                "n_hits": summary.n_hits,
                "hit_rate": summary.hit_rate,
                "total_bet": summary.total_bet,
                "total_return": summary.total_return,
                "roi": summary.roi,
                "max_drawdown": summary.max_drawdown,
                "avg_odds": summary.avg_odds,
                "bet_density": summary.bet_density,
                "regime_score": summary.regime_score,
                "suggested_mode": summary.suggested_mode,
            }
        ]
    )
    summary_path = output_dir / "regime_metrics.csv"
    summary_df.to_csv(summary_path, index=False)

    monthly_path = output_dir / "regime_metrics_monthly.csv"
    monthly.to_csv(monthly_path, index=False)

    report_lines = [
        "# Regime Metrics Report",
        "",
        "## Summary",
        "",
        f"- window: `{summary.window_start.date().isoformat()} ~ {summary.window_end.date().isoformat()}`",
        f"- months: `{summary.n_months}`",
        f"- roi: `{summary.roi:.3f}`",
        f"- max_drawdown: `{summary.max_drawdown:.1%}`",
        f"- hit_rate: `{summary.hit_rate:.1%}`",
        f"- avg_odds: `{summary.avg_odds:.2f}`",
        f"- bet_density(件/日): `{summary.bet_density:.2f}`",
        f"- regime_score(0-100): `{summary.regime_score:.1f}`",
        f"- suggested_mode: `{summary.suggested_mode}`",
        f"- threshold.winter_highev_min_score: `{active_thresholds.winter_highev_min_score:.1f}`",
        f"- threshold.neutral_min_score: `{active_thresholds.neutral_min_score:.1f}`",
        "",
        "## Files",
        "",
        f"- summary_csv: `{summary_path}`",
        f"- monthly_csv: `{monthly_path}`",
    ]
    report_path = output_dir / "regime_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    logger.info(
        "レジーム指標の集計が完了",
        run_dir=str(run_dir),
        months=months,
        output_dir=str(output_dir),
        summary_csv=str(summary_path),
        monthly_csv=str(monthly_path),
        report=str(report_path),
        suggested_mode=summary.suggested_mode,
        regime_score=round(summary.regime_score, 2),
        winter_highev_min_score=active_thresholds.winter_highev_min_score,
        neutral_min_score=active_thresholds.neutral_min_score,
    )
    return summary


def main() -> None:
    args = _parse_args()
    run_dir = Path(args.run_dir)
    output_dir = Path(args.output_dir) if args.output_dir else run_dir
    thresholds = RegimeThresholds(
        winter_highev_min_score=args.winter_min_score,
        neutral_min_score=args.neutral_min_score,
    )
    run(run_dir, months=args.months, output_dir=output_dir, thresholds=thresholds)


if __name__ == "__main__":
    main()
