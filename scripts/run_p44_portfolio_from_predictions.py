#!/usr/bin/env python3
"""P4-4 本番近似: `profitability_runner` の predictions.csv を日付分割し 8 券種 portfolio_simulator を回す.

`simulate_windows` に渡す 2 窓は `race_date` の前後で同一 CSV を機械分割する (ラベルは `p44_early` / `p44_late`)。
`--params-toml` には重み・閾値を与える; 予算は
`configs/portfolio/budget_profile_5000_180000.toml` を `load_params_from_toml` がマージする。

Examples:
    uv run python scripts/run_p44_portfolio_from_predictions.py \\
      --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/predictions.csv \\
      --output-dir artifacts/portfolio_opt/p44_proxy/unified_opt_best_t67_fsd21

    # L1 (run_t2_8_l1) と候補条件を揃える
    # (既定: DB 枠番付帯; --no-enrich-bracket-from-db)
    # 旧 800/21000 円枠: --budget-profile-toml configs/portfolio/budget_profile_800_21000.toml
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import load_calibrators
from vanguard.analysis.data_loader import (
    load_quinella_bracket_odds_for_prediction_csvs,
    merge_bracket_numbers_into_predictions_dataframe,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml, save_results, simulate_windows

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--split-date", default="2025-08-01", help="この日未満を early、以上を late")
    parser.add_argument(
        "--params-toml",
        type=Path,
        default=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("artifacts/models"),
        help="券種キャリブレータ (show 等)。無ければフォールバック",
    )
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--no-enrich-bracket-from-db",
        action="store_true",
        help="DB から bracket_number を付帯しない (L1 `run_t2_8` と候補条件を揃えない)",
    )
    parser.add_argument(
        "--budget-profile-toml",
        type=Path,
        default=None,
        help="予算系キーの上書き元 TOML (省略時は configs/portfolio/budget_profile_5000_180000.toml)",
    )
    parser.add_argument(
        "--clear-milp-min-spend",
        action="store_true",
        help="読み込んだ params の [milp_min_spend_jpy_by_bet_type] を空にする (L2c0 感度・p42 §7.1a 手順1)",
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()
    pred_path = args.predictions if args.predictions.is_absolute() else root / args.predictions
    out_root = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir
    params_path = args.params_toml if args.params_toml.is_absolute() else root / args.params_toml
    models_dir = args.models_dir if args.models_dir.is_absolute() else root / args.models_dir

    if not pred_path.is_file():
        msg = f"predictions が見つからない: {pred_path}"
        raise FileNotFoundError(msg)

    if params_path.is_file():
        params = load_params_from_toml(
            params_path,
            budget_profile_path=args.budget_profile_toml,
        )
    else:
        params = PortfolioParams()
    if args.clear_milp_min_spend:
        params = params.model_copy(update={"milp_min_spend_jpy_by_bet_type": {}})
    calibrators = load_calibrators(models_dir)

    df = pd.read_csv(pred_path)
    if not args.no_enrich_bracket_from_db:
        try:
            df = merge_bracket_numbers_into_predictions_dataframe(df, statement_timeout_ms=300_000)
        except Exception:
            logger.warning("枠番付帯に失敗。列なしのまま継続", exc_info=True)
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce")
    df = df.dropna(subset=["race_date"])
    split = pd.Timestamp(args.split_date)
    early_df = df[df["race_date"] < split]
    late_df = df[df["race_date"] >= split]
    if early_df.empty or late_df.empty:
        msg = f"分割後に空窓: early={len(early_df)} late={len(late_df)} split={args.split_date}"
        raise ValueError(msg)

    out_root.mkdir(parents=True, exist_ok=True)
    p_early = out_root / "predictions_p44_early.csv"
    p_late = out_root / "predictions_p44_late.csv"
    early_df.to_csv(p_early, index=False)
    late_df.to_csv(p_late, index=False)

    qb_odds_df = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (p_late, p_early),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため近似で継続", exc_info=True)

    portfolio_out = out_root / "portfolio_out"
    results = simulate_windows(
        {"p44_late": p_late, "p44_early": p_early},
        params=params,
        calibrators=calibrators,
        quinella_bracket_odds=qb_odds_df,
    )
    save_results(results, params=params, output_dir=portfolio_out)

    meta = {
        "predictions_source": str(pred_path.resolve()),
        "split_date": args.split_date,
        "n_rows_early": len(early_df),
        "n_rows_late": len(late_df),
        "params_toml": str(params_path.resolve()) if params_path.is_file() else None,
        "enrich_bracket_from_db": (not args.no_enrich_bracket_from_db),
        "clear_milp_min_spend": args.clear_milp_min_spend,
    }
    (out_root / "p44_portfolio_proxy_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("p44 portfolio proxy 完了", output=str(portfolio_out))


if __name__ == "__main__":
    main()
