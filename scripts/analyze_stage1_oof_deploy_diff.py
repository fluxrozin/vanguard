#!/usr/bin/env python3
"""OOF 較正勝率と deploy 再スコア勝率の差分分析."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import structlog
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from vanguard.analysis.pipeline_deploy_rescore import DEPLOY_PROBA_COLUMN
from vanguard.analysis.standard_v3_backtest_review import (
    _compute_ece_from_calibration_bins,
    _safe_roc_auc,
    compute_race_wise_auc_metrics,
)

logger = structlog.get_logger()

OOF_SCORE_COLUMN = "pred_proba_calibrated"
CALIBRATION_BIN_COUNT = 5


@dataclass(frozen=True, slots=True)
class SliceMetrics:
    """期間スライスごとの差分指標."""

    slice_label: str
    n_rows: int
    n_races: int
    mean_l1: float | None
    median_l1: float | None
    top1_match_rate: float | None
    mean_deploy_minus_oof: float | None
    oof_win_auc: float | None
    deploy_win_auc: float | None
    oof_ece_pt: float | None
    deploy_ece_pt: float | None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OOF vs deploy Stage1 差分分析")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv"),
        help="deploy 再スコア済み CSV (OOF 列 + pred_proba_deploy)",
    )
    parser.add_argument("--start", type=str, default="2025-01-01", help="分析開始日 (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, default="2026-06-07", help="分析終了日 (YYYY-MM-DD)")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/monitoring/stage1_oof_deploy_diff"),
        help="JSON / CSV 出力先",
    )
    return parser.parse_args()


def _load_frame(path: Path, *, start: str, end: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"race_id", "horse_number", "race_date", OOF_SCORE_COLUMN, DEPLOY_PROBA_COLUMN, "target_win"}
    missing = required - set(df.columns)
    if missing:
        msg = f"必須列が不足: {sorted(missing)}"
        raise ValueError(msg)
    df["race_date"] = pd.to_datetime(df["race_date"], errors="coerce")
    mask = (df["race_date"] >= pd.Timestamp(start)) & (df["race_date"] <= pd.Timestamp(end))
    filtered = df.loc[mask].copy()
    filtered[OOF_SCORE_COLUMN] = pd.to_numeric(filtered[OOF_SCORE_COLUMN], errors="coerce")
    filtered[DEPLOY_PROBA_COLUMN] = pd.to_numeric(filtered[DEPLOY_PROBA_COLUMN], errors="coerce")
    return filtered


def _normalize_race_probs(scores: pd.Series) -> pd.Series:
    total = scores.sum()
    if total <= 0 or scores.isna().all():
        return scores * np.nan
    return scores / total


def _top_horse(scores: pd.Series, horses: pd.Series) -> int | None:
    valid = scores.notna()
    if not valid.any():
        return None
    idx = scores[valid].idxmax()
    return int(horses.loc[idx])


def _l1_distance(oof: pd.Series, deploy: pd.Series) -> float | None:
    if oof.isna().all() or deploy.isna().all():
        return None
    aligned = pd.concat([oof.fillna(0.0), deploy.fillna(0.0)], axis=1)
    return float((aligned.iloc[:, 0] - aligned.iloc[:, 1]).abs().sum())


def _compute_calibration_bins(frame: pd.DataFrame, score_col: str) -> list[dict[str, Any]]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if y.nunique() < 2 or len(p) < CALIBRATION_BIN_COUNT * 5:
        return []
    fraction_pos, mean_pred = calibration_curve(
        y,
        p,
        n_bins=CALIBRATION_BIN_COUNT,
        strategy="quantile",
    )
    return [
        {"bin": idx, "mean_pred": float(pred), "actual_rate": float(actual)}
        for idx, (actual, pred) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1)
    ]


def _ece_pt(frame: pd.DataFrame, score_col: str) -> float | None:
    bins = _compute_calibration_bins(frame, score_col)
    ece_obj = _compute_ece_from_calibration_bins(bins)
    ece = ece_obj.get("ece")
    return float(ece) * 100.0 if isinstance(ece, (int, float)) else None


def _model_metrics(frame: pd.DataFrame, score_col: str) -> dict[str, Any]:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    bins = _compute_calibration_bins(frame, score_col)
    ece_obj = _compute_ece_from_calibration_bins(bins)
    ece = ece_obj.get("ece")
    return {
        "win_auc": _safe_roc_auc(y, p),
        "pr_auc": float(average_precision_score(y, p)) if y.nunique() >= 2 else None,
        "log_loss": float(log_loss(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "ece_pt": float(ece) * 100.0 if isinstance(ece, (int, float)) else None,
        "calibration_bins": [
            {
                "bin": row["bin"],
                "mean_pred_pct": float(row["mean_pred"]) * 100.0,
                "actual_rate_pct": float(row["actual_rate"]) * 100.0,
                "gap_pt": (float(row["actual_rate"]) - float(row["mean_pred"])) * 100.0,
            }
            for row in bins
        ],
    }


def _race_wise_auc(frame: pd.DataFrame, score_col: str) -> float | None:
    tmp = frame.copy()
    tmp["pred_proba"] = pd.to_numeric(tmp[score_col], errors="coerce").fillna(0.0)
    tmp_path = Path("/tmp") / f"stage1_diff_{score_col}.csv"
    tmp.to_csv(tmp_path, index=False)
    metrics = compute_race_wise_auc_metrics(window_to_path={"window": tmp_path})
    if not metrics.get("available"):
        return None
    mean = metrics.get("race_wise_auc_mean")
    return float(mean) if isinstance(mean, (int, float)) else None


def _analyze_races(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for race_id, race_df in frame.groupby("race_id", observed=True):
        horses = race_df["horse_number"]
        oof_raw = race_df[OOF_SCORE_COLUMN]
        deploy_raw = race_df[DEPLOY_PROBA_COLUMN]
        oof_norm = _normalize_race_probs(oof_raw)
        deploy_norm = _normalize_race_probs(deploy_raw)
        oof_top = _top_horse(oof_norm, horses)
        deploy_top = _top_horse(deploy_norm, horses)
        delta = deploy_raw - oof_raw
        rows.append(
            {
                "race_id": str(race_id),
                "race_date": race_df["race_date"].iloc[0].strftime("%Y-%m-%d"),
                "n_horses": len(race_df),
                "l1_norm": _l1_distance(oof_norm, deploy_norm),
                "top1_match": oof_top == deploy_top if oof_top is not None and deploy_top is not None else None,
                "oof_top_horse": oof_top,
                "deploy_top_horse": deploy_top,
                "mean_deploy_minus_oof": float(delta.mean()) if delta.notna().any() else None,
                "max_deploy_minus_oof": float(delta.max()) if delta.notna().any() else None,
                "deploy_missing_rows": int(deploy_raw.isna().sum()),
            }
        )
    race_df_out = pd.DataFrame(rows)
    l1 = race_df_out["l1_norm"].dropna()
    top_match = race_df_out["top1_match"].dropna()
    summary = {
        "n_races": len(race_df_out),
        "mean_l1": float(l1.mean()) if not l1.empty else None,
        "median_l1": float(l1.median()) if not l1.empty else None,
        "p90_l1": float(l1.quantile(0.9)) if not l1.empty else None,
        "top1_match_rate": float(top_match.mean()) if not top_match.empty else None,
        "top1_mismatch_races": int((top_match == 0).sum()) if not top_match.empty else 0,
        "mean_deploy_minus_oof": float(race_df_out["mean_deploy_minus_oof"].mean()),
        "deploy_missing_races": int((race_df_out["deploy_missing_rows"] > 0).sum()),
    }
    return race_df_out, summary


def _slice_frame(frame: pd.DataFrame, *, label: str, start: str | None, end: str | None) -> pd.DataFrame:
    if start is None and end is None:
        return frame
    dates = frame["race_date"]
    mask = pd.Series(True, index=frame.index)
    if start is not None:
        mask &= dates >= pd.Timestamp(start)
    if end is not None:
        mask &= dates <= pd.Timestamp(end)
    return frame.loc[mask]


def _analyze_slice(frame: pd.DataFrame, label: str) -> SliceMetrics:
    if frame.empty:
        return SliceMetrics(
            slice_label=label,
            n_rows=0,
            n_races=0,
            mean_l1=None,
            median_l1=None,
            top1_match_rate=None,
            mean_deploy_minus_oof=None,
            oof_win_auc=None,
            deploy_win_auc=None,
            oof_ece_pt=None,
            deploy_ece_pt=None,
        )
    _race_df, race_summary = _analyze_races(frame)
    oof_metrics = _model_metrics(frame, OOF_SCORE_COLUMN)
    deploy_metrics = _model_metrics(frame, DEPLOY_PROBA_COLUMN)
    return SliceMetrics(
        slice_label=label,
        n_rows=len(frame),
        n_races=int(frame["race_id"].nunique()),
        mean_l1=race_summary["mean_l1"],
        median_l1=race_summary["median_l1"],
        top1_match_rate=race_summary["top1_match_rate"],
        mean_deploy_minus_oof=race_summary["mean_deploy_minus_oof"],
        oof_win_auc=oof_metrics["win_auc"],
        deploy_win_auc=deploy_metrics["win_auc"],
        oof_ece_pt=oof_metrics["ece_pt"],
        deploy_ece_pt=deploy_metrics["ece_pt"],
    )


def _horse_level_corr(frame: pd.DataFrame) -> dict[str, Any]:
    valid = frame[[OOF_SCORE_COLUMN, DEPLOY_PROBA_COLUMN]].dropna()
    if valid.empty:
        return {"pearson": None, "spearman": None, "n_rows": 0}
    pearson = float(valid[OOF_SCORE_COLUMN].corr(valid[DEPLOY_PROBA_COLUMN], method="pearson"))
    spearman = float(valid[OOF_SCORE_COLUMN].corr(valid[DEPLOY_PROBA_COLUMN], method="spearman"))
    return {"pearson": pearson, "spearman": spearman, "n_rows": len(valid)}


def main() -> None:
    args = _parse_args()
    frame = _load_frame(args.input, start=args.start, end=args.end)
    logger.info(
        "stage1_diff_loaded",
        input=str(args.input),
        rows=len(frame),
        races=int(frame["race_id"].nunique()),
        start=args.start,
        end=args.end,
    )

    race_df, race_summary = _analyze_races(frame)
    oof_metrics = _model_metrics(frame, OOF_SCORE_COLUMN)
    deploy_metrics = _model_metrics(frame, DEPLOY_PROBA_COLUMN)
    horse_corr = _horse_level_corr(frame)

    slices = [
        _analyze_slice(frame, "overall"),
        _analyze_slice(_slice_frame(frame, label="2025_h1", start="2025-01-01", end="2025-06-30"), "2025_h1"),
        _analyze_slice(_slice_frame(frame, label="2025_h2", start="2025-07-01", end="2025-12-31"), "2025_h2"),
        _analyze_slice(_slice_frame(frame, label="2026_ytd", start="2026-01-01", end=args.end), "2026_ytd"),
    ]

    l1_quartiles = race_df["l1_norm"].dropna()
    if l1_quartiles.empty:
        high_l1 = race_df.iloc[0:0]
    else:
        high_l1 = race_df.loc[race_df["l1_norm"] >= l1_quartiles.quantile(0.75)]
    top_mismatch = race_df.loc[race_df["top1_match"] == False]  # noqa: E712

    report = {
        "generated_at": datetime.now().astimezone().isoformat(),
        "input_path": str(args.input),
        "period": {"start": args.start, "end": args.end},
        "columns": {"oof": OOF_SCORE_COLUMN, "deploy": DEPLOY_PROBA_COLUMN},
        "coverage": {
            "n_rows": len(frame),
            "n_races": int(frame["race_id"].nunique()),
            "deploy_missing_rows": int(frame[DEPLOY_PROBA_COLUMN].isna().sum()),
        },
        "race_divergence": race_summary,
        "horse_correlation": horse_corr,
        "oof_metrics": oof_metrics,
        "deploy_metrics": deploy_metrics,
        "race_wise_auc": {
            "oof": _race_wise_auc(frame, OOF_SCORE_COLUMN),
            "deploy": _race_wise_auc(frame, DEPLOY_PROBA_COLUMN),
        },
        "delta_auc": (
            (deploy_metrics["win_auc"] or 0.0) - (oof_metrics["win_auc"] or 0.0)
            if oof_metrics["win_auc"] is not None and deploy_metrics["win_auc"] is not None
            else None
        ),
        "delta_ece_pt": (
            (deploy_metrics["ece_pt"] or 0.0) - (oof_metrics["ece_pt"] or 0.0)
            if oof_metrics["ece_pt"] is not None and deploy_metrics["ece_pt"] is not None
            else None
        ),
        "slices": [asdict(s) for s in slices],
        "high_l1_quartile": {
            "threshold": float(l1_quartiles.quantile(0.75)) if not l1_quartiles.empty else None,
            "n_races": len(high_l1),
            "top1_mismatch_rate": float(high_l1["top1_match"].eq(False).mean()) if not high_l1.empty else None,
        },
        "top1_mismatch": {
            "n_races": len(top_mismatch),
            "share_of_races": float(len(top_mismatch) / len(race_df)) if len(race_df) else None,
        },
        "interpretation_hints": [
            "mean_l1 はレース内正規化勝率ベクトルの L1 距離。大きいほど順位付けがズレる。",
            "mean_deploy_minus_oof > 0 は deploy が同馬に対し OOF より高い勝率を付けがち (過信方向)。",
            "deploy ECE 悪化 + AUC 低下は、較正再 fit と順位付け経路の両方要因切り分けが必要。",
        ],
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / f"stage1_oof_deploy_diff_{args.start}_{args.end}.json"
    race_csv_path = args.output_dir / f"stage1_oof_deploy_race_diff_{args.start}_{args.end}.csv"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    race_df.to_csv(race_csv_path, index=False)

    logger.info("stage1_diff_written", json=str(json_path), race_csv=str(race_csv_path))
    print(json.dumps(report, ensure_ascii=False, indent=2))  # noqa: T201


if __name__ == "__main__":
    main()
