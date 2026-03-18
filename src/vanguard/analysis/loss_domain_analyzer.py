"""フェーズ2: 2023-2024 敗北ドメイン分析."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

logger = structlog.get_logger()


def _load_inputs(run_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    bets_path = run_dir / "bets_detail.csv"
    daily_path = run_dir / "daily_summary.csv"
    if not bets_path.exists():
        msg = f"bets_detail.csv が存在しない: {bets_path}"
        raise FileNotFoundError(msg)
    if not daily_path.exists():
        msg = f"daily_summary.csv が存在しない: {daily_path}"
        raise FileNotFoundError(msg)
    bets = pd.read_csv(bets_path)
    daily = pd.read_csv(daily_path)
    if bets.empty:
        msg = f"bets_detail.csv が空である: {bets_path}"
        raise ValueError(msg)
    if daily.empty:
        msg = f"daily_summary.csv が空である: {daily_path}"
        raise ValueError(msg)
    return bets, daily


def _enrich_bets(bets: pd.DataFrame) -> pd.DataFrame:
    out = bets.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    out["month"] = out["race_date"].dt.month
    out["weekday"] = out["race_date"].dt.dayofweek
    out["venue_code"] = out["race_id"].astype(str).str.slice(8, 10)

    odds_bins = [0.0, 3.0, 5.0, 10.0, 20.0, 50.0, np.inf]
    odds_labels = ["lt3", "3to5", "5to10", "10to20", "20to50", "ge50"]
    out["odds_band"] = pd.cut(
        pd.to_numeric(out["odds"], errors="coerce").fillna(0.0),
        bins=odds_bins,
        labels=odds_labels,
        include_lowest=True,
    ).astype(str)

    pop_bins = [0, 3, 6, 9, 12, np.inf]
    pop_labels = ["fav1_3", "pop4_6", "pop7_9", "pop10_12", "pop13_plus"]
    out["popularity_band"] = pd.cut(
        pd.to_numeric(out["popularity"], errors="coerce").fillna(99.0),
        bins=pop_bins,
        labels=pop_labels,
        include_lowest=True,
    ).astype(str)

    out["ev_band"] = pd.cut(
        pd.to_numeric(out["ev_adj"], errors="coerce").fillna(0.0),
        bins=[-np.inf, 0.2, 0.5, 1.0, np.inf],
        labels=["ev_low", "ev_mid", "ev_high", "ev_extreme"],
        include_lowest=True,
    ).astype(str)
    return out


def _build_loss_day_table(daily: pd.DataFrame) -> pd.DataFrame:
    out = daily.copy()
    out["race_date"] = pd.to_datetime(out["race_date"]).dt.normalize()
    # 大DD日: drawdown 下位10%かつ日次損益がマイナス
    dd_threshold = float(out["drawdown"].quantile(0.10))
    loss_threshold = float(out["profit_sum"].quantile(0.10))
    out["is_big_dd_day"] = (out["drawdown"] <= dd_threshold) & (out["profit_sum"] <= 0)
    out["is_big_loss_day"] = out["profit_sum"] <= loss_threshold
    return out


def _aggregate_domain(
    bets: pd.DataFrame,
    *,
    group_col: str,
    min_bets: int,
) -> pd.DataFrame:
    grouped = (
        bets.groupby(group_col, as_index=False)
        .agg(
            n_bets=("race_id", "count"),
            n_hits=("is_hit", "sum"),
            total_bet=("bet_amount", "sum"),
            total_return=("payout", "sum"),
            total_profit=("profit", "sum"),
            mean_ev=("ev_adj", "mean"),
            mean_pred=("pred_proba", "mean"),
            mean_odds=("odds", "mean"),
        )
        .copy()
    )
    grouped["hit_rate"] = grouped["n_hits"] / grouped["n_bets"].clip(lower=1)
    grouped["roi"] = grouped["total_return"] / grouped["total_bet"].clip(lower=1)
    grouped["profit_per_bet"] = grouped["total_profit"] / grouped["n_bets"].clip(lower=1)
    grouped = grouped[grouped["n_bets"] >= min_bets].copy()
    return grouped.sort_values(["profit_per_bet", "roi", "n_bets"], ascending=[True, True, False])


def _select_rules(domain_df: pd.DataFrame, *, worst_k: int, best_k: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    worst = domain_df[domain_df["profit_per_bet"] < 0].head(worst_k).copy()
    positive = domain_df[domain_df["profit_per_bet"] > 0].copy()
    best = positive.sort_values(["profit_per_bet", "roi"], ascending=[False, False]).head(best_k)
    return worst, best


def run(
    *,
    run_dir: Path,
    output_dir: Path,
    min_bets_per_bucket: int,
    worst_k: int,
    best_k: int,
) -> None:
    bets_raw, daily_raw = _load_inputs(run_dir)
    bets = _enrich_bets(bets_raw)
    loss_days = _build_loss_day_table(daily_raw)
    output_dir.mkdir(parents=True, exist_ok=True)

    loss_days.to_csv(output_dir / "loss_days.csv", index=False)

    buckets = ["odds_band", "popularity_band", "ev_band", "venue_code", "month", "weekday"]
    domain_tables: list[pd.DataFrame] = []
    rule_rows: list[dict[str, object]] = []
    for bucket in buckets:
        agg = _aggregate_domain(bets, group_col=bucket, min_bets=min_bets_per_bucket)
        if agg.empty:
            continue
        agg["domain_axis"] = bucket
        domain_tables.append(agg)
        worst, best = _select_rules(agg, worst_k=worst_k, best_k=best_k)
        for _, row in worst.iterrows():
            rule_rows.append(
                {
                    "rule_type": "loss_prone",
                    "domain_axis": bucket,
                    "domain_value": str(row[bucket]),
                    "n_bets": int(row["n_bets"]),
                    "roi": float(row["roi"]),
                    "profit_per_bet": float(row["profit_per_bet"]),
                }
            )
        for _, row in best.iterrows():
            rule_rows.append(
                {
                    "rule_type": "win_prone",
                    "domain_axis": bucket,
                    "domain_value": str(row[bucket]),
                    "n_bets": int(row["n_bets"]),
                    "roi": float(row["roi"]),
                    "profit_per_bet": float(row["profit_per_bet"]),
                }
            )

    domain_df = pd.concat(domain_tables, ignore_index=True) if domain_tables else pd.DataFrame()
    domain_df.to_csv(output_dir / "loss_domain_summary.csv", index=False)

    rules_df = pd.DataFrame(rule_rows).sort_values(["rule_type", "profit_per_bet"], ascending=[True, True])
    rules_df.to_csv(output_dir / "loss_domain_rules.csv", index=False)

    meta = {
        "run_dir": str(run_dir),
        "n_bets": len(bets),
        "n_loss_days": int(loss_days["is_big_dd_day"].sum()),
        "min_bets_per_bucket": min_bets_per_bucket,
        "worst_k": worst_k,
        "best_k": best_k,
    }
    (output_dir / "run_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    report_lines = [
        "# 2023-2024 敗北ドメイン分析",
        "",
        f"- source_run: `{run_dir}`",
        f"- n_bets: `{len(bets)}`",
        f"- big_dd_days: `{int(loss_days['is_big_dd_day'].sum())}`",
        "",
        "## 負けやすい条件(候補)",
        "",
    ]
    loss_rules = rules_df[rules_df["rule_type"] == "loss_prone"].head(12)
    if loss_rules.empty:
        report_lines.append("- 抽出なし")
    else:
        for _, row in loss_rules.iterrows():
            report_lines.append(
                f"- `{row['domain_axis']}={row['domain_value']}`: roi={float(row['roi']):.3f}, "
                f"profit_per_bet={float(row['profit_per_bet']):+.2f}, n={int(row['n_bets'])}"
            )

    report_lines.extend(["", "## 勝ちやすい条件(候補)", ""])
    win_rules = rules_df[rules_df["rule_type"] == "win_prone"].head(12)
    if win_rules.empty:
        report_lines.append("- 抽出なし")
    else:
        for _, row in win_rules.iterrows():
            report_lines.append(
                f"- `{row['domain_axis']}={row['domain_value']}`: roi={float(row['roi']):.3f}, "
                f"profit_per_bet={float(row['profit_per_bet']):+.2f}, n={int(row['n_bets'])}"
            )
    (output_dir / "loss_domain_report.md").write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    logger.info("敗北ドメイン分析が完了", output=str(output_dir))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="2023-2024 敗北ドメイン分析")
    parser.add_argument(
        "--run-dir",
        type=Path,
        default=Path(
            "artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1/20260306-231951"
        ),
        help="分析対象のバックテストrunディレクトリ",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/error_analysis/2023_2024"),
        help="出力先",
    )
    parser.add_argument("--min-bets-per-bucket", type=int, default=20, help="集計軸の最小件数")
    parser.add_argument("--worst-k", type=int, default=4, help="各軸の悪化側抽出件数")
    parser.add_argument("--best-k", type=int, default=2, help="各軸の改善側抽出件数")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(
        run_dir=args.run_dir,
        output_dir=args.output_dir,
        min_bets_per_bucket=args.min_bets_per_bucket,
        worst_k=args.worst_k,
        best_k=args.best_k,
    )


if __name__ == "__main__":
    main()
