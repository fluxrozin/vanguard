"""MVP週次監査サマリを集計・保存する."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
from datetime import UTC, date, datetime
from itertools import islice
from pathlib import Path


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MVP週次監査サマリを集計する")
    parser.add_argument("--week-label", required=True, help="週識別子 (例: 2026W11 / week2_rehearsal)")
    parser.add_argument("--run-meta-path", required=True, help="meta_model_runner の run_meta.json")
    parser.add_argument("--correction-summary-path", required=True, help="correction_factor の summary.json")
    parser.add_argument(
        "--predictions-path",
        default=None,
        help="週次評価対象の predictions CSV を明示指定する (未指定時は correction/run_meta から自動解決)",
    )
    parser.add_argument(
        "--cf-ref",
        type=float,
        default=1.0,
        help="補正係数の基準値 (週次運用では T-30 が全レースで取得可能なため 1.0 を標準とする)",
    )
    parser.add_argument("--warn-bet-size-scale", type=float, default=0.5, help="cf_drift_status=warn 時の推奨縮小率")
    parser.add_argument("--stop-bet-size-scale", type=float, default=0.0, help="cf_drift_status=stop 時の推奨縮小率")
    parser.add_argument(
        "--count-for-cg1",
        action="store_true",
        help="指定時のみ CG-1 の累積件数へ加算する (未指定は加算しない)",
    )
    parser.add_argument(
        "--output-dir",
        default="artifacts/monitoring/mvp_weekly",
        help="週次サマリ出力先ディレクトリ",
    )
    parser.add_argument(
        "--progress-path",
        default="artifacts/monitoring/mvp_weekly/progress.json",
        help="累積進捗ファイルパス",
    )
    parser.add_argument(
        "--metrics-by-bet-type-path",
        default=None,
        help="券種別メトリクス JSON パス (portfolio_simulator から生成)",
    )
    return parser.parse_args()


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _as_str_object_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    return {str(k): v for k, v in value.items()}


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


def _drift_status(drift_rate: float) -> str:
    if drift_rate >= 0.12:
        return "stop"
    if drift_rate >= 0.08:
        return "warn"
    return "ok"


def _infer_target_week_range(week_label: str) -> dict[str, str] | None:
    """week_label から ISO 週レンジを推定する.

    `2026w10`, `2026W10`, `2026w10_week1` のような形式に対応する。
    推定できない場合は None を返す。
    """
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if match is None:
        return None

    iso_year = int(match.group("year"))
    iso_week = int(match.group("week"))
    start = date.fromisocalendar(iso_year, iso_week, 1)
    end = date.fromisocalendar(iso_year, iso_week, 7)
    return {
        "iso_year": str(iso_year),
        "iso_week": f"{iso_week:02d}",
        "week_start": start.isoformat(),
        "week_end": end.isoformat(),
    }


def _extract_predictions_path(
    *,
    run_meta: dict,
    correction_summary: dict,
    run_meta_path: Path,
    predictions_path_override: Path | None,
) -> Path | None:
    if predictions_path_override is not None:
        return predictions_path_override

    correction_predictions_path = correction_summary.get("predictions_path")
    if isinstance(correction_predictions_path, str) and correction_predictions_path:
        return Path(correction_predictions_path)

    predictions_path = run_meta.get("predictions_path")
    if isinstance(predictions_path, str) and predictions_path:
        return Path(predictions_path)

    fallback = run_meta_path.parent / "predictions_meta.csv"
    if fallback.exists():
        return fallback
    return None


def _scan_race_date_range(predictions_path: Path) -> dict[str, object] | None:
    """predictions_meta.csv の race_date 範囲を返す."""
    if not predictions_path.exists():
        return None

    min_date: date | None = None
    max_date: date | None = None
    unique_dates: set[date] = set()
    row_count = 0
    parsed_count = 0

    with predictions_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            raw_race_date = str(row.get("race_date", "")).strip()
            if not raw_race_date:
                continue
            # yyyy-mm-dd / yyyy-mm-ddTHH:MM:SS の両方に対応
            raw_day = raw_race_date[:10]
            try:
                race_day = date.fromisoformat(raw_day)
            except ValueError:
                continue
            parsed_count += 1
            unique_dates.add(race_day)
            if min_date is None or race_day < min_date:
                min_date = race_day
            if max_date is None or race_day > max_date:
                max_date = race_day

    if min_date is None or max_date is None:
        return {
            "predictions_path": str(predictions_path),
            "row_count": row_count,
            "parsed_race_date_rows": 0,
            "unique_race_dates": 0,
            "data_range_start": None,
            "data_range_end": None,
            "latest_race_dates_sample": [],
        }

    latest_days = sorted(unique_dates, reverse=True)
    latest_sample = [d.isoformat() for d in islice(latest_days, 7)]
    return {
        "predictions_path": str(predictions_path),
        "row_count": row_count,
        "parsed_race_date_rows": parsed_count,
        "unique_race_dates": len(unique_dates),
        "data_range_start": min_date.isoformat(),
        "data_range_end": max_date.isoformat(),
        "latest_race_dates_sample": latest_sample,
    }


def _build_traceability(
    *,
    week_label: str,
    run_meta: dict,
    correction_summary: dict,
    run_meta_path: Path,
    predictions_path_override: Path | None,
) -> dict[str, object]:
    inferred_week = _infer_target_week_range(week_label)
    predictions_path = _extract_predictions_path(
        run_meta=run_meta,
        correction_summary=correction_summary,
        run_meta_path=run_meta_path,
        predictions_path_override=predictions_path_override,
    )
    data_range = _scan_race_date_range(predictions_path) if predictions_path is not None else None

    aligned = None
    if inferred_week is not None and data_range is not None and data_range.get("data_range_end") is not None:
        week_start = date.fromisoformat(str(inferred_week["week_start"]))
        week_end = date.fromisoformat(str(inferred_week["week_end"]))
        data_end = date.fromisoformat(str(data_range["data_range_end"]))
        aligned = week_start <= data_end <= week_end

    return {
        "target_week": inferred_week,
        "data_range": data_range,
        "latest_race_date_in_target_week": aligned,
    }


def _is_cg1_count_eligible(weekly_summary: dict[str, object]) -> tuple[bool, str]:
    """CG-1 累積件数へ加算してよいかを判定する."""
    if not bool(weekly_summary.get("count_for_cg1", False)):
        return False, "count_for_cg1_false"

    traceability = _as_str_object_dict(weekly_summary.get("traceability"))
    if not traceability:
        return False, "traceability_unavailable"

    aligned = traceability.get("latest_race_date_in_target_week")
    if aligned is True:
        return True, "ok"
    if aligned is False:
        return False, "target_week_data_mismatch"
    return False, "target_week_unresolved"


def _build_operation_recommendation(
    *,
    drift_status: str,
    warn_bet_size_scale: float,
    stop_bet_size_scale: float,
) -> dict[str, object]:
    if drift_status == "stop":
        return {
            "action": "stop",
            "recommended_bet_size_scale": float(stop_bet_size_scale),
            "reason": "cf_drift_status_stop",
        }
    if drift_status == "warn":
        return {
            "action": "shrink",
            "recommended_bet_size_scale": float(warn_bet_size_scale),
            "reason": "cf_drift_status_warn",
        }
    return {
        "action": "continue",
        "recommended_bet_size_scale": 1.0,
        "reason": "cf_drift_status_ok",
    }


def _extract_weekly_metrics(
    *,
    run_meta: dict,
    correction_summary: dict,
    cf_ref: float,
) -> tuple[int, float, float, str]:
    """週次メトリクスを抽出する.

    優先順位:
    1) correction_summary.metrics_t30
    2) correction_summary.roi_t30_overlap + run_meta の n_bets/max_drawdown
    3) run_meta の best_scenario
    """
    best = _as_str_object_dict(run_meta.get("best_scenario", {}))
    n_bets = _to_int(best.get("n_bets", 0))
    max_drawdown = _to_float(best.get("max_drawdown", 0.0))
    roi_proxy_corrected = _to_float(run_meta.get("best_roi_proxy_corrected", 0.0))
    source = "run_meta.best_scenario"

    metrics_t30 = _as_str_object_dict(correction_summary.get("metrics_t30"))
    if metrics_t30:
        if "n_bets" in metrics_t30:
            n_bets = _to_int(metrics_t30["n_bets"])
        if "max_drawdown" in metrics_t30:
            max_drawdown = _to_float(metrics_t30["max_drawdown"])
        if "roi" in metrics_t30:
            roi_proxy_corrected = _to_float(metrics_t30["roi"]) * float(cf_ref)
            source = "correction_summary.metrics_t30"
            return n_bets, roi_proxy_corrected, max_drawdown, source

    if "roi_t30_overlap" in correction_summary:
        roi_proxy_corrected = _to_float(correction_summary["roi_t30_overlap"]) * float(cf_ref)
        source = "correction_summary.roi_t30_overlap"

    return n_bets, roi_proxy_corrected, max_drawdown, source


REAL_CONFIRMED_RATIO_WARN_THRESHOLD = 0.8
NO_BET_WARN_RATE_THRESHOLD = 0.90
NO_BET_WARN_STREAK_WEEKS = 3
NO_BET_STOP_RATE_THRESHOLD = 0.95
NO_BET_STOP_STREAK_WEEKS = 2
NO_BET_WARN_CONSECUTIVE_RACES = 12
NO_BET_BET_TYPES = ("win", "show", "wide")
ROLLBACK_CONSECUTIVE_WEEKS = 2
ROLLBACK_ROI_THRESHOLD = 1.0


def _extract_slippage_band_monitoring(correction_summary: dict) -> dict[str, object] | None:
    rows = correction_summary.get("slippage_band_audit")
    if not isinstance(rows, list) or not rows:
        return None

    valid_rows: list[dict[str, object]] = [r for r in rows if isinstance(r, dict)]
    if not valid_rows:
        return None

    impacts: list[tuple[str, float]] = []
    n_bets_total = 0
    weighted_real_confirmed_sum = 0.0
    for row in valid_rows:
        band = str(row.get("band", "unknown"))
        impact = _to_float(row.get("slippage_impact_band", 0.0))
        row_bets = _to_int(row.get("n_bets", 0))
        n_bets_total += row_bets
        impacts.append((band, impact))
        real_ratio = _to_float(row.get("real_confirmed_ratio", 0.0))
        weighted_real_confirmed_sum += real_ratio * row_bets

    worst_band, worst_impact = min(impacts, key=lambda x: x[1])
    overall_real_confirmed_ratio = weighted_real_confirmed_sum / n_bets_total if n_bets_total > 0 else 0.0
    ratio_warn = overall_real_confirmed_ratio < REAL_CONFIRMED_RATIO_WARN_THRESHOLD and n_bets_total > 0
    return {
        "bands": valid_rows,
        "n_bets_total": int(n_bets_total),
        "worst_band": worst_band,
        "worst_slippage_impact_band": float(worst_impact),
        "overall_real_confirmed_ratio": float(overall_real_confirmed_ratio),
        "real_confirmed_ratio_warn": ratio_warn,
        "audit_path": correction_summary.get("slippage_band_audit_path"),
    }


def _extract_no_bet_monitoring(*, run_meta_path: Path) -> dict[str, object]:
    """race_decision.csv から見送り監査値を抽出する."""
    race_decision_path = run_meta_path.parent / "race_decision.csv"
    if not race_decision_path.exists():
        return {
            "race_decision_path": str(race_decision_path),
            "total_races": 0,
            "no_bet_races": 0,
            "no_bet_rate": 0.0,
            "no_bet_races_by_bet_type": {bet_type: 0 for bet_type in NO_BET_BET_TYPES},
            "no_bet_rate_by_bet_type": {bet_type: 0.0 for bet_type in NO_BET_BET_TYPES},
            "no_bet_reason_top": "",
            "no_bet_reason_distribution": {},
            "no_bet_reason_distribution_by_bet_type": {},
            "consecutive_no_bet_races": 0,
        }

    rows: list[dict[str, str]] = []
    with race_decision_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})

    if not rows:
        return {
            "race_decision_path": str(race_decision_path),
            "total_races": 0,
            "no_bet_races": 0,
            "no_bet_rate": 0.0,
            "no_bet_races_by_bet_type": {bet_type: 0 for bet_type in NO_BET_BET_TYPES},
            "no_bet_rate_by_bet_type": {bet_type: 0.0 for bet_type in NO_BET_BET_TYPES},
            "no_bet_reason_top": "",
            "no_bet_reason_distribution": {},
            "no_bet_reason_distribution_by_bet_type": {},
            "consecutive_no_bet_races": 0,
        }

    # race_date と race_id で安定順に並べ、連続見送りを算出する.
    ordered_rows = sorted(rows, key=lambda r: (r.get("race_date", ""), r.get("race_id", "")))
    total_races = len(ordered_rows)
    no_bet_races = 0
    current_streak = 0
    max_streak = 0
    reason_counter: collections.Counter[str] = collections.Counter()
    reason_counter_by_bet_type: dict[str, collections.Counter[str]] = {}
    no_bet_races_by_bet_type: collections.Counter[str] = collections.Counter()

    for row in ordered_rows:
        decision = row.get("decision", "").strip().upper()
        is_no_bet = decision == "NO_BET"
        if is_no_bet:
            no_bet_races += 1
            current_streak += 1
            max_streak = max(max_streak, current_streak)
            raw_reason = row.get("no_bet_reason", "").strip()
            seen_bet_types: set[str] = set()
            for token in raw_reason.split("|"):
                reason = token.strip()
                if reason:
                    if ":" in reason:
                        bet_type_raw, reason_raw = reason.split(":", 1)
                        bet_type = bet_type_raw.strip().lower()
                        reason_code = reason_raw.strip()
                    else:
                        bet_type = "unknown"
                        reason_code = reason
                    reason_counter[reason_code] += 1
                    if bet_type not in reason_counter_by_bet_type:
                        reason_counter_by_bet_type[bet_type] = collections.Counter()
                    reason_counter_by_bet_type[bet_type][reason_code] += 1
                    if bet_type in NO_BET_BET_TYPES:
                        seen_bet_types.add(bet_type)
            for bet_type in seen_bet_types:
                no_bet_races_by_bet_type[bet_type] += 1
        else:
            current_streak = 0

    no_bet_rate = float(no_bet_races / total_races) if total_races > 0 else 0.0
    no_bet_races_by_bet_type_out = {
        bet_type: int(no_bet_races_by_bet_type.get(bet_type, 0)) for bet_type in NO_BET_BET_TYPES
    }
    no_bet_rate_by_bet_type_out = {
        bet_type: float(no_bet_races_by_bet_type_out[bet_type] / total_races) if total_races > 0 else 0.0
        for bet_type in NO_BET_BET_TYPES
    }
    no_bet_reason_top = reason_counter.most_common(1)[0][0] if reason_counter else ""
    reason_distribution_by_bet_type = {
        bet_type: dict(counter) for bet_type, counter in reason_counter_by_bet_type.items()
    }
    return {
        "race_decision_path": str(race_decision_path),
        "total_races": int(total_races),
        "no_bet_races": int(no_bet_races),
        "no_bet_rate": float(no_bet_rate),
        "no_bet_races_by_bet_type": no_bet_races_by_bet_type_out,
        "no_bet_rate_by_bet_type": no_bet_rate_by_bet_type_out,
        "no_bet_reason_top": no_bet_reason_top,
        "no_bet_reason_distribution": dict(reason_counter),
        "no_bet_reason_distribution_by_bet_type": reason_distribution_by_bet_type,
        "consecutive_no_bet_races": int(max_streak),
    }


def _extract_guardrail_monitoring(*, run_meta_path: Path) -> dict[str, object]:
    """scenario_summary.csv からガードレール発火状況を抽出する."""
    scenario_summary_path = run_meta_path.parent / "scenario_summary.csv"
    if not scenario_summary_path.exists():
        return {
            "scenario_summary_path": str(scenario_summary_path),
            "guardrail_triggered": False,
            "guardrail_reasons": "",
            "guardrail_blocked_races": 0,
        }

    with scenario_summary_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        first = next(reader, None)

    if not isinstance(first, dict):
        return {
            "scenario_summary_path": str(scenario_summary_path),
            "guardrail_triggered": False,
            "guardrail_reasons": "",
            "guardrail_blocked_races": 0,
        }

    triggered_raw = str(first.get("guardrail_triggered", "")).strip().lower()
    triggered = triggered_raw in {"true", "1", "yes"}
    reasons = str(first.get("guardrail_reasons", "")).strip()
    blocked_races_raw = first.get("guardrail_blocked_races", 0)
    try:
        blocked_races = int(float(str(blocked_races_raw)))
    except ValueError:
        blocked_races = 0

    return {
        "scenario_summary_path": str(scenario_summary_path),
        "guardrail_triggered": triggered,
        "guardrail_reasons": reasons,
        "guardrail_blocked_races": blocked_races,
    }


def _count_recent_threshold_streak(
    *,
    entries_sorted: list[dict[str, object]],
    key: str,
    threshold: float,
) -> int:
    streak = 0
    for entry in reversed(entries_sorted):
        value = _to_float(entry.get(key, 0.0))
        if value >= threshold:
            streak += 1
            continue
        break
    return streak


def _count_recent_roi_below_streak(*, entries_sorted: list[dict[str, object]], threshold: float) -> int:
    streak = 0
    for entry in reversed(entries_sorted):
        value = _to_float(entry.get("roi_proxy_corrected", 0.0))
        if value < threshold:
            streak += 1
            continue
        break
    return streak


def _count_recent_guardrail_trigger_streak(*, entries_sorted: list[dict[str, object]]) -> int:
    streak = 0
    for entry in reversed(entries_sorted):
        if bool(entry.get("guardrail_triggered", False)):
            streak += 1
            continue
        break
    return streak


def _compute_rolling_stability(
    entries: list[dict[str, object]],
    window: int = 8,
    sharpe_warn: float = 0.0,
    roi_warn: float = 0.85,
) -> dict[str, object]:
    """直近 window 週のローリング Sharpe / 平均 ROI を算出し、警告判定を返す."""
    recent = [e for e in entries[-window:] if e.get("roi_proxy_corrected") is not None]
    if len(recent) < 3:
        return {"rolling_8w_available": False}

    weekly_roi = [float(e["roi_proxy_corrected"]) for e in recent]  # type: ignore[arg-type]
    weekly_returns = [r - 1.0 for r in weekly_roi]
    mean_roi = sum(weekly_roi) / len(weekly_roi)
    mean_ret = sum(weekly_returns) / len(weekly_returns)
    std_ret = (sum((r - mean_ret) ** 2 for r in weekly_returns) / len(weekly_returns)) ** 0.5
    sharpe = mean_ret / std_ret if std_ret > 0 else 0.0

    reasons: list[str] = []
    if sharpe < sharpe_warn:
        reasons.append(f"rolling_sharpe={sharpe:.3f} < {sharpe_warn}")
    if mean_roi < roi_warn:
        reasons.append(f"rolling_mean_roi={mean_roi:.3f} < {roi_warn}")

    return {
        "rolling_8w_available": True,
        "rolling_8w_n_weeks": len(recent),
        "rolling_8w_mean_roi": round(mean_roi, 4),
        "rolling_8w_sharpe": round(sharpe, 4),
        "rolling_8w_warn": len(reasons) > 0,
        "rolling_8w_warn_reasons": reasons,
    }


def _build_rollback_recommendation(*, entries_sorted: list[dict[str, object]]) -> dict[str, object]:
    rollback_scope_entries = [
        entry
        for entry in entries_sorted
        if bool(entry.get("count_for_cg1", False)) and "-fast-r3" in str(entry.get("week_label", ""))
    ]
    target_entries = rollback_scope_entries if rollback_scope_entries else entries_sorted

    consecutive_roi_lt_1 = _count_recent_roi_below_streak(
        entries_sorted=target_entries,
        threshold=ROLLBACK_ROI_THRESHOLD,
    )
    consecutive_guardrail = _count_recent_guardrail_trigger_streak(entries_sorted=target_entries)

    if consecutive_roi_lt_1 >= ROLLBACK_CONSECUTIVE_WEEKS and consecutive_guardrail >= ROLLBACK_CONSECUTIVE_WEEKS:
        return {
            "status": "stop",
            "reason": "rollback_roi_streak_and_guardrail_streak",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_roi_lt_1 >= ROLLBACK_CONSECUTIVE_WEEKS:
        return {
            "status": "stop",
            "reason": "rollback_roi_streak",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_guardrail >= ROLLBACK_CONSECUTIVE_WEEKS:
        return {
            "status": "stop",
            "reason": "rollback_guardrail_streak",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    return {
        "status": "ok",
        "reason": "rollback_status_ok",
        "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
        "consecutive_guardrail_weeks": int(consecutive_guardrail),
    }


def _build_no_bet_recommendation(
    *,
    entries_sorted: list[dict[str, object]],
    weekly_summary: dict[str, object],
) -> dict[str, object]:
    warn_streak_weeks = _count_recent_threshold_streak(
        entries_sorted=entries_sorted,
        key="no_bet_rate",
        threshold=NO_BET_WARN_RATE_THRESHOLD,
    )
    stop_streak_weeks = _count_recent_threshold_streak(
        entries_sorted=entries_sorted,
        key="no_bet_rate",
        threshold=NO_BET_STOP_RATE_THRESHOLD,
    )
    consecutive_no_bet_races = _to_int(weekly_summary.get("consecutive_no_bet_races", 0))
    stop_bet_types: list[str] = []
    warn_bet_types: list[str] = []
    warn_streak_weeks_by_bet_type: dict[str, int] = {}
    stop_streak_weeks_by_bet_type: dict[str, int] = {}

    for bet_type in NO_BET_BET_TYPES:
        warn_streak = 0
        stop_streak = 0
        for entry in reversed(entries_sorted):
            rate_map = _as_str_object_dict(entry.get("no_bet_rate_by_bet_type", {}))
            rate = _to_float(rate_map.get(bet_type, 0.0)) if rate_map else 0.0
            if rate >= NO_BET_WARN_RATE_THRESHOLD:
                warn_streak += 1
            else:
                break
        for entry in reversed(entries_sorted):
            rate_map = _as_str_object_dict(entry.get("no_bet_rate_by_bet_type", {}))
            rate = _to_float(rate_map.get(bet_type, 0.0)) if rate_map else 0.0
            if rate >= NO_BET_STOP_RATE_THRESHOLD:
                stop_streak += 1
            else:
                break
        warn_streak_weeks_by_bet_type[bet_type] = int(warn_streak)
        stop_streak_weeks_by_bet_type[bet_type] = int(stop_streak)
        if stop_streak >= NO_BET_STOP_STREAK_WEEKS:
            stop_bet_types.append(bet_type)
        elif warn_streak >= NO_BET_WARN_STREAK_WEEKS:
            warn_bet_types.append(bet_type)

    status = "ok"
    reason = "no_bet_status_ok"
    if stop_streak_weeks >= NO_BET_STOP_STREAK_WEEKS:
        status = "stop"
        reason = "no_bet_rate_stop_streak"
    elif stop_bet_types:
        status = "stop"
        reason = f"no_bet_rate_stop_streak_by_bet_type:{','.join(sorted(stop_bet_types))}"
    elif warn_streak_weeks >= NO_BET_WARN_STREAK_WEEKS:
        status = "warn"
        reason = "no_bet_rate_warn_streak"
    elif warn_bet_types:
        status = "warn"
        reason = f"no_bet_rate_warn_streak_by_bet_type:{','.join(sorted(warn_bet_types))}"
    elif consecutive_no_bet_races >= NO_BET_WARN_CONSECUTIVE_RACES:
        status = "warn"
        reason = "consecutive_no_bet_races_warn"

    return {
        "status": status,
        "reason": reason,
        "warn_streak_weeks": int(warn_streak_weeks),
        "stop_streak_weeks": int(stop_streak_weeks),
        "warn_streak_weeks_by_bet_type": warn_streak_weeks_by_bet_type,
        "stop_streak_weeks_by_bet_type": stop_streak_weeks_by_bet_type,
        "warn_bet_types": sorted(warn_bet_types),
        "stop_bet_types": sorted(stop_bet_types),
    }


def _merge_operation_recommendation(
    *,
    drift_recommendation: dict[str, object],
    rollback_recommendation: dict[str, object],
    no_bet_recommendation: dict[str, object],
) -> dict[str, object]:
    rollback_status = str(rollback_recommendation.get("status", "ok"))
    rollback_reason = str(rollback_recommendation.get("reason", ""))
    if rollback_status == "stop":
        reasons = [x for x in [str(drift_recommendation.get("reason", "")), rollback_reason] if x]
        return {
            "action": "stop",
            "recommended_bet_size_scale": 0.0,
            "reason": "|".join(reasons),
        }

    drift_action = str(drift_recommendation.get("action", "continue"))
    no_bet_status = str(no_bet_recommendation.get("status", "ok"))
    no_bet_reason = str(no_bet_recommendation.get("reason", ""))

    if drift_action == "stop" or no_bet_status == "stop":
        reasons = [x for x in [str(drift_recommendation.get("reason", "")), no_bet_reason] if x]
        return {
            "action": "stop",
            "recommended_bet_size_scale": 0.0,
            "reason": "|".join(reasons),
        }

    if drift_action == "shrink" or no_bet_status == "warn":
        reasons = [x for x in [str(drift_recommendation.get("reason", "")), no_bet_reason] if x]
        scale = _to_float(drift_recommendation.get("recommended_bet_size_scale", 0.5), default=0.5)
        return {
            "action": "shrink",
            "recommended_bet_size_scale": scale,
            "reason": "|".join(reasons),
        }

    return drift_recommendation


def main() -> None:
    args = _parse_args()
    run_meta_path = Path(args.run_meta_path)
    correction_summary_path = Path(args.correction_summary_path)
    output_dir = Path(args.output_dir)
    progress_path = Path(args.progress_path)

    output_dir.mkdir(parents=True, exist_ok=True)
    progress_path.parent.mkdir(parents=True, exist_ok=True)

    run_meta = _as_str_object_dict(_load_json(run_meta_path))
    correction_summary = _as_str_object_dict(_load_json(correction_summary_path))
    predictions_path_override = Path(args.predictions_path) if args.predictions_path else None

    n_bets, roi_proxy_corrected, max_drawdown, metrics_source = _extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=float(args.cf_ref),
    )
    cf_value = _to_float(correction_summary.get("correction_factor_conservative", 1.0), default=1.0)
    ratio_days_used = _to_int(correction_summary.get("ratio_days_used", 0))
    drift_rate = abs(cf_value - float(args.cf_ref)) / float(args.cf_ref)
    traceability = _build_traceability(
        week_label=args.week_label,
        run_meta=run_meta,
        correction_summary=correction_summary,
        run_meta_path=run_meta_path,
        predictions_path_override=predictions_path_override,
    )

    drift_status = _drift_status(drift_rate)
    drift_recommendation = _build_operation_recommendation(
        drift_status=drift_status,
        warn_bet_size_scale=float(args.warn_bet_size_scale),
        stop_bet_size_scale=float(args.stop_bet_size_scale),
    )
    slippage_band_monitoring = _extract_slippage_band_monitoring(correction_summary)
    no_bet_monitoring = _extract_no_bet_monitoring(run_meta_path=run_meta_path)
    guardrail_monitoring = _extract_guardrail_monitoring(run_meta_path=run_meta_path)

    metrics_by_bet_type: dict[str, object] = {}
    if args.metrics_by_bet_type_path:
        mbt_path = Path(args.metrics_by_bet_type_path)
        if mbt_path.exists():
            metrics_by_bet_type = _load_json(mbt_path)

    weekly_summary = {
        "week_label": args.week_label,
        "generated_at": datetime.now(UTC).isoformat(),
        "run_meta_path": str(run_meta_path),
        "correction_summary_path": str(correction_summary_path),
        "count_for_cg1": bool(args.count_for_cg1),
        "n_bets": n_bets,
        "roi_proxy_corrected": roi_proxy_corrected,
        "max_drawdown": max_drawdown,
        "correction_factor_conservative": cf_value,
        "cf_ref": float(args.cf_ref),
        "cf_drift_rate": drift_rate,
        "cf_drift_status": drift_status,
        "ratio_days_used": ratio_days_used,
        "traceability": traceability,
        "operation_recommendation": drift_recommendation,
        "metrics_source": metrics_source,
        "slippage_band_monitoring": slippage_band_monitoring,
        "no_bet_monitoring": no_bet_monitoring,
        "guardrail_monitoring": guardrail_monitoring,
        "guardrail_triggered": bool(guardrail_monitoring.get("guardrail_triggered", False)),
        "guardrail_reasons": str(guardrail_monitoring.get("guardrail_reasons", "")),
        "no_bet_rate": _to_float(no_bet_monitoring.get("no_bet_rate", 0.0)),
        "no_bet_reason_top": str(no_bet_monitoring.get("no_bet_reason_top", "")),
        "consecutive_no_bet_races": _to_int(no_bet_monitoring.get("consecutive_no_bet_races", 0)),
        "metrics_by_bet_type": metrics_by_bet_type,
    }
    eligible, reason = _is_cg1_count_eligible(weekly_summary)
    weekly_summary["cg1_count_eligible"] = eligible
    weekly_summary["cg1_count_exclusion_reason"] = reason
    weekly_path = output_dir / f"{args.week_label}.json"
    weekly_path.write_text(json.dumps(weekly_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    progress = _as_str_object_dict(_load_json(progress_path)) if progress_path.exists() else {"entries": []}
    raw_entries = progress.get("entries", [])
    entries: list[dict[str, object]] = []
    if isinstance(raw_entries, list):
        for raw_entry in raw_entries:
            entry = _as_str_object_dict(raw_entry)
            if not entry:
                continue
            if str(entry.get("week_label")) == args.week_label:
                continue
            entries.append(entry)
    entries.append(weekly_summary)
    entries_sorted = sorted(entries, key=lambda e: str(e.get("week_label", "")))
    no_bet_recommendation = _build_no_bet_recommendation(
        entries_sorted=entries_sorted,
        weekly_summary=weekly_summary,
    )
    rollback_recommendation = _build_rollback_recommendation(entries_sorted=entries_sorted)
    weekly_summary["no_bet_status"] = no_bet_recommendation["status"]
    weekly_summary["no_bet_status_reason"] = no_bet_recommendation["reason"]
    weekly_summary["no_bet_warn_streak_weeks"] = no_bet_recommendation["warn_streak_weeks"]
    weekly_summary["no_bet_stop_streak_weeks"] = no_bet_recommendation["stop_streak_weeks"]
    weekly_summary["no_bet_warn_streak_weeks_by_bet_type"] = no_bet_recommendation["warn_streak_weeks_by_bet_type"]
    weekly_summary["no_bet_stop_streak_weeks_by_bet_type"] = no_bet_recommendation["stop_streak_weeks_by_bet_type"]
    weekly_summary["no_bet_warn_bet_types"] = no_bet_recommendation["warn_bet_types"]
    weekly_summary["no_bet_stop_bet_types"] = no_bet_recommendation["stop_bet_types"]
    weekly_summary["rollback_status"] = rollback_recommendation["status"]
    weekly_summary["rollback_reason"] = rollback_recommendation["reason"]
    weekly_summary["rollback_consecutive_roi_lt_1_weeks"] = rollback_recommendation["consecutive_roi_lt_1_weeks"]
    weekly_summary["rollback_consecutive_guardrail_weeks"] = rollback_recommendation["consecutive_guardrail_weeks"]
    weekly_summary["operation_recommendation"] = _merge_operation_recommendation(
        drift_recommendation=drift_recommendation,
        rollback_recommendation=rollback_recommendation,
        no_bet_recommendation=no_bet_recommendation,
    )
    entries = [e for e in entries_sorted if e.get("week_label") != args.week_label]
    entries.append(weekly_summary)
    entries_sorted = sorted(entries, key=lambda e: str(e.get("week_label", "")))
    weekly_path.write_text(json.dumps(weekly_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    cumulative_n_bets = sum(_to_int(e.get("n_bets", 0)) for e in entries_sorted if bool(e.get("cg1_count_eligible")))
    latest_mbt = _as_str_object_dict(weekly_summary.get("metrics_by_bet_type", {}))
    latest_mbt_summary = {
        bt: (
            {
                "n_bets": _to_int(m_dict.get("n_bets", 0)),
                "roi": _to_float(m_dict.get("roi", 0.0)),
                "hit_rate": _to_float(m_dict.get("hit_rate", 0.0)),
            }
        )
        for bt, m in latest_mbt.items()
        if (m_dict := _as_str_object_dict(m))
    }
    rolling_stability = _compute_rolling_stability(entries_sorted)
    progress_out = {
        "generated_at": datetime.now(UTC).isoformat(),
        "cg1_target_n_bets": 300,
        "cg1_cumulative_n_bets": cumulative_n_bets,
        "cg1_progress_rate": cumulative_n_bets / 300.0,
        "latest_no_bet_rate": float(weekly_summary["no_bet_rate"]),
        "latest_no_bet_reason_top": str(weekly_summary["no_bet_reason_top"]),
        "latest_consecutive_no_bet_races": int(weekly_summary["consecutive_no_bet_races"]),
        "latest_guardrail_triggered": bool(weekly_summary["guardrail_triggered"]),
        "latest_guardrail_reasons": str(weekly_summary["guardrail_reasons"]),
        "latest_rollback_status": str(weekly_summary["rollback_status"]),
        "latest_rollback_reason": str(weekly_summary["rollback_reason"]),
        "latest_metrics_by_bet_type": latest_mbt_summary,
        "rolling_stability": rolling_stability,
        "entries": entries_sorted,
    }
    progress_path.write_text(json.dumps(progress_out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"weekly_summary: {weekly_path}")  # noqa: T201
    print(f"progress: {progress_path}")  # noqa: T201
    print(f"cg1_cumulative_n_bets: {cumulative_n_bets}")  # noqa: T201
    print(f"latest_cf_drift_rate: {drift_rate:.4%}")  # noqa: T201
    print(f"latest_cf_drift_status: {drift_status}")  # noqa: T201
    print(f"latest_no_bet_status: {weekly_summary['no_bet_status']}")  # noqa: T201
    print(f"latest_rollback_status: {weekly_summary['rollback_status']}")  # noqa: T201
    print(f"recommended_action: {weekly_summary['operation_recommendation']['action']}")  # noqa: T201
    if latest_mbt_summary:
        for bt, m in sorted(latest_mbt_summary.items()):
            print(f"  {bt}: n_bets={m['n_bets']}, roi={m['roi']:.4f}, hit_rate={m['hit_rate']:.4f}")  # noqa: T201
    if slippage_band_monitoring and slippage_band_monitoring.get("real_confirmed_ratio_warn"):
        ratio = slippage_band_monitoring["overall_real_confirmed_ratio"]
        print(f"WARNING: real_confirmed_ratio={ratio:.2%} < {REAL_CONFIRMED_RATIO_WARN_THRESHOLD:.0%}")  # noqa: T201


if __name__ == "__main__":
    main()
