"""フェーズ1: 上位設定の再実行検証ランナー."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs
from vanguard.analysis.portfolio_optimizer import _params_from_dict
from vanguard.analysis.portfolio_simulator import simulate_windows

logger = structlog.get_logger()


def _metric_diff(group: pd.DataFrame, col: str) -> float:
    series = pd.to_numeric(group[col], errors="coerce").dropna()
    if series.empty:
        return 0.0
    return float(series.max() - series.min())


def run(
    *,
    trials_path: Path,
    input_2024: Path,
    input_2023: Path,
    output_root: Path,
    top_k: int,
    repeats: int,
) -> None:
    if not trials_path.exists():
        msg = f"trialファイルが存在しない: {trials_path}"
        raise FileNotFoundError(msg)

    output_root.mkdir(parents=True, exist_ok=True)
    trials_df = pd.read_csv(trials_path).sort_values("score", ascending=False).head(top_k)
    if trials_df.empty:
        msg = f"trialデータが空である: {trials_path}"
        raise ValueError(msg)

    qb_odds_df = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (input_2024, input_2023),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため再現ランナーは近似オッズで継続", exc_info=True)

    run_rows: list[dict[str, object]] = []
    for _, trial in trials_df.iterrows():
        trial_no = int(trial["trial"])
        params = _params_from_dict(
            {
                "w_win": float(trial["w_win"]),
                "w_show": float(trial["w_show"]),
                "w_wide": float(trial["w_wide"]),
                "ev_threshold_win": float(trial["ev_threshold_win"]),
                "ev_threshold_show": float(trial["ev_threshold_show"]),
                "ev_threshold_wide": float(trial["ev_threshold_wide"]),
                "min_odds_win": float(trial["min_odds_win"]),
                "max_odds_win": float(trial["max_odds_win"]),
                "min_odds_show": float(trial["min_odds_show"]),
                "max_odds_show": float(trial["max_odds_show"]),
                "min_odds_wide": float(trial["min_odds_wide"]),
                "max_odds_wide": float(trial["max_odds_wide"]),
                "fixed_bet_amount": int(trial["fixed_bet_amount"]),
                "max_bet_per_race": int(trial["max_bet_per_race"]),
                "max_bet_per_day": int(trial["max_bet_per_day"]),
                "max_tickets_per_race_per_type": int(trial["max_tickets_per_race_per_type"]),
                "high_odds_threshold": float(trial["high_odds_threshold"]),
                "high_odds_decay": float(trial["high_odds_decay"]),
                "wide_pair_topk": int(trial["wide_pair_topk"]),
                "wide_odds_multiplier": float(trial["wide_odds_multiplier"]),
                "enable_domain_decay_odds5to10_pop4to6": bool(trial.get("enable_domain_decay_odds5to10_pop4to6", True)),
                "domain_decay_odds5to10_pop4to6": float(trial.get("domain_decay_odds5to10_pop4to6", 1.0)),
                "skip_if_odds_drop_gt": float(trial["skip_if_odds_drop_gt"]),
                "skip_if_volatility_gt": float(trial["skip_if_volatility_gt"]),
                "skip_if_feature_missing_rate_gt": float(trial["skip_if_feature_missing_rate_gt"]),
                "min_race_ev": float(trial["min_race_ev"]),
                "min_confidence_gap": float(trial["min_confidence_gap"]),
            }
        )

        for repeat_idx in range(1, repeats + 1):
            results = simulate_windows(
                {"2024_2025": input_2024, "2023_2024": input_2023},
                params=params,
                quinella_bracket_odds=qb_odds_df,
            )
            for window_result in results:
                m = window_result.metrics
                run_rows.append(
                    {
                        "trial": trial_no,
                        "repeat": repeat_idx,
                        "window": window_result.window,
                        "roi_slippage_3pct": m.roi_slippage_3pct,
                        "max_drawdown": m.max_drawdown,
                        "sharpe_ratio": m.sharpe_ratio,
                        "n_bets": m.n_bets,
                        "skip_rate": m.skip_rate,
                    }
                )

    runs_df = pd.DataFrame(run_rows)
    runs_df.to_csv(output_root / "repro_runs.csv", index=False)

    summary_rows: list[dict[str, object]] = []
    uniq = runs_df[["trial", "window"]].drop_duplicates()
    for _, pair in uniq.iterrows():
        trial_no = int(pair["trial"])
        window = str(pair["window"])
        group = runs_df[(runs_df["trial"] == trial_no) & (runs_df["window"] == window)]
        summary_rows.append(
            {
                "trial": trial_no,
                "window": window,
                "repeats": int(group["repeat"].nunique()),
                "mean_roi_slippage_3pct": float(group["roi_slippage_3pct"].mean()),
                "mean_max_drawdown": float(group["max_drawdown"].mean()),
                "mean_sharpe_ratio": float(group["sharpe_ratio"].mean()),
                "mean_n_bets": float(group["n_bets"].mean()),
                "diff_roi_slippage_3pct": _metric_diff(group, "roi_slippage_3pct"),
                "diff_max_drawdown": _metric_diff(group, "max_drawdown"),
                "diff_sharpe_ratio": _metric_diff(group, "sharpe_ratio"),
                "diff_n_bets": _metric_diff(group, "n_bets"),
            }
        )
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(output_root / "repro_summary.csv", index=False)

    lines = [
        "# ポートフォリオ上位設定 再実行検証",
        "",
        f"- trials: `{trials_path}`",
        f"- top_k: `{top_k}`",
        f"- repeats: `{repeats}`",
        "",
        "## 再現差分サマリ",
        "",
        "| trial | window | repeats | mean_roi3 | mean_dd | mean_sharpe |",
        "| mean_n_bets | diff_roi3 | diff_dd | diff_sharpe | diff_n_bets |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, row in summary_df.iterrows():
        lines.append(
            f"| {int(row['trial'])} | {row['window']} | {int(row['repeats'])} | "
            f"{float(row['mean_roi_slippage_3pct']):.6f} | {float(row['mean_max_drawdown']):.6f} | "
            f"{float(row['mean_sharpe_ratio']):.6f} | {float(row['mean_n_bets']):.1f} | "
            f"{float(row['diff_roi_slippage_3pct']):.6f} | {float(row['diff_max_drawdown']):.6f} | "
            f"{float(row['diff_sharpe_ratio']):.6f} | {float(row['diff_n_bets']):.1f} |"
        )
    (output_root / "repro_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("再実行検証が完了", output=str(output_root))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ポートフォリオ上位設定の再実行検証")
    parser.add_argument(
        "--trials-path",
        type=Path,
        default=Path("artifacts/portfolio_opt/portfolio_trials.csv"),
        help="最適化結果CSV",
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
        "--output-root",
        type=Path,
        default=Path("artifacts/portfolio_opt/repro"),
        help="出力先",
    )
    parser.add_argument("--top-k", type=int, default=3, help="上位何試行を検証するか")
    parser.add_argument("--repeats", type=int, default=3, help="各設定の再実行回数")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(
        trials_path=args.trials_path,
        input_2024=args.input_2024,
        input_2023=args.input_2023,
        output_root=args.output_root,
        top_k=args.top_k,
        repeats=args.repeats,
    )


if __name__ == "__main__":
    main()
