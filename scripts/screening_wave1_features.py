"""第1波 新特徴量スクリーニング: DM/TM マイニング + 物理負荷比率.

ベースライン(既存特徴量のみ)と、新特徴量を追加した場合の
Walk-Forward 検証結果を比較し、delta_ROI / delta_PR-AUC を算出する。
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import build_features, get_feature_columns
from vanguard.analysis.model import run_walk_forward

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="第1波特徴量スクリーニング")
    parser.add_argument("--start-date", default="2023-06-01", help="データ開始日")
    parser.add_argument("--end-date", default="2026-03-09", help="データ終了日")
    parser.add_argument("--fold-size-days", type=int, default=30, help="Walk-Forward フォールドサイズ(日)")
    parser.add_argument("--output-dir", default="artifacts/feature_exploration/wave1_screening", help="出力先")
    return parser.parse_args()


def _run_scenario(
    df: pd.DataFrame,
    *,
    name: str,
    include_mining: bool = False,
    include_burden: bool = False,
    fold_size_days: int = 30,
) -> dict:
    """指定フラグで Walk-Forward を実行し、結果サマリを返す."""
    feature_cols = get_feature_columns(
        include_odds=True,
        expanded=True,
        tier2=True,
        include_mining=include_mining,
        include_burden=include_burden,
    )
    available = [c for c in feature_cols if c in df.columns]
    n_features = len(available)

    logger.info("スクリーニング実行", scenario=name, n_features=n_features)
    t0 = time.time()
    result = run_walk_forward(
        df,
        target_col="target_win",
        fold_size_days=fold_size_days,
        include_odds=True,
        include_expanded=True,
        tier2=True,
        include_mining=include_mining,
        include_burden=include_burden,
    )
    elapsed = time.time() - t0

    predictions = result.predictions
    if predictions is not None and len(predictions) > 0:
        top1_mask = predictions.groupby("race_id")["pred_proba"].rank(ascending=False, method="first") == 1
        top1 = predictions[top1_mask]
        n_bets = len(top1)
        hit_rate = float(top1["target_win"].mean()) if n_bets > 0 else 0.0
        odds_col = "odds" if "odds" in top1.columns else None
        if odds_col and n_bets > 0:
            returns = top1.apply(
                lambda r: (float(r[odds_col]) - 1.0) if r["target_win"] == 1 else -1.0,
                axis=1,
            )
            roi = float(returns.mean()) + 1.0
        else:
            roi = float("nan")
    else:
        n_bets = 0
        hit_rate = 0.0
        roi = float("nan")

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
        importance = dict(sorted_imp[:30])

    return {
        "scenario": name,
        "n_features": n_features,
        "n_folds": len(fold_results),
        "avg_logloss": round(avg_logloss, 6),
        "avg_logloss_cal": round(avg_logloss_cal, 6),
        "roi_proxy": round(roi, 6) if roi == roi else None,
        "n_bets": n_bets,
        "hit_rate": round(hit_rate, 4),
        "elapsed_sec": round(elapsed, 1),
        "top30_importance": {k: round(float(v), 4) for k, v in importance.items()},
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

    dm_coverage = feat_df["dm_time_sec"].notna().mean() if "dm_time_sec" in feat_df.columns else 0.0
    tm_coverage = feat_df["tm_score"].notna().mean() if "tm_score" in feat_df.columns else 0.0
    burden_coverage = feat_df["burden_ratio"].notna().mean() if "burden_ratio" in feat_df.columns else 0.0
    logger.info(
        "新特徴量カバレッジ",
        dm_time_sec=round(dm_coverage, 4),
        tm_score=round(tm_coverage, 4),
        burden_ratio=round(burden_coverage, 4),
    )

    coverage = {
        "dm_time_sec": round(dm_coverage, 4),
        "tm_score": round(tm_coverage, 4),
        "burden_ratio": round(burden_coverage, 4),
        "total_rows": len(feat_df),
    }

    scenarios = [
        {"name": "baseline", "include_mining": False, "include_burden": False},
        {"name": "mining_only", "include_mining": True, "include_burden": False},
        {"name": "burden_only", "include_mining": False, "include_burden": True},
        {"name": "mining_and_burden", "include_mining": True, "include_burden": True},
    ]

    results = []
    for scenario in scenarios:
        result = _run_scenario(
            feat_df,
            name=str(scenario["name"]),
            include_mining=bool(scenario["include_mining"]),
            include_burden=bool(scenario["include_burden"]),
            fold_size_days=args.fold_size_days,
        )
        results.append(result)
        logger.info(
            "シナリオ完了",
            scenario=result["scenario"],
            logloss=result["avg_logloss"],
            logloss_cal=result["avg_logloss_cal"],
            n_bets=result["n_bets"],
            elapsed_sec=result["elapsed_sec"],
        )

    baseline = results[0]
    for r in results[1:]:
        r["delta_logloss"] = round(r["avg_logloss"] - baseline["avg_logloss"], 6) if baseline["avg_logloss"] else None
        r["delta_logloss_cal"] = (
            round(r["avg_logloss_cal"] - baseline["avg_logloss_cal"], 6) if baseline["avg_logloss_cal"] else None
        )

    report = {
        "coverage": coverage,
        "results": results,
    }

    report_path = output_dir / "wave1_screening_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("レポート出力完了", path=str(report_path))

    logger.info("=== スクリーニング結果サマリ ===")
    for r in results:
        extra: dict[str, object] = {}
        if "delta_logloss" in r:
            extra["delta_logloss"] = r["delta_logloss"]
            extra["delta_logloss_cal"] = r["delta_logloss_cal"]
        logger.info(
            r["scenario"],
            logloss=r["avg_logloss"],
            logloss_cal=r["avg_logloss_cal"],
            roi_proxy=r["roi_proxy"],
            n_bets=r["n_bets"],
            hit_rate=r["hit_rate"],
            **extra,
        )


if __name__ == "__main__":
    main()
