"""burden_only 特徴量の seed ロバスト性検証.

3 つの乱数シード(7, 42, 168)で baseline / burden_only を比較し、
一貫して logloss_cal が改善されるかを確認する。
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import build_backtest_dataframe
from vanguard.analysis.features import build_features, get_feature_columns
from vanguard.analysis.model import run_walk_forward

logger = structlog.get_logger()

SEEDS = [7, 42, 168]
OUTPUT_DIR = Path("artifacts/feature_exploration/burden_seed_robustness")


def _run_scenario(
    df: pd.DataFrame,
    *,
    name: str,
    include_burden: bool,
    seed: int,
    fold_size_days: int = 30,
) -> dict:
    """指定シード・フラグで Walk-Forward を実行し結果を返す."""
    feature_cols = get_feature_columns(
        include_odds=True,
        tier2=True,
        include_burden=include_burden,
    )
    available = [c for c in feature_cols if c in df.columns]
    n_features = len(available)

    logger.info("シナリオ実行", scenario=name, seed=seed, n_features=n_features)
    t0 = time.time()
    result = run_walk_forward(
        df,
        target_col="target_win",
        fold_size_days=fold_size_days,
        include_odds=True,
        tier2=True,
        include_burden=include_burden,
        lgbm_params={"random_state": seed},
    )
    elapsed = time.time() - t0

    fold_results = [
        {
            "fold_id": f.fold_id,
            "logloss": f.logloss,
            "logloss_calibrated": f.logloss_calibrated,
        }
        for f in result.fold_results
    ]
    avg_logloss = sum(f["logloss"] for f in fold_results) / max(len(fold_results), 1)
    avg_logloss_cal = sum(f["logloss_calibrated"] for f in fold_results) / max(len(fold_results), 1)

    predictions = result.predictions
    if predictions is not None and len(predictions) > 0:
        top1_mask = predictions.groupby("race_id")["pred_proba"].rank(ascending=False, method="first") == 1
        top1 = predictions[top1_mask]
        n_bets = len(top1)
        hit_rate = float(top1["target_win"].mean()) if n_bets > 0 else 0.0
        if "odds" in top1.columns and n_bets > 0:
            returns = top1.apply(
                lambda r: (float(r["odds"]) - 1.0) if r["target_win"] == 1 else -1.0,
                axis=1,
            )
            roi_proxy = float(returns.mean()) + 1.0
        else:
            roi_proxy = float("nan")
    else:
        n_bets = 0
        hit_rate = 0.0
        roi_proxy = float("nan")

    return {
        "scenario": name,
        "seed": seed,
        "n_features": n_features,
        "avg_logloss": round(avg_logloss, 6),
        "avg_logloss_cal": round(avg_logloss_cal, 6),
        "roi_proxy": round(roi_proxy, 6) if roi_proxy == roi_proxy else None,
        "n_bets": n_bets,
        "hit_rate": round(hit_rate, 4),
        "elapsed_sec": round(elapsed, 1),
    }


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("データロード開始")
    base_df = build_backtest_dataframe(
        start_date="2024-01-01",
        end_date="2026-03-09",
        include_previous_features=True,
        include_optional_joins=True,
        include_discourse_features=True,
        include_structured_comment_features=False,
        include_expanded_stats=True,
        include_bloodline_features=True,
        include_course_features=True,
        include_mining_predictions=True,
    )
    feat_df = build_features(base_df)
    logger.info("特徴量生成完了", rows=len(feat_df))

    all_results = []
    for seed in SEEDS:
        for include_burden, name in [(False, "baseline"), (True, "burden_only")]:
            result = _run_scenario(
                feat_df,
                name=name,
                include_burden=include_burden,
                seed=seed,
            )
            all_results.append(result)
            logger.info(
                "完了",
                scenario=result["scenario"],
                seed=result["seed"],
                logloss_cal=result["avg_logloss_cal"],
                roi_proxy=result["roi_proxy"],
            )

    deltas = []
    for seed in SEEDS:
        bl = next(r for r in all_results if r["seed"] == seed and r["scenario"] == "baseline")
        bo = next(r for r in all_results if r["seed"] == seed and r["scenario"] == "burden_only")
        delta_logloss_cal = round(bo["avg_logloss_cal"] - bl["avg_logloss_cal"], 6)
        deltas.append(
            {
                "seed": seed,
                "baseline_logloss_cal": bl["avg_logloss_cal"],
                "burden_logloss_cal": bo["avg_logloss_cal"],
                "delta_logloss_cal": delta_logloss_cal,
                "improved": delta_logloss_cal < 0,
            }
        )

    n_improved = sum(1 for d in deltas if d["improved"])
    report = {
        "seeds": SEEDS,
        "deltas": deltas,
        "n_improved": n_improved,
        "all_improved": n_improved == len(SEEDS),
        "results": all_results,
    }

    report_path = OUTPUT_DIR / "burden_seed_robustness.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("レポート出力完了", path=str(report_path))

    logger.info("=== seed ロバスト性検証結果 ===")
    for d in deltas:
        logger.info(
            f"seed={d['seed']}",
            baseline=d["baseline_logloss_cal"],
            burden=d["burden_logloss_cal"],
            delta=d["delta_logloss_cal"],
            improved=d["improved"],
        )
    logger.info(
        "判定",
        n_improved=n_improved,
        total=len(SEEDS),
        all_improved=report["all_improved"],
    )


if __name__ == "__main__":
    main()
