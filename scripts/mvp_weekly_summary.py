"""MVP週次監査サマリを集計・保存する."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import tomllib
from datetime import UTC, date, datetime
from itertools import islice
from pathlib import Path
from typing import cast

from vanguard.analysis.confidence_gap_monitoring import build_confidence_gap_monitoring
from vanguard.analysis.doctrine_gate1_forward import compute_p20_weekly_bets
from vanguard.analysis.portfolio_simulator import PortfolioParams, update_kelly_bankroll_from_weekly_pnl
from vanguard.analysis.ruin_probability import (
    RUIN_PROBABILITY_HALT_THRESHOLD,
    RUIN_PROBABILITY_WARN_THRESHOLD,
    classify_ruin_risk,
    estimate_ruin_probability_monte_carlo,
    per_bet_roi_from_stakes,
)
from vanguard.analysis.week_local_guardrail import build_guardrail_monitoring_for_week
from vanguard.models.portfolio_no_bet_reason import resolve_race_level_primary_token
from vanguard.services.pro_mode_stats_filter import exclude_play_from_mvp_weekly_bet_rows


def _load_pro_mode_portfolio_bet_rows(*, portfolio_bets_path: Path) -> list[dict[str, str]]:
    """portfolio_bets.csv を読み込み PLAY mode 行を PRO 集計から除外する."""
    if not portfolio_bets_path.exists():
        return []
    rows: list[dict[str, str]] = []
    with portfolio_bets_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})
    filtered = exclude_play_from_mvp_weekly_bet_rows(rows)
    return [{k: str(v) if v is not None else "" for k, v in row.items()} for row in filtered]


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
    parser.add_argument(
        "--single-race-selector-mode",
        default="",
        help="single_race_opt の選抜方式記録値 (例: greedy/milp)。未指定時は空文字。",
    )
    parser.add_argument(
        "--dynamic-blend-selection-path",
        default="",
        help="P3-6 可変重み選定 JSON パス。指定時は週次サマリへ監査情報を記録する。",
    )
    parser.add_argument(
        "--runtime-correction-profile-path",
        default="",
        help="UI runtime 補正プロファイル TOML パス。指定時は週次サマリへ記録する。",
    )
    parser.add_argument(
        "--shadow-weekly-path",
        default="",
        help="P1 Shadow Kelly 比較用の週次 JSON パス (指定時 staking_mode_shadow_diff を出力)",
    )
    parser.add_argument(
        "--portfolio-config-path",
        default="artifacts/portfolio_opt/best_portfolio_config.toml",
        help="min_confidence_gap 参照用の portfolio TOML (confidence_gap_monitoring 用)",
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


def _extract_dynamic_blend_monitoring(selection_path_raw: str) -> dict[str, object]:
    selection_path = selection_path_raw.strip()
    if not selection_path:
        return {
            "enabled": False,
            "selection_path": "",
            "selection_available": False,
            "selection_reason": "not_specified",
            "selected_weight": None,
            "selected_roi_delta": None,
            "selected_n_bets_ratio": None,
            "selected_p10_delta": None,
            "selected_max_drawdown_delta": None,
        }

    path = Path(selection_path)
    if not path.exists():
        return {
            "enabled": True,
            "selection_path": str(path),
            "selection_available": False,
            "selection_reason": "file_not_found",
            "selected_weight": None,
            "selected_roi_delta": None,
            "selected_n_bets_ratio": None,
            "selected_p10_delta": None,
            "selected_max_drawdown_delta": None,
        }

    payload = _as_str_object_dict(_load_json(path))
    selected = _as_str_object_dict(payload.get("selected", {}))
    return {
        "enabled": True,
        "selection_path": str(path),
        "selection_available": bool(selected),
        "selection_reason": str(payload.get("selection_reason", "")),
        "selected_weight": _to_float(selected.get("blend_weight_teacher"), default=0.0) if selected else None,
        "selected_roi_delta": _to_float(selected.get("roi_delta"), default=0.0) if selected else None,
        "selected_n_bets_ratio": _to_float(selected.get("n_bets_ratio"), default=0.0) if selected else None,
        "selected_p10_delta": _to_float(selected.get("p10_delta"), default=0.0) if selected else None,
        "selected_max_drawdown_delta": _to_float(selected.get("max_drawdown_delta"), default=0.0) if selected else None,
    }


def _extract_runtime_correction_monitoring(profile_path_raw: str) -> dict[str, object]:
    profile_path = profile_path_raw.strip()
    if not profile_path:
        return {
            "enabled": False,
            "profile_path": "",
            "profile_exists": False,
            "profile_name": "",
        }
    path = Path(profile_path)
    return {
        "enabled": True,
        "profile_path": str(path),
        "profile_exists": path.exists(),
        "profile_name": path.stem if path.suffix.lower() == ".toml" else path.name,
    }


def _resolve_runtime_bucket_thresholds(profile_path_raw: str) -> tuple[int, int]:
    """runtime バケット閾値 (t30/t60) を取得する."""
    path_raw = profile_path_raw.strip()
    if not path_raw:
        return 45, 75
    path = Path(path_raw)
    if not path.exists():
        return 45, 75
    try:
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return 45, 75
    payload_obj = _as_str_object_dict(payload)
    t30_max = _to_int(payload_obj.get("t30_max_minutes"), default=45)
    t60_max = _to_int(payload_obj.get("t60_max_minutes"), default=75)
    if t30_max <= 0:
        t30_max = 45
    if t60_max <= t30_max:
        t60_max = max(75, t30_max + 1)
    return t30_max, t60_max


def _extract_runtime_prediction_audit(
    *,
    predictions_path: Path | None,
    t30_max_minutes: int,
    t60_max_minutes: int,
) -> dict[str, object]:
    """predictions CSV から runtime 分前監査を抽出する."""
    if predictions_path is None:
        return {
            "runtime_data_available": False,
            "runtime_data_reason": "predictions_path_unresolved",
        }
    if not predictions_path.exists():
        return {
            "runtime_data_available": False,
            "runtime_data_reason": "predictions_path_not_found",
            "predictions_path": str(predictions_path),
        }

    with predictions_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return {
                "runtime_data_available": False,
                "runtime_data_reason": "predictions_header_missing",
                "predictions_path": str(predictions_path),
            }
        fieldnames = {str(name) for name in reader.fieldnames}
        required = {"computed_minutes_before", "applied_minutes_before"}
        if not required.issubset(fieldnames):
            missing = sorted(required - fieldnames)
            return {
                "runtime_data_available": False,
                "runtime_data_reason": "runtime_columns_missing",
                "predictions_path": str(predictions_path),
                "missing_columns": missing,
            }

        total_rows = 0
        computed_rows = 0
        applied_rows = 0
        late_rows = 0
        gap_rows = 0
        gap_abs_sum = 0
        bucket_counts = {"t30": 0, "t60": 0, "default": 0}

        for row in reader:
            total_rows += 1
            computed_raw = str(row.get("computed_minutes_before", "")).strip()
            applied_raw = str(row.get("applied_minutes_before", "")).strip()
            if computed_raw:
                try:
                    computed = int(float(computed_raw))
                except ValueError:
                    computed = None
                else:
                    computed_rows += 1
                    if computed <= 0:
                        late_rows += 1
            else:
                computed = None

            if applied_raw:
                try:
                    applied = int(float(applied_raw))
                except ValueError:
                    applied = None
                else:
                    applied_rows += 1
                    if applied <= t30_max_minutes:
                        bucket_counts["t30"] += 1
                    elif applied <= t60_max_minutes:
                        bucket_counts["t60"] += 1
                    else:
                        bucket_counts["default"] += 1
            else:
                applied = None

            if computed is not None and applied is not None:
                gap_rows += 1
                gap_abs_sum += abs(computed - applied)

    bucket_total = sum(bucket_counts.values())
    bucket_ratios = {
        key: (float(value) / float(bucket_total) if bucket_total > 0 else 0.0) for key, value in bucket_counts.items()
    }
    return {
        "runtime_data_available": True,
        "runtime_data_reason": "ok",
        "predictions_path": str(predictions_path),
        "t30_max_minutes": int(t30_max_minutes),
        "t60_max_minutes": int(t60_max_minutes),
        "total_rows": int(total_rows),
        "computed_minutes_rows": int(computed_rows),
        "applied_minutes_rows": int(applied_rows),
        "late_rows": int(late_rows),
        "late_ratio": (float(late_rows) / float(computed_rows) if computed_rows > 0 else 0.0),
        "computed_applied_gap_rows": int(gap_rows),
        "computed_applied_gap_mean_abs": (float(gap_abs_sum) / float(gap_rows) if gap_rows > 0 else 0.0),
        "runtime_minute_bucket_counts": bucket_counts,
        "runtime_minute_bucket_ratios": bucket_ratios,
    }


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


def _extract_week_key(week_label: str) -> tuple[int, int] | None:
    """week_label から比較用の (year, week) を抽出する."""
    match = re.search(r"(?P<year>\d{4})[wW](?P<week>\d{2})", week_label)
    if match is None:
        return None
    try:
        year = int(match.group("year"))
        week = int(match.group("week"))
    except ValueError:
        return None
    if not 1 <= week <= 53:
        return None
    return (year, week)


def _filter_entries_up_to_target_week(
    *,
    entries_sorted: list[dict[str, object]],
    target_week_label: str,
) -> list[dict[str, object]]:
    """対象週以前のエントリのみを返す (future week 混入を防止する)."""
    target_key = _extract_week_key(target_week_label)
    if target_key is None:
        return entries_sorted

    filtered = [
        entry
        for entry in entries_sorted
        if (entry_key := _extract_week_key(str(entry.get("week_label", "")))) is not None and entry_key <= target_key
    ]
    return filtered if filtered else entries_sorted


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
NO_BET_WARN_RATE_THRESHOLD = 0.20
NO_BET_WARN_STREAK_WEEKS = 2
NO_BET_STOP_RATE_THRESHOLD = 0.35
NO_BET_STOP_STREAK_WEEKS = 2
NO_BET_WARN_CONSECUTIVE_RACES = 12
NO_BET_BET_TYPES = (
    "win",
    "show",
    "wide",
    "frame_quinella",
    "quinella",
    "exacta",
    "trio",
    "trifecta",
)
GRADE_SPECIAL_TARGET_CODES = frozenset({"A", "B", "C", "D"})
ROLLBACK_CONSECUTIVE_WEEKS = 2
ROLLBACK_STOP_CONSECUTIVE_WEEKS = 3
ROLLBACK_ROI_THRESHOLD = 1.0
ROLLING_MIN_WEEKS = 5
ROLLING_SHARPE_WARN_THRESHOLD = 0.0
ROLLING_ROI_WARN_THRESHOLD = 0.85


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


def _build_no_bet_unavailable_payload(*, race_decision_path: Path, reason_code: str) -> dict[str, object]:
    return {
        "race_decision_path": str(race_decision_path),
        "total_races": 0,
        "no_bet_races": 0,
        "no_bet_rate": 0.0,
        "no_bet_races_by_bet_type": {bet_type: 0 for bet_type in NO_BET_BET_TYPES},
        "no_bet_rate_by_bet_type": {bet_type: 0.0 for bet_type in NO_BET_BET_TYPES},
        "no_bet_reason_top": reason_code,
        "no_bet_reason_distribution": {reason_code: 0},
        "no_bet_reason_distribution_by_bet_type": {bet_type: {reason_code: 0} for bet_type in NO_BET_BET_TYPES},
        "no_bet_reason_primary_race_level": reason_code,
        "no_bet_reason_primary_race_level_distribution": {},
        "consecutive_no_bet_races": 0,
        "grade_special_monitoring": {
            "target_grade_codes": sorted(GRADE_SPECIAL_TARGET_CODES),
            "grade_target_total_races": 0,
            "grade_target_no_bet_races": 0,
            "grade_target_no_bet_rate": 0.0,
            "grade_target_bet_races": 0,
            "grade_target_bet_race_share": 0.0,
            "grade_special_applied_races": 0,
            "grade_special_applied_race_share_in_grade_target": 0.0,
            "portfolio_bets_path": "",
            "total_bet_amount": 0,
            "grade_target_total_bet_amount": 0,
            "grade_target_bet_amount_share": 0.0,
            "grade_special_applied_total_bet_amount": 0,
            "grade_special_applied_bet_amount_share": 0.0,
            "bet_amount_monitoring_status": "unavailable",
            "bet_amount_monitoring_reason": "portfolio_bets_not_found",
        },
        "monitoring_status": "unavailable",
        "monitoring_status_reason": reason_code,
    }


def _is_truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return False


def _extract_grade_special_bet_amount_monitoring(*, week_label: str, output_dir: Path) -> dict[str, object]:
    """portfolio_bets.csv から重賞賭け額の比率を抽出する."""
    portfolio_bets_path = output_dir / f"{week_label}_portfolio_bets.csv"
    if not portfolio_bets_path.exists():
        return {
            "portfolio_bets_path": str(portfolio_bets_path),
            "total_bet_amount": 0,
            "grade_target_total_bet_amount": 0,
            "grade_target_bet_amount_share": 0.0,
            "grade_special_applied_total_bet_amount": 0,
            "grade_special_applied_bet_amount_share": 0.0,
            "bet_amount_monitoring_status": "unavailable",
            "bet_amount_monitoring_reason": "portfolio_bets_not_found",
        }

    rows = _load_pro_mode_portfolio_bet_rows(portfolio_bets_path=portfolio_bets_path)

    if not rows:
        reason = "portfolio_bets_not_found" if not portfolio_bets_path.exists() else "portfolio_bets_empty"
        return {
            "portfolio_bets_path": str(portfolio_bets_path),
            "total_bet_amount": 0,
            "grade_target_total_bet_amount": 0,
            "grade_target_bet_amount_share": 0.0,
            "grade_special_applied_total_bet_amount": 0,
            "grade_special_applied_bet_amount_share": 0.0,
            "bet_amount_monitoring_status": "unavailable",
            "bet_amount_monitoring_reason": reason,
        }

    total_bet_amount = 0
    grade_target_total_bet_amount = 0
    grade_special_applied_total_bet_amount = 0
    for row in rows:
        bet_amount = _to_int(row.get("bet_amount", 0))
        total_bet_amount += bet_amount
        grade_cd = str(row.get("grade_cd", "")).strip().upper()
        if grade_cd in GRADE_SPECIAL_TARGET_CODES:
            grade_target_total_bet_amount += bet_amount
        if _is_truthy(row.get("grade_special_applied", "")):
            grade_special_applied_total_bet_amount += bet_amount

    grade_target_bet_amount_share = (
        float(grade_target_total_bet_amount / total_bet_amount) if total_bet_amount > 0 else 0.0
    )
    grade_special_applied_bet_amount_share = (
        float(grade_special_applied_total_bet_amount / total_bet_amount) if total_bet_amount > 0 else 0.0
    )
    return {
        "portfolio_bets_path": str(portfolio_bets_path),
        "total_bet_amount": int(total_bet_amount),
        "grade_target_total_bet_amount": int(grade_target_total_bet_amount),
        "grade_target_bet_amount_share": grade_target_bet_amount_share,
        "grade_special_applied_total_bet_amount": int(grade_special_applied_total_bet_amount),
        "grade_special_applied_bet_amount_share": grade_special_applied_bet_amount_share,
        "bet_amount_monitoring_status": "ok",
        "bet_amount_monitoring_reason": "available",
    }


def _extract_ruin_probability_monitoring(
    *,
    week_label: str,
    output_dir: Path,
    initial_bankroll_jpy: float | None = None,
    n_trials: int = 10_000,
) -> dict[str, object]:
    """portfolio_bets.csv から破産確率のモンテカルロ推定を行う (M-S4 監視のみ).

    ``halt_threshold`` / ``ruin_risk_level`` は監査ラベルであり、本番の自動停止には使わない。
    """
    portfolio_bets_path = output_dir / f"{week_label}_portfolio_bets.csv"
    if not portfolio_bets_path.exists():
        return {
            "available": False,
            "reason": "portfolio_bets_not_found",
            "portfolio_bets_path": str(portfolio_bets_path),
        }

    rows = _load_pro_mode_portfolio_bet_rows(portfolio_bets_path=portfolio_bets_path)
    if not rows:
        return {
            "available": False,
            "reason": "portfolio_bets_empty",
            "portfolio_bets_path": str(portfolio_bets_path),
        }

    amounts = [_to_float(r.get("bet_amount", 0.0)) for r in rows]
    profits = [_to_float(r.get("profit", 0.0)) for r in rows]
    bet_rois = per_bet_roi_from_stakes(bet_amounts=amounts, profits=profits)
    bankroll = float(initial_bankroll_jpy if initial_bankroll_jpy is not None else PortfolioParams().kelly_bankroll)
    result = estimate_ruin_probability_monte_carlo(
        bet_rois,
        initial_bankroll_jpy=bankroll,
        n_trials=n_trials,
    )
    ruin_p = float(result["ruin_probability"]) if result["available"] else None
    return {
        "available": result["available"],
        "reason": "ok" if result["available"] else "insufficient_data",
        "portfolio_bets_path": str(portfolio_bets_path),
        "initial_bankroll_jpy": result["initial_bankroll_jpy"],
        "ruin_bankroll_jpy": result["ruin_bankroll_jpy"],
        "ruin_probability": ruin_p,
        "ruin_risk_level": classify_ruin_risk(ruin_p),
        "warn_threshold": RUIN_PROBABILITY_WARN_THRESHOLD,
        "halt_threshold": RUIN_PROBABILITY_HALT_THRESHOLD,
        "n_trials": result["n_trials"],
        "n_bets": result["n_bets"],
        "seed": result["seed"],
    }


def _kelly_bankroll_weekly_recommendation(
    *,
    realized_pnl_decomposition: dict[str, object],
    current_kelly_bankroll_jpy: int | None = None,
) -> dict[str, object]:
    """週次実現損益から ``kelly_bankroll`` 更新案を算出する (m-P3)."""
    if not bool(realized_pnl_decomposition.get("available")):
        return {"available": False, "reason": str(realized_pnl_decomposition.get("reason", "unavailable"))}
    profit_raw = realized_pnl_decomposition.get("realized_profit")
    if not isinstance(profit_raw, (int, float)):
        return {"available": False, "reason": "realized_profit_missing"}
    if current_kelly_bankroll_jpy is not None:
        current = int(current_kelly_bankroll_jpy)
    else:
        current = int(PortfolioParams().kelly_bankroll)
    profit_jpy = round(float(profit_raw))
    params = PortfolioParams(kelly_bankroll=current)
    updated = update_kelly_bankroll_from_weekly_pnl(params, profit_jpy)
    return {
        "available": True,
        "reason": "ok",
        "current_kelly_bankroll_jpy": current,
        "recommended_kelly_bankroll_jpy": updated.kelly_bankroll,
        "realized_profit_week_jpy": profit_jpy,
    }


def _extract_realized_pnl_decomposition(*, week_label: str, output_dir: Path) -> dict[str, object]:
    """portfolio_bets.csv から実現PnLの分解監視値を抽出する."""
    portfolio_bets_path = output_dir / f"{week_label}_portfolio_bets.csv"
    if not portfolio_bets_path.exists():
        return {
            "available": False,
            "reason": "portfolio_bets_not_found",
            "portfolio_bets_path": str(portfolio_bets_path),
        }

    rows = _load_pro_mode_portfolio_bet_rows(portfolio_bets_path=portfolio_bets_path)

    if not rows:
        reason = "portfolio_bets_not_found" if not portfolio_bets_path.exists() else "portfolio_bets_empty"
        return {
            "available": False,
            "reason": reason,
            "portfolio_bets_path": str(portfolio_bets_path),
        }

    total_bet = 0.0
    total_profit = 0.0
    total_expected_profit = 0.0
    expected_slippage_loss = 0.0
    rows_with_ev = 0
    rows_with_slippage_fields = 0
    for row in rows:
        bet_amount = _to_float(row.get("bet_amount", 0.0))
        total_bet += bet_amount
        total_profit += _to_float(row.get("profit", 0.0))

        ev_adj = _to_float(row.get("ev_adj", 0.0))
        if ev_adj > 0.0:
            rows_with_ev += 1
            total_expected_profit += (ev_adj - 1.0) * bet_amount

        p_hit = _to_float(row.get("p_hit", 0.0))
        odds_raw = _to_float(row.get("odds_raw", 0.0))
        odds_adj = _to_float(row.get("odds_adj", 0.0))
        if p_hit > 0.0 and odds_raw > 0.0 and odds_adj > 0.0:
            rows_with_slippage_fields += 1
            expected_slippage_loss += p_hit * max(odds_raw - odds_adj, 0.0) * bet_amount

    if total_bet <= 0:
        return {
            "available": False,
            "reason": "total_bet_zero",
            "portfolio_bets_path": str(portfolio_bets_path),
        }

    realized_roi = (total_bet + total_profit) / total_bet
    expected_roi = (total_bet + total_expected_profit) / total_bet if rows_with_ev > 0 else None
    model_realization_gap = total_profit - total_expected_profit if rows_with_ev > 0 else None
    return {
        "available": True,
        "reason": "ok",
        "portfolio_bets_path": str(portfolio_bets_path),
        "total_bet_amount": int(total_bet),
        "realized_profit": float(total_profit),
        "realized_roi": float(realized_roi),
        "expected_profit_model": (float(total_expected_profit) if rows_with_ev > 0 else None),
        "expected_roi_model": (float(expected_roi) if expected_roi is not None else None),
        "model_realization_gap": (float(model_realization_gap) if model_realization_gap is not None else None),
        "expected_slippage_loss_model": (float(expected_slippage_loss) if rows_with_slippage_fields > 0 else None),
        "expected_slippage_loss_ratio": (
            float(expected_slippage_loss / total_bet) if rows_with_slippage_fields > 0 else None
        ),
        "rows_total": len(rows),
        "rows_with_ev_adj": int(rows_with_ev),
        "rows_with_slippage_fields": int(rows_with_slippage_fields),
    }


def _load_doctrine_penalty_alpha(*, portfolio_config_path: Path | None = None) -> float:
    """best_portfolio_config.toml から doctrine_alpha を読む (未設定時 0.0)."""
    path = portfolio_config_path or Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not path.is_file():
        return 0.0
    try:
        payload = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError, ValueError):
        return 0.0
    value = _as_str_object_dict(payload).get("doctrine_alpha")
    if value is None:
        return 0.0
    return _to_float(value, default=0.0)


def _extract_doctrine_alignment(
    *,
    week_label: str,
    output_dir: Path,
    weekly_roi: float,
    portfolio_config_path: Path | None = None,
) -> dict[str, object]:
    """portfolio_bets.csv から doctrine_alignment 週次ブロックを構築する."""
    from vanguard.analysis.doctrine_alignment import build_doctrine_alignment_block

    portfolio_bets_path = output_dir / f"{week_label}_portfolio_bets.csv"
    pro_mode_rows = (
        _load_pro_mode_portfolio_bet_rows(portfolio_bets_path=portfolio_bets_path)
        if portfolio_bets_path.exists()
        else None
    )
    block = build_doctrine_alignment_block(
        portfolio_bets_path=portfolio_bets_path,
        portfolio_bets_rows=pro_mode_rows,
        weekly_roi=weekly_roi,
        doctrine_penalty_alpha=_load_doctrine_penalty_alpha(portfolio_config_path=portfolio_config_path),
    )
    return cast(dict[str, object], block)


def _extract_shadow_metrics(summary: dict[str, object]) -> dict[str, float | int]:
    """週次サマリから P1 Shadow 比較指標を抽出する."""
    return {
        "roi_proxy_corrected": _to_float(summary.get("roi_proxy_corrected", 0.0)),
        "max_drawdown": _to_float(summary.get("max_drawdown", 0.0)),
        "n_bets": _to_int(summary.get("n_bets", 0)),
    }


def _extract_staking_mode_shadow_diff(
    *,
    prod_summary: dict[str, object],
    shadow_weekly_path: Path,
) -> dict[str, object]:
    """prod / shadow 週次 JSON から staking_mode_shadow_diff を構築する."""
    from vanguard.analysis.doctrine_shadow_diff import ShadowMetrics, build_staking_mode_shadow_diff

    if not shadow_weekly_path.is_file():
        return {
            "available": False,
            "reason": "shadow_weekly_not_found",
            "shadow_weekly_path": str(shadow_weekly_path),
        }

    shadow_summary = _as_str_object_dict(_load_json(shadow_weekly_path))
    prod_metrics = cast(ShadowMetrics, _extract_shadow_metrics(prod_summary))
    shadow_metrics = cast(ShadowMetrics, _extract_shadow_metrics(shadow_summary))
    diff = build_staking_mode_shadow_diff(prod=prod_metrics, kelly_full=shadow_metrics)
    return {"available": True, "reason": "ok", "shadow_weekly_path": str(shadow_weekly_path), **diff}


def _extract_p12_transparency(*, run_meta_path: Path) -> tuple[dict[str, object], dict[str, object]]:
    """race_decision.csv から P12 no_bet_breakdown / triage_breakdown を構築する."""
    from vanguard.analysis.doctrine_weekly_transparency import build_no_bet_breakdown, build_triage_breakdown

    empty_no_bet: dict[str, object] = {
        "ev_insufficient_count": 0,
        "milp_infeasible_count": 0,
        "decision_score_below_count": 0,
        "race_type_skip_count": 0,
        "total_no_bet": 0,
        "total_races": 0,
        "no_bet_rate": 0.0,
    }
    empty_triage: dict[str, object] = {
        "engagement_zone_races": 0,
        "monitoring_zone_races": 0,
        "exclusion_zone_races": 0,
    }
    race_decision_path = run_meta_path.parent / "race_decision.csv"
    if not race_decision_path.is_file():
        return empty_no_bet, empty_triage
    rows: list[dict[str, str]] = []
    with race_decision_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})
    if not rows:
        return empty_no_bet, empty_triage
    return cast(
        tuple[dict[str, object], dict[str, object]],
        (build_no_bet_breakdown(rows), build_triage_breakdown(rows)),
    )


def _extract_no_bet_monitoring(*, run_meta_path: Path, week_label: str, output_dir: Path) -> dict[str, object]:
    """race_decision.csv から見送り監査値を抽出する."""
    race_decision_path = run_meta_path.parent / "race_decision.csv"
    if not race_decision_path.exists():
        return _build_no_bet_unavailable_payload(
            race_decision_path=race_decision_path, reason_code="race_decision_not_found"
        )

    rows: list[dict[str, str]] = []
    with race_decision_path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if isinstance(row, dict):
                rows.append({k: str(v) if v is not None else "" for k, v in row.items()})

    if not rows:
        return _build_no_bet_unavailable_payload(
            race_decision_path=race_decision_path,
            reason_code="race_decision_empty",
        )

    # race_date と race_id で安定順に並べ、連続見送りを算出する.
    ordered_rows = sorted(rows, key=lambda r: (r.get("race_date", ""), r.get("race_id", "")))
    total_races = len(ordered_rows)
    no_bet_races = 0
    current_streak = 0
    max_streak = 0
    reason_counter: collections.Counter[str] = collections.Counter()
    reason_counter_by_bet_type: dict[str, collections.Counter[str]] = {}
    no_bet_races_by_bet_type: collections.Counter[str] = collections.Counter()
    race_level_primary_counter: collections.Counter[str] = collections.Counter()
    grade_target_total_races = 0
    grade_target_no_bet_races = 0
    grade_target_bet_races = 0
    grade_special_applied_races = 0

    for row in ordered_rows:
        decision = row.get("decision", "").strip().upper()
        is_no_bet = decision == "NO_BET"
        raw_reason = row.get("no_bet_reason", "").strip()
        race_level_primary_counter[resolve_race_level_primary_token(raw_reason, decision=decision)] += 1
        grade_cd = row.get("grade_cd", "").strip().upper()
        is_grade_target = grade_cd in GRADE_SPECIAL_TARGET_CODES
        if is_grade_target:
            grade_target_total_races += 1
            if is_no_bet:
                grade_target_no_bet_races += 1
            else:
                grade_target_bet_races += 1
            if _is_truthy(row.get("grade_special_applied", "")):
                grade_special_applied_races += 1
        if is_no_bet:
            no_bet_races += 1
            current_streak += 1
            max_streak = max(max_streak, current_streak)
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
    race_level_primary_top = race_level_primary_counter.most_common(1)[0][0] if race_level_primary_counter else ""
    reason_distribution_by_bet_type = {
        bet_type: dict(counter) for bet_type, counter in reason_counter_by_bet_type.items()
    }
    grade_target_no_bet_rate = (
        float(grade_target_no_bet_races / grade_target_total_races) if grade_target_total_races > 0 else 0.0
    )
    grade_target_bet_race_share = float(grade_target_bet_races / total_races) if total_races > 0 else 0.0
    grade_special_applied_race_share_in_grade_target = (
        float(grade_special_applied_races / grade_target_total_races) if grade_target_total_races > 0 else 0.0
    )
    grade_special_bet_amount_monitoring = _extract_grade_special_bet_amount_monitoring(
        week_label=week_label,
        output_dir=output_dir,
    )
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
        "no_bet_reason_primary_race_level": race_level_primary_top,
        "no_bet_reason_primary_race_level_distribution": dict(race_level_primary_counter),
        "consecutive_no_bet_races": int(max_streak),
        "grade_special_monitoring": {
            "target_grade_codes": sorted(GRADE_SPECIAL_TARGET_CODES),
            "grade_target_total_races": int(grade_target_total_races),
            "grade_target_no_bet_races": int(grade_target_no_bet_races),
            "grade_target_no_bet_rate": grade_target_no_bet_rate,
            "grade_target_bet_races": int(grade_target_bet_races),
            "grade_target_bet_race_share": grade_target_bet_race_share,
            "grade_special_applied_races": int(grade_special_applied_races),
            "grade_special_applied_race_share_in_grade_target": grade_special_applied_race_share_in_grade_target,
            **grade_special_bet_amount_monitoring,
        },
        "monitoring_status": "ok",
        "monitoring_status_reason": "available",
    }


def _load_min_confidence_gap_threshold(portfolio_config_path: Path) -> float:
    """portfolio TOML から min_confidence_gap を読む。欠落時は本番正本既定値."""
    default = 0.09963795977435588
    if not portfolio_config_path.is_file():
        return default
    try:
        payload = tomllib.loads(portfolio_config_path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return default
    no_bet = payload.get("no_bet")
    if isinstance(no_bet, dict) and "min_confidence_gap" in no_bet:
        try:
            return float(no_bet["min_confidence_gap"])
        except (TypeError, ValueError):
            return default
    return default


def _extract_guardrail_monitoring(*, run_meta_path: Path, week_label: str) -> dict[str, object]:
    """週次 rollback 用ガードレールを ISO 週ローカルで抽出し、全期間を併記する.

    正本: `guardrail_triggered` = ISO 週ローカル(bets_detail あり)。
    監査: `full_period` に scenario_summary 全期間値を残す。
    bets_detail 欠落時のみ全期間へフォールバックする。
    """
    return cast(
        dict[str, object],
        build_guardrail_monitoring_for_week(run_meta_path=run_meta_path, week_label=week_label),
    )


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


def _count_recent_non_stop_recommendation_streak(*, entries_sorted: list[dict[str, object]]) -> int:
    """直近から連続して operation_recommendation.action != stop の週数を返す."""
    target_entries = [
        entry
        for entry in entries_sorted
        if bool(entry.get("count_for_cg1", False)) and "-" not in str(entry.get("week_label", ""))
    ]
    if not target_entries:
        target_entries = entries_sorted

    streak = 0
    for entry in reversed(target_entries):
        operation = _as_str_object_dict(entry.get("operation_recommendation"))
        action = str(operation.get("action", "continue"))
        if action != "stop":
            streak += 1
            continue
        break
    return streak


def _compute_rolling_stability(
    entries: list[dict[str, object]],
    window: int = 8,
    sharpe_warn: float = ROLLING_SHARPE_WARN_THRESHOLD,
    roi_warn: float = ROLLING_ROI_WARN_THRESHOLD,
) -> dict[str, object]:
    """直近 window 週のローリング Sharpe / 平均 ROI を算出し、警告判定を返す."""
    recent = [e for e in entries[-window:] if e.get("roi_proxy_corrected") is not None]
    if len(recent) < ROLLING_MIN_WEEKS:
        return {"rolling_8w_available": False}

    weekly_roi = [_to_float(e.get("roi_proxy_corrected", 0.0)) for e in recent]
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
        if bool(entry.get("count_for_cg1", False)) and "-" not in str(entry.get("week_label", ""))
    ]
    target_entries = rollback_scope_entries if rollback_scope_entries else entries_sorted

    consecutive_roi_lt_1 = _count_recent_roi_below_streak(
        entries_sorted=target_entries,
        threshold=ROLLBACK_ROI_THRESHOLD,
    )
    consecutive_guardrail = _count_recent_guardrail_trigger_streak(entries_sorted=target_entries)

    warn_weeks = int(ROLLBACK_CONSECUTIVE_WEEKS)
    stop_weeks = int(max(ROLLBACK_STOP_CONSECUTIVE_WEEKS, warn_weeks + 1))

    if consecutive_roi_lt_1 >= stop_weeks and consecutive_guardrail >= stop_weeks:
        return {
            "status": "stop",
            "reason": "rollback_roi_streak_and_guardrail_streak",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_guardrail >= stop_weeks:
        return {
            "status": "stop",
            "reason": "rollback_guardrail_streak",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_roi_lt_1 >= warn_weeks and consecutive_guardrail >= warn_weeks:
        return {
            "status": "warn",
            "reason": "rollback_roi_streak_and_guardrail_streak_warn",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_roi_lt_1 >= warn_weeks:
        return {
            "status": "warn",
            "reason": "rollback_roi_streak_warn",
            "consecutive_roi_lt_1_weeks": int(consecutive_roi_lt_1),
            "consecutive_guardrail_weeks": int(consecutive_guardrail),
        }
    if consecutive_guardrail >= warn_weeks:
        return {
            "status": "warn",
            "reason": "rollback_guardrail_streak_warn",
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

    rollback_warn = rollback_status == "warn"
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

    if drift_action == "shrink" or no_bet_status == "warn" or rollback_warn:
        base_reason = str(drift_recommendation.get("reason", ""))
        rollback_reason_part = rollback_reason if rollback_warn else ""
        reasons = [x for x in [base_reason, no_bet_reason, rollback_reason_part] if x]
        drift_scale = _to_float(drift_recommendation.get("recommended_bet_size_scale", 0.5), default=0.5)
        scale = drift_scale if drift_action == "shrink" else min(drift_scale, 0.5)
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
    predictions_path = _extract_predictions_path(
        run_meta=run_meta,
        correction_summary=correction_summary,
        run_meta_path=run_meta_path,
        predictions_path_override=predictions_path_override,
    )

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
    realized_pnl_decomposition = _extract_realized_pnl_decomposition(
        week_label=args.week_label,
        output_dir=output_dir,
    )
    ruin_probability_monitoring = _extract_ruin_probability_monitoring(
        week_label=args.week_label,
        output_dir=output_dir,
    )
    kelly_bankroll_recommendation = _kelly_bankroll_weekly_recommendation(
        realized_pnl_decomposition=realized_pnl_decomposition,
    )
    doctrine_alignment = _extract_doctrine_alignment(
        week_label=args.week_label,
        output_dir=output_dir,
        weekly_roi=roi_proxy_corrected,
    )
    no_bet_breakdown, triage_breakdown = _extract_p12_transparency(run_meta_path=run_meta_path)
    no_bet_monitoring = _extract_no_bet_monitoring(
        run_meta_path=run_meta_path,
        week_label=args.week_label,
        output_dir=output_dir,
    )
    guardrail_monitoring = _extract_guardrail_monitoring(run_meta_path=run_meta_path, week_label=args.week_label)
    gap_threshold = _load_min_confidence_gap_threshold(Path(str(args.portfolio_config_path)))
    confidence_gap_monitoring = build_confidence_gap_monitoring(
        predictions_path=predictions_path,
        min_confidence_gap=gap_threshold,
    )
    dynamic_blend_monitoring = _extract_dynamic_blend_monitoring(str(args.dynamic_blend_selection_path))
    runtime_correction_monitoring = _extract_runtime_correction_monitoring(str(args.runtime_correction_profile_path))
    t30_max_minutes, t60_max_minutes = _resolve_runtime_bucket_thresholds(str(args.runtime_correction_profile_path))
    runtime_prediction_audit = _extract_runtime_prediction_audit(
        predictions_path=predictions_path,
        t30_max_minutes=t30_max_minutes,
        t60_max_minutes=t60_max_minutes,
    )
    runtime_correction_monitoring.update(runtime_prediction_audit)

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
        "realized_pnl_decomposition": realized_pnl_decomposition,
        "ruin_probability_monitoring": ruin_probability_monitoring,
        "kelly_bankroll_recommendation": kelly_bankroll_recommendation,
        "doctrine_alignment": doctrine_alignment,
        "zone_share": doctrine_alignment.get("zone_share", {"A": 0.0, "B": 0.0, "C": 0.0}),
        "no_bet_breakdown": no_bet_breakdown,
        "triage_breakdown": triage_breakdown,
        "no_bet_monitoring": no_bet_monitoring,
        "guardrail_monitoring": guardrail_monitoring,
        "confidence_gap_monitoring": confidence_gap_monitoring,
        "guardrail_triggered": bool(guardrail_monitoring.get("guardrail_triggered", False)),
        "guardrail_reasons": str(guardrail_monitoring.get("guardrail_reasons", "")),
        "no_bet_rate": _to_float(no_bet_monitoring.get("no_bet_rate", 0.0)),
        "no_bet_reason_top": str(no_bet_monitoring.get("no_bet_reason_top", "")),
        "consecutive_no_bet_races": _to_int(no_bet_monitoring.get("consecutive_no_bet_races", 0)),
        "metrics_by_bet_type": metrics_by_bet_type,
        "single_race_opt_monitoring": {
            "selector_mode": str(args.single_race_selector_mode).strip(),
        },
        "dynamic_blend_monitoring": dynamic_blend_monitoring,
        "runtime_correction_monitoring": runtime_correction_monitoring,
    }
    shadow_weekly_raw = str(args.shadow_weekly_path).strip()
    if shadow_weekly_raw:
        weekly_summary["staking_mode_shadow_diff"] = _extract_staking_mode_shadow_diff(
            prod_summary=weekly_summary,
            shadow_weekly_path=Path(shadow_weekly_raw),
        )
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
    entries_for_recommendation = _filter_entries_up_to_target_week(
        entries_sorted=entries_sorted,
        target_week_label=args.week_label,
    )
    weekly_summary["p20_weekly_bets"] = compute_p20_weekly_bets(
        [_to_int(entry.get("n_bets", 0)) for entry in entries_for_recommendation]
    )
    no_bet_recommendation = _build_no_bet_recommendation(
        entries_sorted=entries_for_recommendation,
        weekly_summary=weekly_summary,
    )
    rollback_recommendation = _build_rollback_recommendation(entries_sorted=entries_for_recommendation)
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
    entries_for_non_stop = _filter_entries_up_to_target_week(
        entries_sorted=entries_sorted,
        target_week_label=args.week_label,
    )
    non_stop_streak_weeks = _count_recent_non_stop_recommendation_streak(entries_sorted=entries_for_non_stop)
    weekly_summary["non_stop_recommendation_streak_weeks"] = int(non_stop_streak_weeks)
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
        "latest_non_stop_recommendation_streak_weeks": int(non_stop_streak_weeks),
        "latest_metrics_by_bet_type": latest_mbt_summary,
        "latest_runtime_correction_monitoring": runtime_correction_monitoring,
        "latest_realized_pnl_decomposition": realized_pnl_decomposition,
        "latest_doctrine_alignment": doctrine_alignment,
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
    print(f"latest_non_stop_streak_weeks: {non_stop_streak_weeks}")  # noqa: T201
    print(f"recommended_action: {weekly_summary['operation_recommendation']['action']}")  # noqa: T201
    if latest_mbt_summary:
        for bt, m in sorted(latest_mbt_summary.items()):
            print(f"  {bt}: n_bets={m['n_bets']}, roi={m['roi']:.4f}, hit_rate={m['hit_rate']:.4f}")  # noqa: T201
    if slippage_band_monitoring and slippage_band_monitoring.get("real_confirmed_ratio_warn"):
        ratio = slippage_band_monitoring["overall_real_confirmed_ratio"]
        print(f"WARNING: real_confirmed_ratio={ratio:.2%} < {REAL_CONFIRMED_RATIO_WARN_THRESHOLD:.0%}")  # noqa: T201


if __name__ == "__main__":
    main()
