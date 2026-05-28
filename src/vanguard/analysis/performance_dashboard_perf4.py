"""P4-OPT Perf-4: 性能ダッシュボード拡張 - モデル性能・条件別・リスク・グラフ."""

from __future__ import annotations

from pathlib import Path
from typing import Any, TypedDict

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

from vanguard.analysis.performance_dashboard_labels import PRODUCTION_OPS_LABEL
from vanguard.models.race import COURSE_NAMES

DEFAULT_OOF_PREDICTION_PATHS: tuple[Path, ...] = (
    Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
    Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
)

MIN_CONDITIONAL_N_BETS = 30
CALIBRATION_BINS = 5

ODDS_BANDS: tuple[tuple[str, float, float | None], ...] = (
    ("〜3.0", 0.0, 3.0),
    ("3.0〜5.0", 3.0, 5.0),
    ("5.0〜10", 5.0, 10.0),
    ("10〜20", 10.0, 20.0),
    ("20+", 20.0, None),
)


class ConditionalSliceRow(TypedDict):
    dimension: str
    bucket: str
    n_bets: int
    roi: float
    hit_rate: float
    sufficient_sample: bool


def _load_oof_predictions(paths: tuple[Path, ...]) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in paths:
        if not path.is_file():
            continue
        frame = pd.read_csv(path, usecols=["pred_proba", "target_win", "target_show", "odds", "popularity"])
        frame["window"] = path.stem.replace("oof_predictions_", "")
        frames.append(frame)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _safe_roc_auc(y_true: pd.Series, y_score: pd.Series) -> float | None:
    if y_true.nunique() < 2:
        return None
    try:
        return float(roc_auc_score(y_true, y_score))
    except ValueError:
        return None


def compute_model_metrics_from_oof(
    *,
    oof_paths: tuple[Path, ...] = DEFAULT_OOF_PREDICTION_PATHS,
    n_calibration_bins: int = CALIBRATION_BINS,
) -> dict[str, Any]:
    """OOF 予測 CSV からモデル性能指標を算出する."""
    oof = _load_oof_predictions(oof_paths)
    if oof.empty:
        return {
            "available": False,
            "reason": "oof_predictions_not_found",
            "windows": [],
        }

    windows: list[dict[str, Any]] = []
    calibration_rows: list[dict[str, Any]] = []

    for window_label, group in oof.groupby("window", observed=True):
        y_win = pd.to_numeric(group["target_win"], errors="coerce").fillna(0).astype(int)
        y_show = pd.to_numeric(group["target_show"], errors="coerce").fillna(0).astype(int)
        proba = pd.to_numeric(group["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)

        win_auc = _safe_roc_auc(y_win, proba)
        show_auc = _safe_roc_auc(y_show, proba)
        ll = float(log_loss(y_win, proba))
        brier = float(brier_score_loss(y_win, proba))

        windows.append(
            {
                "window": str(window_label),
                "n_rows": len(group),
                "win_auc": win_auc,
                "show_auc": show_auc,
                "log_loss": ll,
                "brier_score": brier,
            }
        )

        if y_win.nunique() >= 2 and len(proba) >= n_calibration_bins * 5:
            fraction_pos, mean_pred = calibration_curve(
                y_win,
                proba,
                n_bins=n_calibration_bins,
                strategy="quantile",
            )
            for idx, (actual, predicted) in enumerate(
                zip(fraction_pos, mean_pred, strict=True),
                start=1,
            ):
                calibration_rows.append(
                    {
                        "window": str(window_label),
                        "bin": idx,
                        "mean_pred": float(predicted),
                        "actual_rate": float(actual),
                    }
                )

    combined_y = pd.to_numeric(oof["target_win"], errors="coerce").fillna(0).astype(int)
    combined_p = pd.to_numeric(oof["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    aggregate = {
        "n_rows": len(oof),
        "win_auc": _safe_roc_auc(combined_y, combined_p),
        "show_auc": _safe_roc_auc(
            pd.to_numeric(oof["target_show"], errors="coerce").fillna(0).astype(int),
            combined_p,
        ),
        "log_loss": float(log_loss(combined_y, combined_p)),
        "brier_score": float(brier_score_loss(combined_y, combined_p)),
    }

    return {
        "available": True,
        "reason": "ok",
        "data_kind": "oof_backtest",
        "source_paths": [str(path) for path in oof_paths if path.is_file()],
        "windows": windows,
        "aggregate": aggregate,
        "calibration_bins": calibration_rows,
        "interpretation": _interpret_model_metrics(aggregate=aggregate, windows=windows),
    }


def _interpret_model_metrics(
    *,
    aggregate: dict[str, Any],
    windows: list[dict[str, Any]],
) -> str:
    win_auc = aggregate.get("win_auc")
    if win_auc is None:
        return "OOF データから勝利 AUC を算出できない。"
    if win_auc >= 0.72:
        lead = "OOF 勝利 AUC は人気順ベースライン付近を上回る水準である。"
    elif win_auc >= 0.68:
        lead = "OOF 勝利 AUC は識別性能として許容範囲だが、馬券回収との乖離に注意する。"
    else:
        lead = "OOF 勝利 AUC が低く、上位評価馬の識別精度に改善余地がある。"
    if len(windows) >= 2:
        aucs = [row["win_auc"] for row in windows if row.get("win_auc") is not None]
        if len(aucs) >= 2 and max(aucs) - min(aucs) >= 0.03:
            return f"{lead} 窓間で AUC に差があるため、期間固定の過学習を疑う。"
    return lead


def _assign_odds_band(odds: float) -> str:
    for label, lo, hi in ODDS_BANDS:
        if hi is None and odds >= lo:
            return label
        if hi is not None and lo <= odds < hi:
            return label
    return "その他"


def _slice_metrics(tickets: pd.DataFrame) -> dict[str, float | int]:
    total_bet = int(tickets["bet_amount"].sum()) if "bet_amount" in tickets.columns else 0
    total_return = int(tickets["payout"].sum()) if "payout" in tickets.columns else 0
    n_bets = len(tickets)
    n_hits = int(tickets["is_hit"].sum()) if "is_hit" in tickets.columns else 0
    return {
        "n_bets": n_bets,
        "roi": float(total_return / total_bet) if total_bet > 0 else 0.0,
        "hit_rate": float(n_hits / n_bets) if n_bets > 0 else 0.0,
    }


DISTANCE_BANDS: tuple[tuple[str, int, int | None], ...] = (
    ("1000m台", 1000, 2000),
    ("2000m台", 2000, 3000),
    ("3000m以上", 3000, None),
)


def _build_venue_distance_bucket(*, course_cd: str, distance: int) -> str:
    venue = COURSE_NAMES.get(course_cd, course_cd)
    return f"{venue} {distance}m"


def _resolve_venue_label(course_cd: str) -> str:
    normalized = course_cd.strip()
    if not normalized:
        return "不明"
    return COURSE_NAMES.get(normalized, normalized)


def _assign_distance_band(distance: int) -> str:
    if distance <= 0:
        return "不明"
    for label, lo, hi in DISTANCE_BANDS:
        if hi is None and distance >= lo:
            return label
        if hi is not None and lo <= distance < hi:
            return label
    return "不明"


def _attach_race_context_columns(
    tickets: pd.DataFrame,
    *,
    race_meta: pd.DataFrame | None,
) -> pd.DataFrame:
    if tickets.empty or "race_id" not in tickets.columns:
        return tickets
    work = tickets.copy()
    work["race_id"] = work["race_id"].astype(str)
    if race_meta is not None and not race_meta.empty:
        meta = race_meta.copy()
        meta["race_id"] = meta["race_id"].astype(str)
        meta["distance"] = pd.to_numeric(meta["distance"], errors="coerce")
        merged = work.merge(meta[["race_id", "course_cd", "distance"]], on="race_id", how="left")
    else:
        merged = work
        merged["course_cd"] = merged["race_id"].str.slice(8, 10)
        merged["distance"] = float("nan")

    def _labels(row: pd.Series) -> pd.Series:
        course_cd = str(row.get("course_cd", "")).strip()
        distance = row.get("distance")
        if not course_cd or pd.isna(distance):
            return pd.Series({"_venue": "不明", "_distance_band": "不明", "_venue_distance": "不明"})
        dist_int = int(pd.to_numeric(distance, errors="coerce"))
        if dist_int <= 0:
            return pd.Series({"_venue": "不明", "_distance_band": "不明", "_venue_distance": "不明"})
        return pd.Series(
            {
                "_venue": _resolve_venue_label(course_cd),
                "_distance_band": _assign_distance_band(dist_int),
                "_venue_distance": _build_venue_distance_bucket(course_cd=course_cd, distance=dist_int),
            }
        )

    label_columns = merged.apply(_labels, axis=1)
    return pd.concat([merged, label_columns], axis=1)


def compute_conditional_slices(
    tickets: pd.DataFrame,
    *,
    race_meta: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Forward Ops tickets から条件別成績を算出する."""
    if tickets.empty:
        return {"available": False, "reason": "no_tickets", "rows": []}

    rows: list[ConditionalSliceRow] = []
    work = _attach_race_context_columns(tickets, race_meta=race_meta)

    if "odds_raw" in work.columns:
        work["_odds"] = pd.to_numeric(work["odds_raw"], errors="coerce")
    elif "odds" in work.columns:
        work["_odds"] = pd.to_numeric(work["odds"], errors="coerce")
    else:
        work["_odds"] = float("nan")

    work["_odds_band"] = work["_odds"].apply(
        lambda value: _assign_odds_band(float(value)) if pd.notna(value) and float(value) > 0 else "不明",
    )

    unknown_bucket_columns = frozenset({"_venue", "_distance_band", "_venue_distance"})

    for dimension, column in (
        ("odds_band", "_odds_band"),
        ("zone", "zone"),
        ("bet_type", "bet_type"),
        ("venue", "_venue"),
        ("distance_band", "_distance_band"),
        ("venue_distance", "_venue_distance"),
    ):
        if column not in work.columns:
            continue
        for bucket, group in work.groupby(column, observed=True):
            if column in unknown_bucket_columns and str(bucket) == "不明":
                continue
            metrics = _slice_metrics(group)
            n_bets = int(metrics["n_bets"])
            rows.append(
                ConditionalSliceRow(
                    dimension=dimension,
                    bucket=str(bucket),
                    n_bets=n_bets,
                    roi=float(metrics["roi"]),
                    hit_rate=float(metrics["hit_rate"]),
                    sufficient_sample=n_bets >= MIN_CONDITIONAL_N_BETS,
                )
            )

    return {
        "available": True,
        "reason": "ok",
        "min_n_bets": MIN_CONDITIONAL_N_BETS,
        "rows": rows,
        "interpretation": _interpret_conditional_rows(rows),
    }


def _interpret_conditional_rows(rows: list[ConditionalSliceRow]) -> str:
    eligible = [row for row in rows if row["sufficient_sample"]]
    if not eligible:
        return "条件別サンプルが少ないため、セグメント判断は保留する。"
    best = max(eligible, key=lambda row: row["roi"])
    if best["roi"] >= 1.0:
        return (
            f"{_dimension_label(best['dimension'])}「{best['bucket']}」で相対的に好調である。"
            " ただしサンプル偏りに注意する。"
        )
    return "条件別では突出した好調セグメントはない。全体 shrink 遵守を優先する。"


def _dimension_label(dimension: str) -> str:
    mapping = {
        "odds_band": "オッズ帯",
        "zone": "Zone",
        "bet_type": "券種",
        "venue": "競馬場",
        "distance_band": "距離帯",
        "venue_distance": "競馬場×距離",  # noqa: RUF001
    }
    return mapping.get(dimension, dimension)


def resolve_strong_condition_label(rows: list[ConditionalSliceRow] | list[dict[str, Any]]) -> str | None:
    """Pro 要約用: 生 ROI を出さず強い条件を 1 行で示す."""
    normalized: list[ConditionalSliceRow] = []
    for row in rows:
        if isinstance(row, dict):
            normalized.append(
                ConditionalSliceRow(
                    dimension=str(row["dimension"]),
                    bucket=str(row["bucket"]),
                    n_bets=int(row["n_bets"]),
                    roi=float(row["roi"]),
                    hit_rate=float(row["hit_rate"]),
                    sufficient_sample=bool(row.get("sufficient_sample", False)),
                )
            )
        else:
            normalized.append(row)
    eligible = [row for row in normalized if row["sufficient_sample"]]
    if not eligible:
        return None
    best = max(eligible, key=lambda row: row["roi"])
    if best["roi"] < 0.95:
        return None
    trend = "好調" if best["roi"] >= 1.0 else "相対良好"
    return f"{_dimension_label(best['dimension'])}「{best['bucket']}」で{PRODUCTION_OPS_LABEL}が{trend}"


def compute_risk_summary(tickets: pd.DataFrame) -> dict[str, Any]:
    """連敗・高配当依存などリスク簡易指標."""
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return {"available": False, "reason": "no_tickets"}

    dated = tickets.dropna(subset=["race_date"]).copy()
    if dated.empty:
        return {"available": False, "reason": "no_dated_tickets"}

    daily = dated.groupby("race_date", observed=True)["profit"].sum().sort_index()
    max_losing_streak = _max_losing_streak(daily)

    payout_col = "payout" if "payout" in tickets.columns else None
    high_payout_share = 0.0
    profit_factor: float | None = None
    if payout_col:
        payouts = pd.to_numeric(tickets[payout_col], errors="coerce").fillna(0.0)
        total_return = float(payouts.sum())
        if total_return > 0:
            threshold = float(np.quantile(payouts[payouts > 0], 0.9)) if (payouts > 0).any() else 0.0
            high_payout_share = float(payouts[payouts >= threshold].sum() / total_return) if threshold > 0 else 0.0
        losses = float(pd.to_numeric(tickets["profit"], errors="coerce").fillna(0.0).clip(upper=0).abs().sum())
        gains = float(pd.to_numeric(tickets["profit"], errors="coerce").fillna(0.0).clip(lower=0).sum())
        profit_factor = float(gains / losses) if losses > 0 else None

    interpretation = _interpret_risk(max_losing_streak=max_losing_streak, high_payout_share=high_payout_share)

    return {
        "available": True,
        "reason": "ok",
        "max_losing_streak_days": max_losing_streak,
        "high_payout_share_top_decile": high_payout_share,
        "profit_factor": profit_factor,
        "interpretation": interpretation,
    }


def _max_losing_streak(daily_profit: pd.Series) -> int:
    streak = 0
    max_streak = 0
    for value in daily_profit:
        if float(value) < 0:
            streak += 1
            max_streak = max(max_streak, streak)
        else:
            streak = 0
    return max_streak


def _interpret_risk(*, max_losing_streak: int, high_payout_share: float) -> str:
    parts: list[str] = []
    if max_losing_streak >= 5:
        parts.append(f"日次連敗が {max_losing_streak} 日ある")
    if high_payout_share >= 0.5:
        parts.append("払戻の上位層への依存度が高い")
    if not parts:
        return "リスク指標は目立った偏りがない。"
    return "。".join(parts) + "。shrink と券種上限の遵守を優先する。"


def compute_forward_ops_charts(tickets: pd.DataFrame) -> dict[str, Any]:
    """累積収支・月次収支系列 - Dev グラフ用."""
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return {"available": False, "reason": "no_tickets", "cumulative_equity": [], "monthly_profit": []}

    dated = tickets.dropna(subset=["race_date"]).copy()
    if dated.empty:
        return {"available": False, "reason": "no_dated_tickets", "cumulative_equity": [], "monthly_profit": []}

    daily = dated.groupby("race_date", observed=True)["profit"].sum().sort_index()
    cumulative = daily.cumsum()
    cumulative_equity = [
        {"date": idx.date().isoformat(), "cumulative_profit": int(value)} for idx, value in cumulative.items()
    ]

    dated["month"] = dated["race_date"].dt.to_period("M")
    monthly = dated.groupby("month", observed=True)["profit"].sum()
    monthly_profit = [{"month": str(period), "profit": int(value)} for period, value in monthly.items()]

    return {
        "available": True,
        "reason": "ok",
        "cumulative_equity": cumulative_equity,
        "monthly_profit": monthly_profit,
    }


def build_interpretation_block(
    *,
    model_metrics: dict[str, Any],
    conditional: dict[str, Any],
    risk: dict[str, Any],
) -> dict[str, str]:
    """セクション別解釈コメント."""
    return {
        "model": str(model_metrics.get("interpretation", "")),
        "conditional": str(conditional.get("interpretation", "")),
        "risk": str(risk.get("interpretation", "")),
    }
