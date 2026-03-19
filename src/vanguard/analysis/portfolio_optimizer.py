"""フェーズ1: 予測固定ポートフォリオ最適化CLI."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import optuna
import pandas as pd
import structlog

from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams, save_results, simulate_windows

logger = structlog.get_logger()


def _to_toml_value(v: object) -> str:
    """Python の値を TOML リテラルに変換する."""
    if isinstance(v, dict):
        inner = ", ".join(f"{k} = {_to_toml_value(val)}" for k, val in v.items())
        return "{" + inner + "}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    return repr(v)


def _objective_value(
    metrics_df: pd.DataFrame,
    *,
    lambda_dd: float,
    mu_sharpe: float,
    nu_turnover: float,
    dd_limit: float,
    min_bets: int,
) -> float:
    if metrics_df.empty:
        return -1e9
    roi = float(metrics_df["roi_slippage_3pct"].mean())
    sharpe = float(metrics_df["sharpe_ratio"].mean())
    turnover = float(metrics_df["turnover"].mean())
    min_dd = float(metrics_df["max_drawdown"].min())
    dd_penalty = max(0.0, dd_limit - min_dd)
    bets_penalty = 0.0 if int(metrics_df["n_bets"].sum()) >= min_bets else 0.5
    return roi - lambda_dd * dd_penalty + mu_sharpe * sharpe - nu_turnover * turnover - bets_penalty


def _params_from_trial(trial: optuna.Trial) -> PortfolioParams:
    return PortfolioParams(
        w_win=trial.suggest_float("w_win", 0.2, 0.8),
        w_show=trial.suggest_float("w_show", 0.1, 0.6),
        w_wide=trial.suggest_float("w_wide", 0.0, 0.5),
        ev_threshold_win=trial.suggest_float("ev_threshold_win", -0.02, 0.10),
        ev_threshold_show=trial.suggest_float("ev_threshold_show", -0.02, 0.08),
        ev_threshold_wide=trial.suggest_float("ev_threshold_wide", -0.03, 0.12),
        min_odds_win=trial.suggest_float("min_odds_win", 1.1, 3.0),
        max_odds_win=trial.suggest_float("max_odds_win", 8.0, 30.0),
        min_odds_show=trial.suggest_float("min_odds_show", 1.1, 2.0),
        max_odds_show=trial.suggest_float("max_odds_show", 4.0, 18.0),
        min_odds_wide=trial.suggest_float("min_odds_wide", 1.1, 2.0),
        max_odds_wide=trial.suggest_float("max_odds_wide", 4.0, 25.0),
        fixed_bet_amount=trial.suggest_int("fixed_bet_amount", 50, 300, step=10),
        max_bet_per_race=trial.suggest_int("max_bet_per_race", 800, 5000, step=200),
        max_bet_per_day=trial.suggest_int("max_bet_per_day", 6000, 50000, step=1000),
        max_tickets_per_race_per_type=trial.suggest_int("max_tickets_per_race_per_type", 1, 4),
        high_odds_threshold=trial.suggest_float("high_odds_threshold", 8.0, 25.0),
        high_odds_decay=trial.suggest_float("high_odds_decay", 0.3, 1.0),
        wide_pair_topk=trial.suggest_int("wide_pair_topk", 3, 8),
        wide_odds_multiplier=trial.suggest_float("wide_odds_multiplier", 0.3, 0.9),
        enable_domain_decay_odds5to10_pop4to6=True,
        domain_decay_odds5to10_pop4to6=trial.suggest_float("domain_decay_odds5to10_pop4to6", 0.3, 1.0),
        no_bet=NoBetConfig(
            skip_if_odds_drop_gt=trial.suggest_float("skip_if_odds_drop_gt", 0.05, 0.30),
            skip_if_volatility_gt=trial.suggest_float("skip_if_volatility_gt", 0.05, 0.40),
            skip_if_feature_missing_rate_gt=trial.suggest_float("skip_if_feature_missing_rate_gt", 0.10, 0.50),
            min_race_ev=trial.suggest_float("min_race_ev", -0.02, 0.10),
            min_confidence_gap=trial.suggest_float("min_confidence_gap", 0.0, 0.10),
        ),
        show_prob_multiplier=trial.suggest_float("show_prob_multiplier", 1.5, 3.0),
        show_prob_cap=trial.suggest_float("show_prob_cap", 0.90, 0.99),
        show_odds_slope=trial.suggest_float("show_odds_slope", 0.25, 0.60),
        show_odds_intercept=trial.suggest_float("show_odds_intercept", 0.3, 1.2),
        cooccurrence_top3=trial.suggest_float("cooccurrence_top3", 0.9, 1.3),
        cooccurrence_mid=trial.suggest_float("cooccurrence_mid", 0.7, 1.1),
        cooccurrence_low=trial.suggest_float("cooccurrence_low", 0.5, 1.0),
    )


def _params_from_dict(params: dict[str, int | float]) -> PortfolioParams:
    return PortfolioParams(
        w_win=float(params["w_win"]),
        w_show=float(params["w_show"]),
        w_wide=float(params["w_wide"]),
        ev_threshold_win=float(params["ev_threshold_win"]),
        ev_threshold_show=float(params["ev_threshold_show"]),
        ev_threshold_wide=float(params["ev_threshold_wide"]),
        min_odds_win=float(params["min_odds_win"]),
        max_odds_win=float(params["max_odds_win"]),
        min_odds_show=float(params["min_odds_show"]),
        max_odds_show=float(params["max_odds_show"]),
        min_odds_wide=float(params["min_odds_wide"]),
        max_odds_wide=float(params["max_odds_wide"]),
        fixed_bet_amount=int(params["fixed_bet_amount"]),
        max_bet_per_race=int(params["max_bet_per_race"]),
        max_bet_per_day=int(params["max_bet_per_day"]),
        max_tickets_per_race_per_type=int(params["max_tickets_per_race_per_type"]),
        high_odds_threshold=float(params["high_odds_threshold"]),
        high_odds_decay=float(params["high_odds_decay"]),
        wide_pair_topk=int(params["wide_pair_topk"]),
        wide_odds_multiplier=float(params["wide_odds_multiplier"]),
        enable_domain_decay_odds5to10_pop4to6=bool(params.get("enable_domain_decay_odds5to10_pop4to6", True)),
        domain_decay_odds5to10_pop4to6=float(params.get("domain_decay_odds5to10_pop4to6", 1.0)),
        no_bet=NoBetConfig(
            skip_if_odds_drop_gt=float(params["skip_if_odds_drop_gt"]),
            skip_if_volatility_gt=float(params["skip_if_volatility_gt"]),
            skip_if_feature_missing_rate_gt=float(params["skip_if_feature_missing_rate_gt"]),
            min_race_ev=float(params["min_race_ev"]),
            min_confidence_gap=float(params["min_confidence_gap"]),
        ),
        show_prob_multiplier=float(params.get("show_prob_multiplier", 2.1)),
        show_prob_cap=float(params.get("show_prob_cap", 0.98)),
        show_odds_slope=float(params.get("show_odds_slope", 0.42)),
        show_odds_intercept=float(params.get("show_odds_intercept", 0.70)),
        cooccurrence_top3=float(params.get("cooccurrence_top3", 1.10)),
        cooccurrence_mid=float(params.get("cooccurrence_mid", 0.95)),
        cooccurrence_low=float(params.get("cooccurrence_low", 0.80)),
    )


def run_optimization(
    *,
    input_2024: Path,
    input_2023: Path,
    output_root: Path,
    n_trials: int,
    seed: int,
    lambda_dd: float,
    mu_sharpe: float,
    nu_turnover: float,
    dd_limit: float,
    min_bets: int,
) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    study = optuna.create_study(
        study_name="portfolio_opt_fixed_prediction",
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=seed),
    )

    window_to_path = {"2024_2025": input_2024, "2023_2024": input_2023}
    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        params = _params_from_trial(trial)
        results = simulate_windows(window_to_path, params=params)
        metrics_df = pd.DataFrame([{"window": r.window, **asdict(r.metrics)} for r in results])
        score = _objective_value(
            metrics_df,
            lambda_dd=lambda_dd,
            mu_sharpe=mu_sharpe,
            nu_turnover=nu_turnover,
            dd_limit=dd_limit,
            min_bets=min_bets,
        )
        row: dict[str, object] = {"trial": trial.number, "score": score, **trial.params}
        for _, metric_row in metrics_df.iterrows():
            window = str(metric_row["window"])
            row[f"{window}_roi3"] = float(metric_row["roi_slippage_3pct"])
            row[f"{window}_dd"] = float(metric_row["max_drawdown"])
            row[f"{window}_sharpe"] = float(metric_row["sharpe_ratio"])
            row[f"{window}_n_bets"] = int(metric_row["n_bets"])
        trial_rows.append(row)
        return score

    study.optimize(objective, n_trials=n_trials, n_jobs=1)
    trials_df = pd.DataFrame(trial_rows).sort_values("score", ascending=False)
    trials_df.to_csv(output_root / "portfolio_trials.csv", index=False)

    best = study.best_trial
    best_params = _params_from_dict({k: v for k, v in best.params.items() if isinstance(v, (int, float))})
    best_results = simulate_windows(window_to_path, params=best_params)
    save_results(best_results, params=best_params, output_dir=output_root)
    (output_root / "best_portfolio_config.toml").write_text(
        "# generated by portfolio_optimizer.py\n"
        + "\n".join(f"{k} = {_to_toml_value(v)}" for k, v in best_params.model_dump().items())
        + "\n",
        encoding="utf-8",
    )
    best_value = float(best.value) if best.value is not None else float("-inf")
    logger.info("ポートフォリオ最適化が完了", output=str(output_root), best_score=best_value)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="予測固定ポートフォリオ最適化")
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
    parser.add_argument("--output-root", type=Path, default=Path("artifacts/portfolio_opt"), help="出力ルート")
    parser.add_argument("--trials", type=int, default=50, help="試行数")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument("--lambda-dd", type=float, default=2.0, help="DDペナルティ係数")
    parser.add_argument("--mu-sharpe", type=float, default=0.15, help="Sharpe加点係数")
    parser.add_argument("--nu-turnover", type=float, default=0.02, help="売買回転ペナルティ係数")
    parser.add_argument("--dd-limit", type=float, default=-0.20, help="DD下限制約")
    parser.add_argument("--min-bets", type=int, default=150, help="最低ベット件数")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_optimization(
        input_2024=args.input_2024,
        input_2023=args.input_2023,
        output_root=args.output_root,
        n_trials=args.trials,
        seed=args.seed,
        lambda_dd=args.lambda_dd,
        mu_sharpe=args.mu_sharpe,
        nu_turnover=args.nu_turnover,
        dd_limit=args.dd_limit,
        min_bets=args.min_bets,
    )


if __name__ == "__main__":
    main()
