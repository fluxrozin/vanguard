"""P5 Phase 5.B: false negative rate Shadow 集計 (層 B).

mvp_weekly の portfolio_bets + predictions を Decision モデルでスコアし、
閾値別 FNR を算出する。本番 ``decision_score_threshold=0`` は維持。

Usage:
    uv run python scripts/run_p5_fnr_shadow_layer_b.py
    uv run python scripts/run_p5_fnr_shadow_layer_b.py --week-labels 2026w10,2026w11
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()

DEFAULT_THRESHOLDS: tuple[float, ...] = (0.05, 0.10, 0.20, 0.50)
DEFAULT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_OOF_PRED = Path("artifacts/decision_dataset/v0_2_p5_oof_full_20260527/oof_predictions_combined.csv")
DEFAULT_OUT = Path("artifacts/decision_dataset/p5_fnr_shadow_layer_b_20260527")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="P5 FNR Shadow 層 B 集計")
    p.add_argument("--week-labels", default=",".join(DEFAULT_WEEKS))
    p.add_argument("--thresholds", default=",".join(str(t) for t in DEFAULT_THRESHOLDS))
    p.add_argument("--oof-predictions-path", type=Path, default=DEFAULT_OOF_PRED)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUT)
    p.add_argument(
        "--feature-set",
        default="v0_1",
        choices=(
            "v0",
            "v0_1",
            "v0_2",
            "v0_2_race_meta",
            "v0_2_pre_off",
            "v0_2_race_meta_pre_off",
        ),
    )
    return p.parse_args()


def _build_decision_dataset(predictions_path: Path, output_path: Path, *, feature_set: str) -> None:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/build_decision_dataset.py",
        "--predictions-path",
        str(predictions_path),
        "--output-path",
        str(output_path),
        "--include-v0-1-extras",
    ]
    if feature_set in ("v0_2", "v0_2_race_meta", "v0_2_pre_off", "v0_2_race_meta_pre_off"):
        cmd.append("--include-v0-2-extras")
    if feature_set in ("v0_2_race_meta", "v0_2_race_meta_pre_off"):
        cmd.append("--include-race-meta")
    if feature_set in ("v0_2_pre_off", "v0_2_race_meta_pre_off"):
        cmd.append("--include-pre-off-extras")
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)


def _train_model(dataset_path: Path, model_path: Path, metrics_path: Path, *, feature_set: str) -> dict[str, Any]:
    cmd = [
        "uv",
        "run",
        "python",
        "scripts/train_decision_lgbm.py",
        "--dataset-path",
        str(dataset_path),
        "--model-output-path",
        str(model_path),
        "--metrics-path",
        str(metrics_path),
        "--feature-set",
        feature_set,
    ]
    result = subprocess.run(cmd, check=False, text=True, capture_output=True)
    if result.returncode != 0:
        sys.stderr.write(result.stdout)
        sys.stderr.write(result.stderr)
        raise SystemExit(result.returncode)
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def _score_predictions(
    predictions_path: Path,
    model_path: Path,
    output_path: Path,
    *,
    feature_set: str,
) -> pd.DataFrame:
    import pickle

    import numpy as np

    from vanguard.analysis.decision_read_shadow import normalize_weekly_predictions_for_decision

    preds = pd.read_csv(predictions_path)
    preds = normalize_weekly_predictions_for_decision(preds)

    if feature_set in ("v0", "v0_1"):
        from vanguard.analysis.decision_scorer import score_predictions

        scored = score_predictions(preds, model_path=model_path, feature_set=feature_set)
        scored.to_csv(output_path, index=False)
        return scored

    from typing import cast

    from vanguard.analysis.decision_dataset import build_decision_dataset_from_predictions
    from vanguard.analysis.decision_train import FeatureSet, _columns_for_feature_set, _prepare_feature_matrix

    include_race_meta = feature_set in ("v0_2_race_meta", "v0_2_race_meta_pre_off")
    include_pre_off = feature_set in ("v0_2_pre_off", "v0_2_race_meta_pre_off")
    decision_df = build_decision_dataset_from_predictions(
        preds,
        include_v0_2_extras=True,
        include_race_meta=include_race_meta,
        include_pre_off_extras=include_pre_off,
    )
    fs = cast(FeatureSet, feature_set)
    with model_path.open("rb") as f:
        clf = pickle.load(f)
    x = _prepare_feature_matrix(decision_df, feature_set=fs)
    cols = _columns_for_feature_set(fs)
    proba = clf.predict_proba(x[list(cols)])[:, 1]
    scored = preds.copy()
    scored["decision_score"] = proba
    scored["decision_recommend"] = np.where(proba >= 0.5, "BET", "NO_BET")
    scored.to_csv(output_path, index=False)
    return scored


def _weekly_fnr(
    *,
    week_label: str,
    model_path: Path,
    thresholds: tuple[float, ...],
    feature_set: str,
) -> dict[str, Any]:
    from vanguard.analysis.decision_fnr import (
        aggregate_race_max_decision_score,
        aggregate_race_profit_from_portfolio_bets,
        compute_false_negative_rate_sweep,
    )

    bets_path = MVP_WEEKLY_DIR / f"{week_label}_portfolio_bets.csv"
    pred_path = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    if not bets_path.is_file() or not pred_path.is_file():
        return {
            "week_label": week_label,
            "status": "skipped",
            "reason": "portfolio_bets_or_predictions_missing",
        }
    bets = pd.read_csv(bets_path)
    race_profits = aggregate_race_profit_from_portfolio_bets(bets)
    scored = _score_predictions(
        pred_path,
        model_path,
        Path(tempfile.gettempdir()) / f"{week_label}_scored.csv",
        feature_set=feature_set,
    )
    race_scores = aggregate_race_max_decision_score(scored)
    fnr = compute_false_negative_rate_sweep(
        race_profits=race_profits,
        race_scores=race_scores,
        thresholds=thresholds,
    )
    return {
        "week_label": week_label,
        "status": "ok",
        "portfolio_bet_races": len(race_profits),
        "fnr": fnr,
    }


def run_layer_b(
    *,
    week_labels: list[str],
    thresholds: tuple[float, ...],
    oof_predictions_path: Path,
    output_dir: Path,
    feature_set: str,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset_path = output_dir / "decision_train_oof.parquet"
    model_path = output_dir / f"decision_lgbm_{feature_set}.pkl"
    metrics_path = output_dir / f"train_metrics_{feature_set}.json"

    if not oof_predictions_path.is_file():
        msg = f"OOF predictions が存在しない: {oof_predictions_path}"
        raise FileNotFoundError(msg)

    logger.info("decision dataset 構築", path=str(dataset_path))
    _build_decision_dataset(oof_predictions_path, dataset_path, feature_set=feature_set)
    logger.info("Decision モデル学習", feature_set=feature_set)
    train_metrics = _train_model(dataset_path, model_path, metrics_path, feature_set=feature_set)

    weekly_results = [
        _weekly_fnr(
            week_label=label,
            model_path=model_path,
            thresholds=thresholds,
            feature_set=feature_set,
        )
        for label in week_labels
    ]
    ok_weeks = [w for w in weekly_results if w.get("status") == "ok"]
    all_pass = bool(ok_weeks) and all(w["fnr"]["all_pass_under_5pct"] for w in ok_weeks)

    summary: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "feature_set": feature_set,
        "thresholds": list(thresholds),
        "week_labels": week_labels,
        "train_metrics": train_metrics,
        "weekly_results": weekly_results,
        "all_weeks_pass_under_5pct": all_pass,
        "model_path": str(model_path),
    }
    summary_path = output_dir / "p5_fnr_shadow_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("FNR 集計完了", path=str(summary_path), all_pass=all_pass)
    return summary


def main() -> None:
    args = _parse_args()
    weeks = [w.strip() for w in str(args.week_labels).split(",") if w.strip()]
    thresholds = tuple(float(x.strip()) for x in str(args.thresholds).split(",") if x.strip())
    summary = run_layer_b(
        week_labels=weeks,
        thresholds=thresholds,
        oof_predictions_path=args.oof_predictions_path,
        output_dir=args.output_dir,
        feature_set=str(args.feature_set),
    )
    out_path = args.output_dir / "p5_fnr_shadow_summary.json"
    print(json.dumps({"summary_path": str(out_path), **summary}, ensure_ascii=False))  # noqa: T201


if __name__ == "__main__":
    main()
