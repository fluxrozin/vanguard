"""M3 校正→再最適化→legacy比較を一括実行する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import (
    build_m3_calibration_dataset,
    build_triple_calibration_dataset,
    save_calibrators,
    train_all,
)
from vanguard.analysis.data_loader import (
    load_exacta_payouts,
    load_quinella_payouts,
    load_trifecta_payouts,
    load_trio_payouts,
    load_wide_payouts,
)
from vanguard.analysis.portfolio_optimizer import run_optimization
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    compute_metrics_by_bet_type,
    load_params_from_toml,
    save_results,
    simulate_windows,
)

logger = structlog.get_logger()


def _to_float(value: object, *, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_int(value: object, *, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="M3 校正と再最適化フローを実行する")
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
        "--base-config",
        type=Path,
        default=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
        help="legacy比較で使うベース設定",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("artifacts/portfolio_opt/m3_flow"),
        help="M3フロー出力ディレクトリ",
    )
    parser.add_argument(
        "--models-dir",
        type=Path,
        default=Path("artifacts/models"),
        help="校正モデルの保存先",
    )
    parser.add_argument("--trials", type=int, default=30, help="再最適化trial数")
    parser.add_argument("--jobs", type=int, default=4, help="再最適化の並列trial数")
    parser.add_argument("--seed", type=int, default=42, help="乱数シード")
    parser.add_argument("--lambda-dd", type=float, default=2.0, help="DDペナルティ係数")
    parser.add_argument("--mu-sharpe", type=float, default=0.15, help="Sharpe加点係数")
    parser.add_argument("--nu-turnover", type=float, default=0.02, help="回転率ペナルティ係数")
    parser.add_argument("--dd-limit", type=float, default=-0.30, help="DD下限制約")
    parser.add_argument("--min-bets", type=int, default=150, help="最低ベット件数")
    return parser.parse_args()


def _load_payouts_with_fallback() -> tuple[
    pd.DataFrame | None, pd.DataFrame | None, pd.DataFrame | None, pd.DataFrame | None, pd.DataFrame | None
]:
    wide: pd.DataFrame | None
    quinella: pd.DataFrame | None
    exacta: pd.DataFrame | None
    trio: pd.DataFrame | None
    trifecta: pd.DataFrame | None

    try:
        wide = load_wide_payouts()
    except Exception:
        logger.warning("ワイド払戻のロードに失敗したためデフォルト係数を利用", exc_info=True)
        wide = None
    try:
        quinella = load_quinella_payouts()
    except Exception:
        logger.warning("馬連払戻のロードに失敗したため近似式にフォールバック", exc_info=True)
        quinella = None
    try:
        exacta = load_exacta_payouts()
    except Exception:
        logger.warning("馬単払戻のロードに失敗したため近似式にフォールバック", exc_info=True)
        exacta = None
    try:
        trio = load_trio_payouts()
    except Exception:
        logger.warning("三連複払戻のロードに失敗したため近似式にフォールバック", exc_info=True)
        trio = None
    try:
        trifecta = load_trifecta_payouts()
    except Exception:
        logger.warning("三連単払戻のロードに失敗したため近似式にフォールバック", exc_info=True)
        trifecta = None
    return wide, quinella, exacta, trio, trifecta


def _build_and_save_calibrators(
    *,
    input_2024: Path,
    input_2023: Path,
    output_root: Path,
    models_dir: Path,
) -> Path:
    pred_2024 = pd.read_csv(input_2024)
    pred_2023 = pd.read_csv(input_2023)
    all_pred = pd.concat([pred_2024, pred_2023], ignore_index=True)
    wide_payouts, quinella_payouts, exacta_payouts, trio_payouts, trifecta_payouts = _load_payouts_with_fallback()

    m3_dataset = build_m3_calibration_dataset(
        all_pred,
        quinella_payouts=quinella_payouts,
        exacta_payouts=exacta_payouts,
    )
    dataset_path = output_root / "m3_calibration_dataset.csv"
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    m3_dataset.to_csv(dataset_path, index=False)

    summary: dict[str, object] = {
        "rows": len(m3_dataset),
        "races": int(m3_dataset["race_id"].nunique()) if not m3_dataset.empty else 0,
        "quinella_hit_rate": float(m3_dataset["quinella_hit"].mean()) if not m3_dataset.empty else 0.0,
        "exacta_hit_rate": float(m3_dataset["exacta_hit"].mean()) if not m3_dataset.empty else 0.0,
        "quinella_payout_nonzero": int((m3_dataset["quinella_payout"] > 0).sum()) if not m3_dataset.empty else 0,
        "exacta_payout_nonzero": int((m3_dataset["exacta_payout"] > 0).sum()) if not m3_dataset.empty else 0,
    }

    triple_dataset = build_triple_calibration_dataset(
        all_pred,
        trio_payouts=trio_payouts,
        trifecta_payouts=trifecta_payouts,
    )
    if not triple_dataset.empty:
        triple_dataset_path = output_root / "triple_calibration_dataset.csv"
        triple_dataset.to_csv(triple_dataset_path, index=False)
        trio_rows = triple_dataset[triple_dataset["bet_type"] == "trio"]
        trifecta_rows = triple_dataset[triple_dataset["bet_type"] == "trifecta"]
        summary["triple_rows"] = len(triple_dataset)
        summary["trio_hit_rate"] = float(trio_rows["trio_hit"].mean()) if not trio_rows.empty else 0.0
        summary["trifecta_hit_rate"] = float(trifecta_rows["trifecta_hit"].mean()) if not trifecta_rows.empty else 0.0
        summary["trio_payout_nonzero"] = int((trio_rows["trio_payout"] > 0).sum()) if not trio_rows.empty else 0
        summary["trifecta_payout_nonzero"] = (
            int((trifecta_rows["trifecta_payout"] > 0).sum()) if not trifecta_rows.empty else 0
        )
        logger.info("三連系校正データセットを保存", path=str(triple_dataset_path), rows=len(triple_dataset))

    (output_root / "m3_calibration_dataset_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    calibrators = train_all(
        all_pred,
        wide_payouts=wide_payouts,
        quinella_payouts=quinella_payouts,
        exacta_payouts=exacta_payouts,
        trio_payouts=trio_payouts,
        trifecta_payouts=trifecta_payouts,
    )
    save_calibrators(calibrators, models_dir)
    logger.info("全券種校正データセットと校正器を更新", dataset_path=str(dataset_path), models_dir=str(models_dir))
    return dataset_path


def _legacy_equivalent_params(base_params: PortfolioParams) -> PortfolioParams:
    payload = base_params.model_dump()
    payload["w_quinella"] = 0.0
    payload["w_exacta"] = 0.0
    payload["w_trio"] = 0.0
    payload["w_trifecta"] = 0.0
    return PortfolioParams(**payload)


def _run_legacy_compare(
    *,
    input_2024: Path,
    input_2023: Path,
    base_config: Path,
    output_dir: Path,
) -> None:
    base_params = load_params_from_toml(base_config, use_default_budget_profile=False)
    legacy_params = _legacy_equivalent_params(base_params)
    window_to_path = {"2024_2025": input_2024, "2023_2024": input_2023}
    qb_odds_df = None
    try:
        from vanguard.analysis.data_loader import load_quinella_bracket_odds_for_prediction_csvs

        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (input_2024, input_2023),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため legacy 比較は近似オッズで継続", exc_info=True)
    results = simulate_windows(
        window_to_path,
        params=legacy_params,
        quinella_bracket_odds=qb_odds_df,
    )
    save_results(results, params=legacy_params, output_dir=output_dir)
    logger.info("legacy比較用シミュレーションを完了", output_dir=str(output_dir))


def _metrics_with_label(metrics_path: Path, *, label: str) -> pd.DataFrame:
    df = pd.read_csv(metrics_path)
    out = df.copy()
    out["label"] = label
    return out


def _safe_read_bets(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _build_comparison_report(*, output_root: Path, legacy_dir: Path, m3_dir: Path) -> tuple[Path, Path]:
    legacy_metrics = _metrics_with_label(legacy_dir / "portfolio_metrics.csv", label="legacy_equiv")
    m3_metrics = _metrics_with_label(m3_dir / "portfolio_metrics.csv", label="m3_opt_30")

    merged = legacy_metrics.merge(
        m3_metrics,
        on="window",
        suffixes=("_legacy", "_m3"),
        how="outer",
    )
    for key in ("roi_slippage_3pct", "max_drawdown", "n_bets", "total_profit", "skip_rate"):
        merged[f"delta_{key}"] = merged[f"{key}_m3"] - merged[f"{key}_legacy"]
    merged = merged.sort_values("window")

    csv_path = output_root / "legacy_vs_m3_comparison.csv"
    merged.to_csv(csv_path, index=False)

    legacy_bets = _safe_read_bets(legacy_dir / "portfolio_bets.csv")
    m3_bets = _safe_read_bets(m3_dir / "portfolio_bets.csv")
    by_type = {
        "legacy_equiv": compute_metrics_by_bet_type(legacy_bets),
        "m3_opt_30": compute_metrics_by_bet_type(m3_bets),
    }
    by_type_path = output_root / "legacy_vs_m3_by_bet_type.json"
    by_type_path.write_text(json.dumps(by_type, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# M3 校正・再最適化 比較レポート",
        "",
        f"- 生成時刻: {pd.Timestamp.utcnow().isoformat()}",
        f"- legacy 指標: `{legacy_dir / 'portfolio_metrics.csv'}`",
        f"- M3 指標: `{m3_dir / 'portfolio_metrics.csv'}`",
        f"- 券種別比較: `{by_type_path}`",
        "",
        "## window別差分 (m3 - legacy)",
        "",
    ]
    for _, row in merged.iterrows():
        window = str(row.get("window", ""))
        lines.append(
            f"- `{window}`: ROI Δ={_to_float(row.get('delta_roi_slippage_3pct')):+.4f}, "
            f"MaxDD Δ={_to_float(row.get('delta_max_drawdown')):+.4f}, "
            f"n_bets Δ={_to_int(row.get('delta_n_bets')):+d}, "
            f"profit Δ={_to_int(row.get('delta_total_profit')):+d}, "
            f"skip_rate Δ={_to_float(row.get('delta_skip_rate')):+.4f}"
        )

    md_path = output_root / "legacy_vs_m3_comparison.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return csv_path, md_path


def _calibrators_exist(models_dir: Path) -> bool:
    """校正モデルが既に保存済みかどうかを判定する."""
    required = ["show_prob_calibrator.joblib", "trio_prob_calibrator.joblib", "trifecta_prob_calibrator.joblib"]
    return all((models_dir / f).exists() for f in required)


def main() -> None:
    args = _parse_args()
    output_root = args.output_root
    output_root.mkdir(parents=True, exist_ok=True)

    if _calibrators_exist(args.models_dir):
        dataset_path = output_root / "m3_calibration_dataset.csv"
        logger.info("校正モデルが既に存在するためスキップ", models_dir=str(args.models_dir))
    else:
        dataset_path = _build_and_save_calibrators(
            input_2024=args.input_2024,
            input_2023=args.input_2023,
            output_root=output_root,
            models_dir=args.models_dir,
        )

    legacy_dir = output_root / "legacy_equiv"
    if (legacy_dir / "portfolio_metrics.csv").exists():
        logger.info("レガシー比較が既に存在するためスキップ", legacy_dir=str(legacy_dir))
    else:
        _run_legacy_compare(
            input_2024=args.input_2024,
            input_2023=args.input_2023,
            base_config=args.base_config,
            output_dir=legacy_dir,
        )

    m3_opt_dir = output_root / "m3_opt_30"
    run_optimization(
        input_2024=args.input_2024,
        input_2023=args.input_2023,
        output_root=m3_opt_dir,
        n_trials=int(args.trials),
        seed=int(args.seed),
        lambda_dd=float(args.lambda_dd),
        mu_sharpe=float(args.mu_sharpe),
        nu_turnover=float(args.nu_turnover),
        dd_limit=float(args.dd_limit),
        min_bets=int(args.min_bets),
        models_dir=args.models_dir,
        n_jobs=int(args.jobs),
    )

    compare_csv, compare_md = _build_comparison_report(
        output_root=output_root,
        legacy_dir=legacy_dir,
        m3_dir=m3_opt_dir,
    )
    done = {
        "m3_calibration_dataset_path": str(dataset_path),
        "legacy_dir": str(legacy_dir),
        "m3_opt_dir": str(m3_opt_dir),
        "comparison_csv": str(compare_csv),
        "comparison_md": str(compare_md),
    }
    (output_root / "run_summary.json").write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("M3一括フローが完了", **done)


if __name__ == "__main__":
    main()
