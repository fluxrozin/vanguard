"""性能ダッシュボード用 performance_dashboard.json のオフライン生成."""

from __future__ import annotations

import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_course_meta_for_race_ids
from vanguard.analysis.metrics_utils import compute_drawdown
from vanguard.analysis.performance_dashboard_labels import (
    PRESET_BACKTEST_NOTE,
    PRODUCTION_OPS_LABEL,
)
from vanguard.analysis.performance_dashboard_perf4 import (
    build_interpretation_block,
    compute_conditional_slices,
    compute_forward_ops_charts,
    compute_model_metrics_from_oof,
    compute_risk_summary,
    resolve_strong_condition_label,
)
from vanguard.analysis.performance_dashboard_preset_backtest import BACKTEST_PRESET_KEYS
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_ARTIFACT_PATH as DEFAULT_MILP_ARTIFACT_PATH,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    load_preset_backtest_milp_artifact,
    load_preset_backtest_milp_meta,
    run_and_save_preset_backtest_milp,
)
from vanguard.analysis.portfolio_simulator import compute_metrics_by_bet_type
from vanguard.services.pro_mode_stats_filter import exclude_play_from_mvp_weekly_bet_rows

logger = structlog.get_logger()

DEFAULT_MVP_WEEKLY_BASE = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_OUTPUT_PATH = Path("artifacts/monitoring/performance_dashboard.json")

_CANONICAL_WEEK_LABEL = re.compile(r"^\d{4}w\d{2}$")


class BetTypeMetrics(TypedDict):
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi: float


class PresetMetrics(TypedDict, total=False):
    key: str
    label: str
    available: bool
    reason: str
    roi: float
    hit_rate: float
    max_drawdown: float
    monthly_positive_rate: float
    n_bets: int
    n_races: int
    total_bet: int
    total_return: int
    total_profit: int
    forward_ops: PresetMetrics


class RankByRow(TypedDict):
    rank: int
    n_races: int
    win_rate: float


class BaselineRow(TypedDict):
    key: str
    label: str
    win_rate: float
    top3_contains_winner_rate: float
    n_races: int


class PerformanceDashboardDocument(TypedDict, total=False):
    generated_at: str
    data_kind: str
    validation_period: dict[str, Any]
    backtest_conditions: dict[str, Any]
    presets: list[PresetMetrics]
    metrics_by_bet_type: dict[str, BetTypeMetrics]
    rank_by_model: dict[str, Any]
    baseline_comparison: dict[str, Any]
    model_performance: dict[str, Any]
    conditional_analysis: dict[str, Any]
    risk_analysis: dict[str, Any]
    forward_ops_charts: dict[str, Any]
    interpretation: dict[str, str]
    pro_summary: dict[str, Any]
    preset_streak_reference: dict[str, Any]
    layer_c: dict[str, Any]
    audit: dict[str, Any]


VerdictKey = Literal["normal", "above_high", "below_low", "insufficient_data"]
OverallVerdictKey = Literal["continue", "caution", "review", "insufficient_data"]


def _resolve_roi_verdict(*, roi: float, n_bets: int) -> VerdictKey:
    if n_bets < 30:
        return "insufficient_data"
    if roi >= 1.0:
        return "above_high"
    if roi >= 0.85:
        return "normal"
    return "below_low"


def _resolve_model_verdict(
    *,
    baseline_rows: list[BaselineRow],
) -> VerdictKey:
    model_row = next((row for row in baseline_rows if row["key"] == "model_rank1"), None)
    pop_row = next((row for row in baseline_rows if row["key"] == "popularity_rank1"), None)
    if model_row is None or pop_row is None or model_row["n_races"] < 30:
        return "insufficient_data"
    delta = model_row["win_rate"] - pop_row["win_rate"]
    if delta >= 0.02:
        return "above_high"
    if delta <= -0.02:
        return "below_low"
    return "normal"


def _resolve_drawdown_verdict(*, max_drawdown: float, n_bets: int) -> VerdictKey:
    if n_bets < 30:
        return "insufficient_data"
    if max_drawdown >= -0.15:
        return "normal"
    if max_drawdown >= -0.30:
        return "below_low"
    return "below_low"


def _resolve_overall_verdict(
    *,
    roi_verdict: VerdictKey,
    model_verdict: VerdictKey,
    drawdown_verdict: VerdictKey,
) -> OverallVerdictKey:
    if (
        roi_verdict == "insufficient_data"
        or model_verdict == "insufficient_data"
        or drawdown_verdict == "insufficient_data"
    ):
        return "insufficient_data"
    if roi_verdict == "below_low" or drawdown_verdict == "below_low":
        return "caution"
    if model_verdict == "below_low":
        return "review"
    return "continue"


def _build_recommendation_comment(
    *,
    overall_verdict: OverallVerdictKey,
    roi_verdict: VerdictKey,
    model_verdict: VerdictKey,
) -> str:
    if overall_verdict == "insufficient_data":
        return f"{PRODUCTION_OPS_LABEL}が少ないため、性能判定は保留する。"
    if overall_verdict == "caution":
        return "回収またはドローダウンが想定を下回っている。shrink フェーズの遵守を優先する。"
    if overall_verdict == "review":
        return "モデル1位の勝率が人気1位を下回る。設定変更より観察を優先する。"
    if roi_verdict == "above_high" and model_verdict == "above_high":
        return f"{PRODUCTION_OPS_LABEL}を継続する。短期的な好調は設定緩和の根拠にしない。"
    return f"{PRODUCTION_OPS_LABEL}を継続する。4 プリセット比較はバックテスト artifact を参照する。"


def _default_pending_presets() -> list[PresetMetrics]:
    return [
        {
            "key": key,
            "label": label,
            "available": False,
            "reason": "backtest_artifact_pending",
        }
        for key, label in BACKTEST_PRESET_KEYS
    ]


def _resolve_backtest_presets(
    *,
    run_preset_backtest_milp: bool = False,
    milp_artifact_path: Path = DEFAULT_MILP_ARTIFACT_PATH,
) -> tuple[list[PresetMetrics], dict[str, Any] | None]:
    """プリセット BT 行を MILP artifact または pending から解決する."""
    milp_meta: dict[str, Any] | None = None

    if run_preset_backtest_milp:
        try:
            run_and_save_preset_backtest_milp(output_path=milp_artifact_path)
            milp_meta = load_preset_backtest_milp_meta(artifact_path=milp_artifact_path)
        except Exception:
            logger.warning("preset MILP backtest 実行に失敗", exc_info=True)

    milp_presets = load_preset_backtest_milp_artifact(artifact_path=milp_artifact_path)
    if milp_presets is not None:
        milp_meta = milp_meta or load_preset_backtest_milp_meta(artifact_path=milp_artifact_path)
        return cast(list[PresetMetrics], milp_presets), {
            "note": PRESET_BACKTEST_NOTE,
            "preset_backtest": milp_meta,
        }

    return _default_pending_presets(), None


def _build_backtest_conditions_extra(
    backtest_meta: dict[str, Any] | None,
) -> dict[str, Any]:
    """backtest_conditions に載せる preset BT メタを組み立てる."""
    if backtest_meta is None:
        return {
            "note": "4 プリセット比較はバックテスト artifact 整備後に拡張する",
        }
    extra: dict[str, Any] = {"note": PRESET_BACKTEST_NOTE}
    milp_meta = backtest_meta.get("preset_backtest")
    if isinstance(milp_meta, dict):
        extra["preset_backtest"] = {
            key: value for key, value in milp_meta.items() if key not in {"note", "approach_version"}
        }
    return extra


def _load_race_meta_for_tickets(tickets: pd.DataFrame) -> pd.DataFrame | None:
    if tickets.empty or "race_id" not in tickets.columns:
        return None
    race_ids = tickets["race_id"].dropna().astype(str).unique().tolist()
    if not race_ids:
        return None
    try:
        meta = load_race_course_meta_for_race_ids(race_ids)
    except Exception:
        logger.warning("race course meta のロードに失敗", exc_info=True)
        return None
    return meta if not meta.empty else None


def _build_preset_streak_reference(backtest_presets: list[PresetMetrics]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for preset in backtest_presets:
        if preset.get("key") == "production" or not preset.get("available"):
            continue
        rows.append(
            {
                "key": preset["key"],
                "label": preset["label"],
                "max_losing_streak_bets": preset.get("max_losing_streak_bets"),
                "max_losing_streak_races": preset.get("max_losing_streak_races"),
                "longest_slump_days": preset.get("longest_slump_days"),
                "n_bets": preset.get("n_bets"),
                "n_races": preset.get("n_races"),
            }
        )
    if not rows:
        return {
            "available": False,
            "reason": "preset_backtest_not_found",
            "note": "MILP バックテスト artifact 整備後に過去検証の連敗指標を表示する",
            "rows": [],
        }
    return {
        "available": True,
        "reason": "ok",
        "note": "UI-19 正式表示: single_race MILP フル BT から算出した戦術プリセット別連敗指標",
        "rows": rows,
    }


def _attach_forward_ops_to_standard_preset(
    backtest_presets: list[PresetMetrics],
    production_preset: PresetMetrics,
) -> list[PresetMetrics]:
    """4 プリセット比較表の標準行 2 行目に本番運用 (Forward Ops) を載せる."""
    merged: list[PresetMetrics] = []
    for preset in backtest_presets:
        if preset.get("key") == "standard":
            merged.append(
                cast(PresetMetrics, {**preset, "forward_ops": production_preset}),
            )
        else:
            merged.append(preset)
    return merged


def _resolve_recommended_preset_label(backtest_presets: list[PresetMetrics]) -> str | None:
    candidates = [
        preset for preset in backtest_presets if preset.get("available") is True and int(preset.get("n_bets", 0)) >= 30
    ]
    if not candidates:
        return None
    best = max(candidates, key=lambda row: float(row.get("roi", 0.0)))
    label = best.get("label")
    return str(label) if isinstance(label, str) else None


def _build_pro_summary(
    *,
    production_preset: PresetMetrics,
    baseline_rows: list[BaselineRow],
    strong_condition_label: str | None = None,
) -> dict[str, Any]:
    if production_preset.get("available") is not True:
        return {
            "available": False,
            "reason": "portfolio_bets_not_found",
            "roi_verdict": "insufficient_data",
            "model_verdict": "insufficient_data",
            "drawdown_verdict": "insufficient_data",
            "overall_verdict": "insufficient_data",
            "recommended_preset_label": PRODUCTION_OPS_LABEL,
            "recommendation_comment": f"{PRODUCTION_OPS_LABEL}がないため、性能判定は保留する。",
            "strong_condition_label": None,
        }

    n_bets = int(production_preset.get("n_bets", 0))
    roi = float(production_preset.get("roi", 0.0))
    max_drawdown = float(production_preset.get("max_drawdown", 0.0))
    roi_verdict = _resolve_roi_verdict(roi=roi, n_bets=n_bets)
    model_verdict = _resolve_model_verdict(baseline_rows=baseline_rows)
    drawdown_verdict = _resolve_drawdown_verdict(max_drawdown=max_drawdown, n_bets=n_bets)
    overall_verdict = _resolve_overall_verdict(
        roi_verdict=roi_verdict,
        model_verdict=model_verdict,
        drawdown_verdict=drawdown_verdict,
    )

    return {
        "available": True,
        "reason": "ok",
        "roi_verdict": roi_verdict,
        "model_verdict": model_verdict,
        "drawdown_verdict": drawdown_verdict,
        "overall_verdict": overall_verdict,
        "recommended_preset_label": PRODUCTION_OPS_LABEL,
        "recommendation_comment": _build_recommendation_comment(
            overall_verdict=overall_verdict,
            roi_verdict=roi_verdict,
            model_verdict=model_verdict,
        ),
        "strong_condition_label": strong_condition_label,
    }


def _as_record(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(k): v for k, v in value.items()}
    return {}


def _resolve_portfolio_bets_path(*, entry: dict[str, Any], mvp_weekly_base: Path) -> Path | None:
    week_label = entry.get("week_label")
    candidates: list[str] = []
    pnl = _as_record(entry.get("realized_pnl_decomposition"))
    if pnl.get("portfolio_bets_path"):
        candidates.append(str(pnl["portfolio_bets_path"]))
    no_bet = _as_record(entry.get("no_bet_monitoring"))
    grade = _as_record(no_bet.get("grade_special_monitoring"))
    if grade.get("portfolio_bets_path"):
        candidates.append(str(grade["portfolio_bets_path"]))
    if isinstance(week_label, str) and week_label:
        candidates.append(str(mvp_weekly_base / f"{week_label}_portfolio_bets.csv"))

    for raw in candidates:
        path = Path(raw)
        if path.exists():
            return path
    return None


def _resolve_predictions_path(*, entry: dict[str, Any], mvp_weekly_base: Path) -> Path | None:
    traceability = _as_record(entry.get("traceability"))
    data_range = _as_record(traceability.get("data_range"))
    candidates: list[str] = []
    if data_range.get("predictions_path"):
        candidates.append(str(data_range["predictions_path"]))
    week_label = entry.get("week_label")
    if isinstance(week_label, str) and week_label:
        candidates.append(str(mvp_weekly_base / f"{week_label}_predictions_meta_week.csv"))

    for raw in candidates:
        path = Path(raw)
        if path.exists():
            return path
    return None


def _load_portfolio_bets_csv(path: Path) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})
    filtered = exclude_play_from_mvp_weekly_bet_rows(rows)
    if not filtered:
        return pd.DataFrame()
    frame = pd.DataFrame(filtered)
    for column in ("bet_amount", "payout", "profit", "is_hit", "race_date"):
        if column in frame.columns:
            if column == "is_hit":
                frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0).astype(int)
            elif column == "race_date":
                frame[column] = pd.to_datetime(frame[column], errors="coerce")
            else:
                frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)
    return frame


def is_canonical_cg1_week_label(week_label: str) -> bool:
    """CG1 集計対象の正規 ISO 週ラベルか (`2026w10` 形式。`-fast-r3` 等の variant は除外)."""
    return bool(_CANONICAL_WEEK_LABEL.fullmatch(week_label))


def _build_layer_c_block(*, mvp_weekly_base: Path) -> dict[str, Any]:
    from vanguard.analysis.performance_dashboard_layer_c import build_layer_c_artifact

    return cast(dict[str, Any], build_layer_c_artifact(mvp_weekly_base=mvp_weekly_base))


def refresh_performance_dashboard_json(
    *,
    mvp_weekly_base: Path = DEFAULT_MVP_WEEKLY_BASE,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> PerformanceDashboardDocument | None:
    """週次パイプライン完了後に performance_dashboard.json を再生成する."""
    try:
        return build_performance_dashboard(mvp_weekly_base=mvp_weekly_base, output_path=output_path)
    except Exception:
        logger.warning("performance_dashboard 再生成に失敗", exc_info=True)
        return None


def _collect_cg1_entries(progress: dict[str, Any]) -> list[dict[str, Any]]:
    entries_raw = progress.get("entries", [])
    if not isinstance(entries_raw, list):
        return []
    return [_as_record(entry) for entry in entries_raw if bool(entry.get("count_for_cg1", False))]


def _compute_monthly_positive_rate(tickets: pd.DataFrame) -> float:
    if tickets.empty or "race_date" not in tickets.columns or "profit" not in tickets.columns:
        return 0.0
    dated = tickets.dropna(subset=["race_date"]).copy()
    if dated.empty:
        return 0.0
    dated["month"] = dated["race_date"].dt.to_period("M")
    monthly = dated.groupby("month", observed=True)["profit"].sum()
    if monthly.empty:
        return 0.0
    positive = int((monthly > 0).sum())
    return float(positive / len(monthly))


def _compute_ticket_summary(tickets: pd.DataFrame) -> dict[str, float | int]:
    if tickets.empty:
        return {
            "n_bets": 0,
            "n_races": 0,
            "total_bet": 0,
            "total_return": 0,
            "total_profit": 0,
            "roi": 0.0,
            "hit_rate": 0.0,
            "max_drawdown": 0.0,
            "monthly_positive_rate": 0.0,
        }

    total_bet = int(tickets["bet_amount"].sum()) if "bet_amount" in tickets.columns else 0
    total_return = int(tickets["payout"].sum()) if "payout" in tickets.columns else 0
    total_profit = total_return - total_bet
    n_bets = len(tickets)
    n_hits = int(tickets["is_hit"].sum()) if "is_hit" in tickets.columns else 0
    hit_rate = float(n_hits / n_bets) if n_bets > 0 else 0.0
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    n_races = int(tickets["race_id"].nunique()) if "race_id" in tickets.columns else 0

    max_drawdown = 0.0
    if "race_date" in tickets.columns and "profit" in tickets.columns:
        daily = tickets.groupby("race_date", observed=True)["profit"].sum().sort_index()
        max_drawdown = compute_drawdown(daily, initial_capital=100_000.0)

    return {
        "n_bets": n_bets,
        "n_races": n_races,
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_profit,
        "roi": roi,
        "hit_rate": hit_rate,
        "max_drawdown": max_drawdown,
        "monthly_positive_rate": _compute_monthly_positive_rate(tickets),
    }


def _load_predictions_csv(path: Path) -> pd.DataFrame:
    usecols = ["race_id", "pred_rank", "odds_rank", "target_win"]
    try:
        frame = pd.read_csv(path, usecols=usecols)
    except ValueError:
        frame = pd.read_csv(path)
        missing = [column for column in usecols if column not in frame.columns]
        if missing:
            logger.warning("predictions_missing_columns", path=str(path), missing=missing)
            return pd.DataFrame()
    frame["pred_rank"] = pd.to_numeric(frame["pred_rank"], errors="coerce")
    frame["odds_rank"] = pd.to_numeric(frame["odds_rank"], errors="coerce")
    frame["target_win"] = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    if "horse_number" in frame.columns:
        return frame.dropna(subset=["race_id", "pred_rank"]).drop_duplicates(
            subset=["race_id", "horse_number"],
            keep="last",
        )
    return frame.dropna(subset=["race_id", "pred_rank"])


def _compute_rank_by_rows(predictions: pd.DataFrame, *, max_rank: int = 5) -> list[RankByRow]:
    if predictions.empty:
        return []
    rows: list[RankByRow] = []
    grouped = predictions.groupby("race_id", observed=True)
    for rank in range(1, max_rank + 1):
        wins = 0
        races = 0
        for _, group in grouped:
            matched = group[group["pred_rank"] == rank]
            if matched.empty:
                continue
            races += 1
            if int(matched.iloc[0]["target_win"]) == 1:
                wins += 1
        rows.append(
            {
                "rank": rank,
                "n_races": races,
                "win_rate": float(wins / races) if races > 0 else 0.0,
            }
        )
    return rows


def _compute_baseline_rows(predictions: pd.DataFrame) -> list[BaselineRow]:
    if predictions.empty:
        return []

    grouped = list(predictions.groupby("race_id", observed=True))
    n_races = len(grouped)
    if n_races == 0:
        return []

    def _rate(selector: str) -> tuple[float, float]:
        wins = 0
        top3 = 0
        for _, group in grouped:
            if selector == "model":
                pick = group.loc[group["pred_rank"].idxmin()]
            elif selector == "popularity":
                pick = group.loc[group["odds_rank"].idxmin()]
            else:
                pick = group.sample(n=1, random_state=0).iloc[0]
            if int(pick["target_win"]) == 1:
                wins += 1
            winner = group[group["target_win"] == 1]
            if not winner.empty:
                if selector == "model":
                    if (winner["pred_rank"] <= 3).any():
                        top3 += 1
                elif selector == "popularity":
                    if (winner["odds_rank"] <= 3).any():
                        top3 += 1
                else:
                    top3 += 1 if int(pick["target_win"]) == 1 else 0
        return float(wins / n_races), float(top3 / n_races)

    model_win, model_top3 = _rate("model")
    pop_win, pop_top3 = _rate("popularity")
    odds_win, odds_top3 = _rate("popularity")

    return [
        {
            "key": "model_rank1",
            "label": "モデル1位",
            "win_rate": model_win,
            "top3_contains_winner_rate": model_top3,
            "n_races": n_races,
        },
        {
            "key": "popularity_rank1",
            "label": "人気1位",
            "win_rate": pop_win,
            "top3_contains_winner_rate": pop_top3,
            "n_races": n_races,
        },
        {
            "key": "odds_rank1",
            "label": "オッズ1位(低オッズ)",
            "win_rate": odds_win,
            "top3_contains_winner_rate": odds_top3,
            "n_races": n_races,
        },
    ]


def _build_validation_period(
    *,
    tickets: pd.DataFrame,
    predictions: pd.DataFrame,
    week_labels: list[str],
) -> dict[str, Any]:
    start: str | None = None
    end: str | None = None
    if not tickets.empty and "race_date" in tickets.columns:
        dated = tickets["race_date"].dropna()
        if not dated.empty:
            start = dated.min().date().isoformat()
            end = dated.max().date().isoformat()
    elif not predictions.empty:
        # predictions CSV には race_date が無い週があるため week_labels のみフォールバック
        pass

    n_races = int(tickets["race_id"].nunique()) if not tickets.empty and "race_id" in tickets.columns else 0
    if n_races == 0 and not predictions.empty:
        n_races = int(predictions["race_id"].nunique())

    return {
        "start": start,
        "end": end,
        "n_weeks": len(week_labels),
        "week_labels": week_labels,
        "n_races": n_races,
        "n_bets": len(tickets),
    }


def build_performance_dashboard(
    *,
    mvp_weekly_base: Path = DEFAULT_MVP_WEEKLY_BASE,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    run_preset_backtest_milp: bool = False,
    preset_backtest_milp_artifact_path: Path = DEFAULT_MILP_ARTIFACT_PATH,
) -> PerformanceDashboardDocument:
    """mvp_weekly から performance_dashboard.json を生成する."""
    progress_path = mvp_weekly_base / "progress.json"
    if not progress_path.exists():
        msg = f"progress.json が見つからない: {progress_path}"
        raise FileNotFoundError(msg)

    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    cg1_entries = _collect_cg1_entries(progress)
    skipped_variant_weeks: list[str] = []

    portfolio_paths: list[Path] = []
    predictions_paths: list[Path] = []
    week_labels: list[str] = []

    ticket_frames: list[pd.DataFrame] = []
    prediction_frames: list[pd.DataFrame] = []

    for entry in cg1_entries:
        week_label = entry.get("week_label")
        if isinstance(week_label, str) and week_label:
            if not is_canonical_cg1_week_label(week_label):
                skipped_variant_weeks.append(week_label)
                continue
            week_labels.append(week_label)

        portfolio_path = _resolve_portfolio_bets_path(entry=entry, mvp_weekly_base=mvp_weekly_base)
        if portfolio_path is not None and portfolio_path not in portfolio_paths:
            portfolio_paths.append(portfolio_path)
            frame = _load_portfolio_bets_csv(portfolio_path)
            if not frame.empty:
                ticket_frames.append(frame)

        predictions_path = _resolve_predictions_path(entry=entry, mvp_weekly_base=mvp_weekly_base)
        if predictions_path is not None and predictions_path not in predictions_paths:
            predictions_paths.append(predictions_path)
            frame = _load_predictions_csv(predictions_path)
            if not frame.empty:
                prediction_frames.append(frame)

    tickets = pd.concat(ticket_frames, ignore_index=True) if ticket_frames else pd.DataFrame()
    predictions = pd.concat(prediction_frames, ignore_index=True) if prediction_frames else pd.DataFrame()
    if not predictions.empty and "horse_number" in predictions.columns:
        predictions = predictions.drop_duplicates(subset=["race_id", "horse_number"], keep="last")

    ticket_summary = _compute_ticket_summary(tickets)
    metrics_raw = compute_metrics_by_bet_type(tickets)
    metrics_by_bet_type: dict[str, BetTypeMetrics] = {
        bet_type: {
            "n_bets": int(values.get("n_bets", 0)),
            "n_hits": int(values.get("n_hits", 0)),
            "hit_rate": float(values.get("hit_rate", 0.0)),
            "total_bet": int(values.get("total_bet", 0)),
            "total_return": int(values.get("total_return", 0)),
            "total_profit": int(values.get("total_profit", 0)),
            "roi": float(values.get("roi", 0.0)),
        }
        for bet_type, values in metrics_raw.items()
    }

    production_preset: PresetMetrics = {
        "key": "production",
        "label": PRODUCTION_OPS_LABEL,
        "available": ticket_summary["n_bets"] > 0,
        "roi": float(ticket_summary["roi"]),
        "hit_rate": float(ticket_summary["hit_rate"]),
        "max_drawdown": float(ticket_summary["max_drawdown"]),
        "monthly_positive_rate": float(ticket_summary["monthly_positive_rate"]),
        "n_bets": int(ticket_summary["n_bets"]),
        "n_races": int(ticket_summary["n_races"]),
        "total_bet": int(ticket_summary["total_bet"]),
        "total_return": int(ticket_summary["total_return"]),
        "total_profit": int(ticket_summary["total_profit"]),
    }
    if production_preset["available"] is False:
        production_preset["reason"] = "portfolio_bets_not_found"

    backtest_presets, backtest_meta = _resolve_backtest_presets(
        run_preset_backtest_milp=run_preset_backtest_milp,
        milp_artifact_path=preset_backtest_milp_artifact_path,
    )

    rank_rows = _compute_rank_by_rows(predictions)
    baseline_rows = _compute_baseline_rows(predictions)

    model_performance = compute_model_metrics_from_oof()
    race_meta = _load_race_meta_for_tickets(tickets)
    conditional_analysis = compute_conditional_slices(tickets, race_meta=race_meta)
    risk_analysis = compute_risk_summary(tickets)
    forward_ops_charts = compute_forward_ops_charts(tickets)
    conditional_rows_raw = conditional_analysis.get("rows", [])
    strong_label = (
        resolve_strong_condition_label(conditional_rows_raw) if isinstance(conditional_rows_raw, list) else None
    )

    recommended_backtest_label = _resolve_recommended_preset_label(backtest_presets)
    pro_summary = _build_pro_summary(
        production_preset=production_preset,
        baseline_rows=baseline_rows,
        strong_condition_label=strong_label,
    )
    if recommended_backtest_label and pro_summary.get("available"):
        pro_summary["recommended_preset_label"] = recommended_backtest_label
        if pro_summary.get("overall_verdict") == "continue":
            pro_summary["recommendation_comment"] = (
                f"バックテストでは「{recommended_backtest_label}」のバランスが相対的に良好である。"
                f"{PRODUCTION_OPS_LABEL}の設定変更は四半期合議でのみ行う。"
            )
    interpretation = build_interpretation_block(
        model_metrics=model_performance,
        conditional=conditional_analysis,
        risk=risk_analysis,
    )

    document: PerformanceDashboardDocument = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "data_kind": "forward_ops",
        "validation_period": _build_validation_period(
            tickets=tickets,
            predictions=predictions,
            week_labels=week_labels,
        ),
        "backtest_conditions": {
            "available": True,
            "source": "mvp_weekly",
            "description": f"CG1 対象週の portfolio_bets / predictions を横断集計した{PRODUCTION_OPS_LABEL}サマリ",
            "filters": {"count_for_cg1": True, "canonical_week_label_only": True},
            **_build_backtest_conditions_extra(backtest_meta),
        },
        "presets": _attach_forward_ops_to_standard_preset(backtest_presets, production_preset),
        "metrics_by_bet_type": metrics_by_bet_type,
        "rank_by_model": {
            "available": bool(rank_rows),
            "reason": "ok" if rank_rows else "predictions_not_found",
            "rows": rank_rows,
        },
        "baseline_comparison": {
            "available": bool(baseline_rows),
            "reason": "ok" if baseline_rows else "predictions_not_found",
            "rows": baseline_rows,
        },
        "model_performance": model_performance,
        "conditional_analysis": conditional_analysis,
        "risk_analysis": risk_analysis,
        "forward_ops_charts": forward_ops_charts,
        "interpretation": interpretation,
        "pro_summary": pro_summary,
        "preset_streak_reference": _build_preset_streak_reference(backtest_presets),
        "layer_c": _build_layer_c_block(mvp_weekly_base=mvp_weekly_base),
        "audit": {
            "source_progress_path": str(progress_path),
            "portfolio_bets_paths": [str(path) for path in portfolio_paths],
            "predictions_paths": [str(path) for path in predictions_paths],
            "n_portfolio_files_loaded": len(ticket_frames),
            "n_predictions_files_loaded": len(prediction_frames),
            "skipped_variant_week_labels": skipped_variant_weeks,
        },
    }

    if skipped_variant_weeks:
        logger.info(
            "CG1 集計から実験 variant 週を除外",
            skipped=skipped_variant_weeks,
            n_skipped=len(skipped_variant_weeks),
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "performance_dashboard_built",
        output_path=str(output_path),
        n_bets=ticket_summary["n_bets"],
        n_races=ticket_summary["n_races"],
    )
    return document
