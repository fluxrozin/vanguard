"""Phase A 特徴量スクリーニング: 条件マッチ拡張 + 枠順展開クロス特徴量.

ベースライン(DM/TM + burden)に対して、expanded(条件マッチ拡張)と
cross(枠順展開クロス)特徴量の追加効果を検証する。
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
    parser = argparse.ArgumentParser(description="Phase A 特徴量スクリーニング")
    parser.add_argument("--start-date", default="2023-04-01", help="データ開始日")
    parser.add_argument("--end-date", default="2026-03-15", help="データ終了日")
    parser.add_argument("--fold-size-days", type=int, default=30, help="フォールドサイズ(日)")
    parser.add_argument(
        "--output-dir",
        default="artifacts/feature_exploration/phase_a_screening",
        help="出力先",
    )
    return parser.parse_args()


def _run_scenario(
    df: pd.DataFrame,
    *,
    name: str,
    include_expanded: bool = False,
    include_cross: bool = False,
    fold_size_days: int = 30,
) -> dict:
    """指定フラグで Walk-Forward を実行し、結果サマリを返す."""
    feature_cols = get_feature_columns(
        include_odds=True,
        expanded=include_expanded,
        tier2=True,
        include_structured_comment=True,
        include_mining=True,
        include_burden=True,
        include_cross=include_cross,
    )
    available = [c for c in feature_cols if c in df.columns]
    n_features = len(available)

    logger.info("スクリーニング実行", scenario=name, n_features=n_features)
    t0 = time.time()
    result = run_walk_forward(
        df,
        target_col="target_win",
        fold_size_days=fold_size_days,
        calibration_method="platt",
        include_odds=True,
        tier2=True,
        include_structured_comment=True,
        include_mining=True,
        include_burden=True,
        include_expanded=include_expanded,
        include_cross=include_cross,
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
        include_structured_comment_features=True,
        include_expanded_stats=True,
        include_bloodline_features=True,
        include_course_features=True,
        include_mining_predictions=True,
    )

    logger.info("特徴量生成開始", raw_columns=len(base_df.columns))
    feat_df = build_features(base_df)

    cross_coverage: dict[str, float] = {}
    for col in [
        "condition_reliability",
        "distance_reliability",
        "front_inner_advantage",
        "pace_front_runner",
        "condition_x_confidence",
        "bracket_position_ratio",
    ]:
        if col in feat_df.columns:
            cross_coverage[col] = round(float(feat_df[col].notna().mean()), 4)
    logger.info("クロス特徴量カバレッジ", **cross_coverage)

    scenarios = [
        {"name": "baseline_dm_tm_burden", "include_expanded": False, "include_cross": False},
        {"name": "expanded_only", "include_expanded": True, "include_cross": False},
        {"name": "cross_only", "include_expanded": False, "include_cross": True},
        {"name": "expanded_and_cross", "include_expanded": True, "include_cross": True},
    ]

    results: list[dict] = []
    for scenario in scenarios:
        result = _run_scenario(
            feat_df,
            name=str(scenario["name"]),
            include_expanded=bool(scenario["include_expanded"]),
            include_cross=bool(scenario["include_cross"]),
            fold_size_days=args.fold_size_days,
        )
        results.append(result)
        logger.info(
            "シナリオ完了",
            scenario=result["scenario"],
            logloss=result["avg_logloss"],
            logloss_cal=result["avg_logloss_cal"],
            hit_rate=result["hit_rate"],
            roi_proxy=result["roi_proxy"],
            n_features=result["n_features"],
            elapsed_sec=result["elapsed_sec"],
        )

    baseline = results[0]
    for r in results[1:]:
        r["delta_logloss"] = round(r["avg_logloss"] - baseline["avg_logloss"], 6)
        r["delta_logloss_cal"] = round(r["avg_logloss_cal"] - baseline["avg_logloss_cal"], 6)
        r["delta_hit_rate"] = round(r["hit_rate"] - baseline["hit_rate"], 4)

    report = {
        "cross_coverage": cross_coverage,
        "results": results,
    }

    report_path = output_dir / "phase_a_screening_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("レポート出力完了", path=str(report_path))

    logger.info("=== Phase A スクリーニング結果サマリ ===")
    header = f"{'scenario':<30} {'logloss':>10} {'ll_cal':>10} {'hit_rate':>10} {'roi_proxy':>10} {'feats':>6}"
    logger.info(header)
    for r in results:
        delta = ""
        if "delta_logloss" in r:
            delta = f" (dl={r['delta_logloss']:+.6f}, dh={r['delta_hit_rate']:+.4f})"
        line = (
            f"{r['scenario']:<30} {r['avg_logloss']:>10.6f} {r['avg_logloss_cal']:>10.6f}"
            f" {r['hit_rate']:>10.4f} {r['roi_proxy'] or 'N/A':>10} {r['n_features']:>6}{delta}"
        )
        logger.info(line)


if __name__ == "__main__":
    main()
