"""MVP週次監査サマリを集計・保存する."""

from __future__ import annotations

import argparse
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
    return parser.parse_args()


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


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

    traceability = weekly_summary.get("traceability")
    if not isinstance(traceability, dict):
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
    best = run_meta.get("best_scenario", {})
    n_bets = int(best.get("n_bets", 0))
    max_drawdown = float(best.get("max_drawdown", 0.0))
    roi_proxy_corrected = float(run_meta.get("best_roi_proxy_corrected", 0.0))
    source = "run_meta.best_scenario"

    metrics_t30 = correction_summary.get("metrics_t30")
    if isinstance(metrics_t30, dict):
        if "n_bets" in metrics_t30:
            n_bets = int(metrics_t30["n_bets"])
        if "max_drawdown" in metrics_t30:
            max_drawdown = float(metrics_t30["max_drawdown"])
        if "roi" in metrics_t30:
            roi_proxy_corrected = float(metrics_t30["roi"]) * float(cf_ref)
            source = "correction_summary.metrics_t30"
            return n_bets, roi_proxy_corrected, max_drawdown, source

    if "roi_t30_overlap" in correction_summary:
        roi_proxy_corrected = float(correction_summary["roi_t30_overlap"]) * float(cf_ref)
        source = "correction_summary.roi_t30_overlap"

    return n_bets, roi_proxy_corrected, max_drawdown, source


REAL_CONFIRMED_RATIO_WARN_THRESHOLD = 0.8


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
        impact = float(row.get("slippage_impact_band", 0.0))
        row_bets = int(row.get("n_bets", 0))
        n_bets_total += row_bets
        impacts.append((band, impact))
        real_ratio = float(row.get("real_confirmed_ratio", 0.0))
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


def main() -> None:
    args = _parse_args()
    run_meta_path = Path(args.run_meta_path)
    correction_summary_path = Path(args.correction_summary_path)
    output_dir = Path(args.output_dir)
    progress_path = Path(args.progress_path)

    output_dir.mkdir(parents=True, exist_ok=True)
    progress_path.parent.mkdir(parents=True, exist_ok=True)

    run_meta = _load_json(run_meta_path)
    correction_summary = _load_json(correction_summary_path)
    predictions_path_override = Path(args.predictions_path) if args.predictions_path else None

    n_bets, roi_proxy_corrected, max_drawdown, metrics_source = _extract_weekly_metrics(
        run_meta=run_meta,
        correction_summary=correction_summary,
        cf_ref=float(args.cf_ref),
    )
    cf_value = float(correction_summary["correction_factor_conservative"])
    ratio_days_used = int(correction_summary["ratio_days_used"])
    drift_rate = abs(cf_value - float(args.cf_ref)) / float(args.cf_ref)
    traceability = _build_traceability(
        week_label=args.week_label,
        run_meta=run_meta,
        correction_summary=correction_summary,
        run_meta_path=run_meta_path,
        predictions_path_override=predictions_path_override,
    )

    drift_status = _drift_status(drift_rate)
    operation_recommendation = _build_operation_recommendation(
        drift_status=drift_status,
        warn_bet_size_scale=float(args.warn_bet_size_scale),
        stop_bet_size_scale=float(args.stop_bet_size_scale),
    )
    slippage_band_monitoring = _extract_slippage_band_monitoring(correction_summary)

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
        "operation_recommendation": operation_recommendation,
        "metrics_source": metrics_source,
        "slippage_band_monitoring": slippage_band_monitoring,
    }
    eligible, reason = _is_cg1_count_eligible(weekly_summary)
    weekly_summary["cg1_count_eligible"] = eligible
    weekly_summary["cg1_count_exclusion_reason"] = reason
    weekly_path = output_dir / f"{args.week_label}.json"
    weekly_path.write_text(json.dumps(weekly_summary, ensure_ascii=False, indent=2), encoding="utf-8")

    progress = _load_json(progress_path) if progress_path.exists() else {"entries": []}
    entries = [e for e in progress.get("entries", []) if e.get("week_label") != args.week_label]
    entries.append(weekly_summary)
    entries_sorted = sorted(entries, key=lambda e: str(e.get("week_label", "")))

    cumulative_n_bets = sum(int(e["n_bets"]) for e in entries_sorted if bool(e.get("cg1_count_eligible")))
    progress_out = {
        "generated_at": datetime.now(UTC).isoformat(),
        "cg1_target_n_bets": 300,
        "cg1_cumulative_n_bets": cumulative_n_bets,
        "cg1_progress_rate": cumulative_n_bets / 300.0,
        "entries": entries_sorted,
    }
    progress_path.write_text(json.dumps(progress_out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"weekly_summary: {weekly_path}")  # noqa: T201
    print(f"progress: {progress_path}")  # noqa: T201
    print(f"cg1_cumulative_n_bets: {cumulative_n_bets}")  # noqa: T201
    print(f"latest_cf_drift_rate: {drift_rate:.4%}")  # noqa: T201
    print(f"latest_cf_drift_status: {drift_status}")  # noqa: T201
    print(f"recommended_action: {operation_recommendation['action']}")  # noqa: T201
    if slippage_band_monitoring and slippage_band_monitoring.get("real_confirmed_ratio_warn"):
        ratio = slippage_band_monitoring["overall_real_confirmed_ratio"]
        print(f"WARNING: real_confirmed_ratio={ratio:.2%} < {REAL_CONFIRMED_RATIO_WARN_THRESHOLD:.0%}")  # noqa: T201


if __name__ == "__main__":
    main()
