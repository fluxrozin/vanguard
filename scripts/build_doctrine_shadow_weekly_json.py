"""P1 Shadow Kelly 用の最小週次 JSON を portfolio_bets から構築する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from vanguard.analysis.doctrine_layer_a_config import MVP_WEEKLY_DIR, SHADOW_VARIANT_LABEL


def _max_drawdown_from_daily_profit(profit_by_day: pd.Series) -> float:
    if profit_by_day.empty:
        return 0.0
    equity = profit_by_day.cumsum()
    peak = equity.cummax()
    drawdown = equity - peak
    return float(drawdown.min())


def metrics_from_portfolio_bets(*, bets_path: Path) -> dict[str, float | int]:
    df = pd.read_csv(bets_path)
    if df.empty:
        return {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0}
    total_bet = float(df["bet_amount"].sum())
    slip_return = float(df["payout_slip_3pct"].sum())
    roi = slip_return / total_bet if total_bet > 0 else 0.0
    daily = df.groupby("race_date", sort=True)["profit_slip_3pct"].sum()
    return {
        "n_bets": len(df),
        "roi_proxy_corrected": float(roi),
        "max_drawdown": _max_drawdown_from_daily_profit(daily),
    }


def build_shadow_weekly_json(
    *,
    week_label: str,
    prod_weekly_path: Path,
    bets_path: Path,
    variant_label: str = SHADOW_VARIANT_LABEL,
) -> dict[str, Any]:
    if not prod_weekly_path.is_file():
        msg = f"prod 週次 JSON が見つかりません: {prod_weekly_path}"
        raise FileNotFoundError(msg)

    if bets_path.is_file():
        metrics = metrics_from_portfolio_bets(bets_path=bets_path)
    else:
        # auto_halt 等で portfolio_bets が出力されない週は 0 件として記録する
        metrics = {"n_bets": 0, "roi_proxy_corrected": 0.0, "max_drawdown": 0.0}

    prod = json.loads(prod_weekly_path.read_text(encoding="utf-8"))
    return {
        "week_label": week_label,
        "variant_label": variant_label,
        "source": "doctrine_shadow_weekly_builder",
        "prod_weekly_path": str(prod_weekly_path),
        "portfolio_bets_path": str(bets_path),
        "run_meta_path": prod.get("run_meta_path"),
        "n_bets": metrics["n_bets"],
        "roi_proxy_corrected": metrics["roi_proxy_corrected"],
        "max_drawdown": metrics["max_drawdown"],
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Shadow Kelly 最小週次 JSON を portfolio_bets から生成する")
    parser.add_argument("--week-label", required=True)
    parser.add_argument("--prod-weekly-path", type=Path, default=None)
    parser.add_argument("--bets-path", type=Path, default=None)
    parser.add_argument("--variant-label", default=SHADOW_VARIANT_LABEL)
    parser.add_argument("--output-path", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    week_label = str(args.week_label)
    suffix = "" if args.variant_label == "primary" else f"_{args.variant_label}"
    prod_path = args.prod_weekly_path or (MVP_WEEKLY_DIR / f"{week_label}.json")
    bets_path = args.bets_path or (MVP_WEEKLY_DIR / f"{week_label}{suffix}_portfolio_bets.csv")
    output_path = args.output_path or (MVP_WEEKLY_DIR / f"{week_label}{suffix}.json")

    payload = build_shadow_weekly_json(
        week_label=week_label,
        prod_weekly_path=prod_path,
        bets_path=bets_path,
        variant_label=str(args.variant_label),
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"shadow weekly JSON: {output_path}")  # noqa: T201


if __name__ == "__main__":
    main()
