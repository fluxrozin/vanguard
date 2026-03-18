"""LightGBM 単体 vs LightGBM + CatBoost アンサンブルのスクリーニング.

現行の最良特徴量セット(DM/TM マイニング + 物理負荷比率)を固定し、
LightGBM 単体とアンサンブルの Walk-Forward 検証結果を比較する。
lgbm_weight を複数値でグリッドサーチし、最適な重み配分を特定する。
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import build_features
from vanguard.analysis.model import run_walk_forward

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LightGBM+CatBoost アンサンブルスクリーニング")
    parser.add_argument("--start-date", default="2023-06-01", help="データ開始日")
    parser.add_argument("--end-date", default="2026-03-09", help="データ終了日")
    parser.add_argument("--fold-size-days", type=int, default=30, help="Walk-Forward フォールドサイズ(日)")
    parser.add_argument(
        "--output-dir",
        default="artifacts/feature_exploration/ensemble_screening",
        help="出力先",
    )
    parser.add_argument(
        "--lgbm-weights",
        nargs="+",
        type=float,
        default=[0.3, 0.4, 0.5, 0.6, 0.7],
        help="アンサンブル時の LightGBM 重みグリッド",
    )
    return parser.parse_args()


def _evaluate_top1_roi(predictions: pd.DataFrame) -> dict:
    """Top-1 ベット戦略での ROI・的中率を計算する."""
    if predictions.empty:
        return {"n_bets": 0, "hit_rate": 0.0, "roi_proxy": float("nan")}

    top1_mask = predictions.groupby("race_id")["pred_proba"].rank(ascending=False, method="first") == 1
    top1 = predictions[top1_mask]
    n_bets = len(top1)
    hit_rate = float(top1["target_win"].mean()) if n_bets > 0 else 0.0

    if "odds" in top1.columns and n_bets > 0:
        returns = top1.apply(
            lambda r: (float(r["odds"]) - 1.0) if r["target_win"] == 1 else -1.0,
            axis=1,
        )
        roi = float(returns.mean()) + 1.0
    else:
        roi = float("nan")

    return {"n_bets": n_bets, "hit_rate": round(hit_rate, 4), "roi_proxy": round(roi, 6) if roi == roi else None}


def _run_scenario(
    df: pd.DataFrame,
    *,
    name: str,
    ensemble: bool = False,
    lgbm_weight: float = 0.5,
    fold_size_days: int = 30,
) -> dict:
    """指定設定で Walk-Forward を実行し、結果サマリを返す."""
    logger.info("スクリーニング実行", scenario=name, ensemble=ensemble, lgbm_weight=lgbm_weight if ensemble else "N/A")
    t0 = time.time()
    result = run_walk_forward(
        df,
        target_col="target_win",
        fold_size_days=fold_size_days,
        include_odds=True,
        tier2=True,
        include_mining=True,
        include_burden=True,
        ensemble=ensemble,
        ensemble_lgbm_weight=lgbm_weight,
    )
    elapsed = time.time() - t0

    roi_metrics = _evaluate_top1_roi(result.predictions)

    fold_results = [
        {
            "fold_id": f.fold_id,
            "n_train": f.n_train,
            "n_test": f.n_test,
            "logloss": f.logloss,
            "logloss_calibrated": f.logloss_calibrated,
        }
        for f in result.fold_results
    ]
    avg_logloss = sum(f["logloss"] for f in fold_results) / max(len(fold_results), 1)
    avg_logloss_cal = sum(f["logloss_calibrated"] for f in fold_results) / max(len(fold_results), 1)

    importance: dict[str, float] = {}
    if result.feature_importances:
        sorted_imp = sorted(result.feature_importances.items(), key=lambda x: x[1], reverse=True)
        importance = dict(sorted_imp[:20])

    return {
        "scenario": name,
        "ensemble": ensemble,
        "lgbm_weight": lgbm_weight if ensemble else 1.0,
        "n_folds": len(fold_results),
        "avg_logloss": round(avg_logloss, 6),
        "avg_logloss_cal": round(avg_logloss_cal, 6),
        **roi_metrics,
        "elapsed_sec": round(elapsed, 1),
        "top20_importance": {k: round(float(v), 4) for k, v in importance.items()},
    }


def main() -> None:
    args = _parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info("データロード開始", start_date=args.start_date, end_date=args.end_date)
    base_df = build_backtest_dataframe(
        start_date=args.start_date,
        end_date=args.end_date,
        include_previous_features=True,
        include_optional_joins=True,
        include_discourse_features=True,
        include_structured_comment_features=False,
        include_expanded_stats=True,
        include_bloodline_features=True,
        include_course_features=True,
        include_mining_predictions=True,
    )

    logger.info("特徴量生成開始", raw_columns=len(base_df.columns))
    feat_df = build_features(base_df)
    logger.info("特徴量生成完了", rows=len(feat_df), columns=len(feat_df.columns))

    results: list[dict] = []

    baseline = _run_scenario(
        feat_df,
        name="lgbm_only",
        ensemble=False,
        fold_size_days=args.fold_size_days,
    )
    results.append(baseline)
    logger.info(
        "ベースライン完了",
        logloss=baseline["avg_logloss"],
        logloss_cal=baseline["avg_logloss_cal"],
        roi_proxy=baseline["roi_proxy"],
        n_bets=baseline["n_bets"],
        hit_rate=baseline["hit_rate"],
    )

    for weight in args.lgbm_weights:
        name = f"ensemble_w{weight:.1f}"
        result = _run_scenario(
            feat_df,
            name=name,
            ensemble=True,
            lgbm_weight=weight,
            fold_size_days=args.fold_size_days,
        )
        results.append(result)

        delta_ll = round(result["avg_logloss"] - baseline["avg_logloss"], 6)
        delta_ll_cal = round(result["avg_logloss_cal"] - baseline["avg_logloss_cal"], 6)
        result["delta_logloss"] = delta_ll
        result["delta_logloss_cal"] = delta_ll_cal

        logger.info(
            "アンサンブル完了",
            scenario=name,
            lgbm_weight=weight,
            logloss=result["avg_logloss"],
            delta_logloss=delta_ll,
            roi_proxy=result["roi_proxy"],
            n_bets=result["n_bets"],
            hit_rate=result["hit_rate"],
            elapsed_sec=result["elapsed_sec"],
        )

    report = {
        "config": {
            "start_date": args.start_date,
            "end_date": args.end_date,
            "fold_size_days": args.fold_size_days,
            "lgbm_weights": args.lgbm_weights,
            "total_rows": len(feat_df),
        },
        "results": results,
    }

    report_path = output_dir / "ensemble_screening_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("レポート出力完了", path=str(report_path))

    logger.info("=== アンサンブルスクリーニング結果サマリ ===")
    summary_rows = []
    for r in results:
        row = {
            "scenario": r["scenario"],
            "lgbm_weight": r["lgbm_weight"],
            "logloss": r["avg_logloss"],
            "logloss_cal": r["avg_logloss_cal"],
            "roi_proxy": r["roi_proxy"],
            "n_bets": r["n_bets"],
            "hit_rate": r["hit_rate"],
        }
        if "delta_logloss" in r:
            row["delta_logloss"] = r["delta_logloss"]
        summary_rows.append(row)
        logger.info(r["scenario"], **{k: v for k, v in row.items() if k != "scenario"})

    summary_df = pd.DataFrame(summary_rows)
    summary_path = output_dir / "ensemble_screening_summary.csv"
    summary_df.to_csv(summary_path, index=False)
    logger.info("サマリ CSV 出力完了", path=str(summary_path))


if __name__ == "__main__":
    main()
