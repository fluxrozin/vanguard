"""LightGBM 単体 vs ツリーアンサンブルの Walk-Forward スクリーニング.

現行の最良特徴量セット (DM/TM マイニング + 物理負荷比率) を固定し、
LightGBM 単体・LGBM+CatBoost (2 脚)・LGBM+CatBoost+XGBoost (3 脚) を比較する。
`ensemble_lgbm_weight` をグリッドし、3 脚時は `ensemble_catboost_share_of_secondary` もグリッドする。
T1-5 (LGBM 重み ≧ 各副系) を満たさない組はスキップする。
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
from vanguard.analysis.model import _ensemble_tree_weights, run_walk_forward

logger = structlog.get_logger()

_DEFAULT_THREE_LEG_SHARES = (0.3, 0.5, 0.7)


def _t1_5_allows_blend(*, w_lgb: float, share: float, include_xgb: bool) -> bool:
    """`profitability_runner.ModelConfig` と同じ T1-5 を満たすか."""
    w_lgb_f, w_cat, w_xgb = _ensemble_tree_weights(
        ensemble_lgbm_weight=w_lgb,
        ensemble_catboost_share_of_secondary=share,
        ensemble_include_xgboost=include_xgb,
    )
    tol = 1e-9
    cat_ok = not (w_cat > tol and w_lgb_f + tol < w_cat)
    xgb_ok = not (w_xgb > tol and w_lgb_f + tol < w_xgb)
    return cat_ok and xgb_ok


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ツリーアンサンブル Walk-Forward スクリーニング (2 / 3 脚)")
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
    parser.add_argument(
        "--include-xgboost",
        action="store_true",
        help="3 脚 (LGBM+CatBoost+XGBoost)。未指定時は 2 脚 (LGBM+CatBoost)",
    )
    parser.add_argument(
        "--catboost-share-grid",
        nargs="+",
        type=float,
        default=None,
        metavar="SHARE",
        help=(
            "3 脚時: ensemble_catboost_share_of_secondary のグリッド (0〜1)。省略時は 0.3 0.5 0.7。2 脚時は無視される。"
        ),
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
    ensemble_include_xgboost: bool = False,
    ensemble_catboost_share_of_secondary: float = 0.5,
) -> dict:
    """指定設定で Walk-Forward を実行し、結果サマリを返す."""
    logger.info(
        "スクリーニング実行",
        scenario=name,
        ensemble=ensemble,
        lgbm_weight=lgbm_weight if ensemble else "N/A",
        ensemble_include_xgboost=ensemble_include_xgboost if ensemble else False,
        catboost_share_of_secondary=ensemble_catboost_share_of_secondary if ensemble else None,
    )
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
        ensemble_include_xgboost=ensemble_include_xgboost if ensemble else False,
        ensemble_catboost_share_of_secondary=ensemble_catboost_share_of_secondary,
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

    if ensemble:
        w_lgb_out, w_cat_out, w_xgb_out = _ensemble_tree_weights(
            ensemble_lgbm_weight=lgbm_weight,
            ensemble_catboost_share_of_secondary=ensemble_catboost_share_of_secondary,
            ensemble_include_xgboost=ensemble_include_xgboost,
        )
        share_report = float(ensemble_catboost_share_of_secondary)
    else:
        w_lgb_out, w_cat_out, w_xgb_out = 1.0, 0.0, 0.0
        share_report = None

    return {
        "scenario": name,
        "ensemble": ensemble,
        "ensemble_include_xgboost": bool(ensemble and ensemble_include_xgboost),
        "ensemble_catboost_share_of_secondary": share_report,
        "lgbm_weight": lgbm_weight if ensemble else 1.0,
        "w_lgb": w_lgb_out,
        "w_cat": w_cat_out,
        "w_xgb": w_xgb_out,
        "n_folds": len(fold_results),
        "avg_logloss": round(avg_logloss, 6),
        "avg_logloss_cal": round(avg_logloss_cal, 6),
        **roi_metrics,
        "elapsed_sec": round(elapsed, 1),
        "top20_importance": {k: round(float(v), 4) for k, v in importance.items()},
    }


def _scenario_name(*, w_lgb: float, share: float | None, three_leg: bool) -> str:
    """結果行・ログ用のシナリオ名."""
    wi = round(w_lgb * 100)
    if not three_leg or share is None:
        return f"ensemble_w{w_lgb:.1f}"
    si = round(share * 100)
    return f"ensemble_3leg_w{wi:03d}_s{si:03d}"


def main() -> None:
    args = _parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    three_leg = bool(args.include_xgboost)
    share_grid: tuple[float, ...]
    if three_leg:
        if args.catboost_share_grid is not None:
            share_grid = tuple(args.catboost_share_grid)
        else:
            share_grid = _DEFAULT_THREE_LEG_SHARES
        for s in share_grid:
            if not 0.0 <= s <= 1.0:
                msg = f"catboost share は 0〜1 が必要: {s}"
                raise SystemExit(msg)
    else:
        share_grid = (0.5,)  # run_walk_forward 既定; 2 脚では副系配分に使われない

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
        for share in share_grid:
            if three_leg and not _t1_5_allows_blend(w_lgb=weight, share=share, include_xgb=True):
                logger.info(
                    "T1-5 によりスキップ",
                    w_lgb=weight,
                    ensemble_catboost_share_of_secondary=share,
                )
                continue
            name = _scenario_name(w_lgb=weight, share=share if three_leg else None, three_leg=three_leg)
            eff_share = float(share) if three_leg else 0.5
            result = _run_scenario(
                feat_df,
                name=name,
                ensemble=True,
                lgbm_weight=weight,
                fold_size_days=args.fold_size_days,
                ensemble_include_xgboost=three_leg,
                ensemble_catboost_share_of_secondary=eff_share,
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
                ensemble_include_xgboost=three_leg,
                catboost_share_of_secondary=eff_share if three_leg else None,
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
            "ensemble_include_xgboost": three_leg,
            "catboost_share_grid": list(share_grid) if three_leg else None,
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
            "ensemble_include_xgboost": r.get("ensemble_include_xgboost", False),
            "ensemble_catboost_share_of_secondary": r.get("ensemble_catboost_share_of_secondary"),
            "w_lgb": r.get("w_lgb"),
            "w_cat": r.get("w_cat"),
            "w_xgb": r.get("w_xgb"),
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
