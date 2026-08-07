#!/usr/bin/env python3
"""既存 mvp_weekly JSON の guardrail を週ローカルへパッチし、rollback 推奨を再計算する."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any, cast

import structlog

from vanguard.analysis.week_local_guardrail import build_guardrail_monitoring_for_week

logger = structlog.get_logger()

DEFAULT_WEEKS = [f"2026w{w:02d}" for w in range(22, 31)]
MVP_DIR = Path("artifacts/monitoring/mvp_weekly")
PROGRESS_PATH = MVP_DIR / "progress.json"


def _load_mvp_weekly_summary() -> ModuleType:
    path = Path("scripts/mvp_weekly_summary.py")
    spec = importlib.util.spec_from_file_location("mvp_weekly_summary_backfill", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("mvp_weekly_summary をロードできない")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _as_dict(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return cast(dict[str, Any], value)
    return {}


def _patch_week_guardrail(week_label: str, weekly: dict[str, Any]) -> dict[str, Any]:
    run_meta = Path(str(weekly.get("run_meta_path", "")))
    monitoring = build_guardrail_monitoring_for_week(run_meta_path=run_meta, week_label=week_label)
    weekly["guardrail_monitoring"] = monitoring
    weekly["guardrail_triggered"] = bool(monitoring.get("guardrail_triggered", False))
    weekly["guardrail_reasons"] = str(monitoring.get("guardrail_reasons", ""))
    return weekly


def _recompute_recommendations(
    *,
    module: ModuleType,
    week_label: str,
    weekly: dict[str, Any],
    entries_sorted: list[dict[str, Any]],
) -> dict[str, Any]:
    entries_for_recommendation = module._filter_entries_up_to_target_week(
        entries_sorted=entries_sorted,
        target_week_label=week_label,
    )
    no_bet_rec = module._build_no_bet_recommendation(
        entries_sorted=entries_for_recommendation,
        weekly_summary=weekly,
    )
    rollback_rec = module._build_rollback_recommendation(entries_sorted=entries_for_recommendation)
    drift_status = str(weekly.get("cf_drift_status", "ok"))
    drift_rec = module._build_operation_recommendation(
        drift_status=drift_status,
        warn_bet_size_scale=0.5,
        stop_bet_size_scale=0.0,
    )

    merged = module._merge_operation_recommendation(
        drift_recommendation=drift_rec,
        rollback_recommendation=rollback_rec,
        no_bet_recommendation=no_bet_rec,
    )
    weekly["operation_recommendation"] = merged
    weekly["rollback_status"] = rollback_rec.get("status")
    weekly["rollback_reason"] = rollback_rec.get("reason")
    weekly["rollback_consecutive_roi_lt_1_weeks"] = rollback_rec.get("consecutive_roi_lt_1_weeks")
    weekly["rollback_consecutive_guardrail_weeks"] = rollback_rec.get("consecutive_guardrail_weeks")
    weekly["no_bet_status"] = no_bet_rec.get("status")
    weekly["no_bet_status_reason"] = no_bet_rec.get("reason")
    weekly["no_bet_warn_streak_weeks"] = no_bet_rec.get("warn_streak_weeks")
    weekly["no_bet_stop_streak_weeks"] = no_bet_rec.get("stop_streak_weeks")
    weekly["no_bet_warn_streak_weeks_by_bet_type"] = no_bet_rec.get("warn_streak_weeks_by_bet_type")
    weekly["no_bet_stop_streak_weeks_by_bet_type"] = no_bet_rec.get("stop_streak_weeks_by_bet_type")
    weekly["no_bet_warn_bet_types"] = no_bet_rec.get("warn_bet_types")
    weekly["no_bet_stop_bet_types"] = no_bet_rec.get("stop_bet_types")
    weekly["non_stop_recommendation_streak_weeks"] = module._count_recent_non_stop_recommendation_streak(
        entries_sorted=entries_for_recommendation
    )
    return weekly


def main() -> None:
    parser = argparse.ArgumentParser(description="mvp_weekly guardrail 週ローカル・バックフィル")
    parser.add_argument("--weeks", nargs="+", default=DEFAULT_WEEKS)
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("artifacts/monitoring/guardrail_streak_diagnosis/a1_backfill_20260730.json"),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    module = _load_mvp_weekly_summary()
    results: list[dict[str, Any]] = []

    # 1) 全対象週の guardrail をパッチ(progress も後で同期)
    patched: dict[str, dict[str, Any]] = {}
    for week_label in args.weeks:
        path = MVP_DIR / f"{week_label}.json"
        if not path.is_file():
            results.append({"week_label": week_label, "status": "skip", "reason": "missing"})
            continue
        weekly = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
        before = {
            "action": _as_dict(weekly.get("operation_recommendation")).get("action"),
            "guardrail_triggered": bool(weekly.get("guardrail_triggered", False)),
            "rollback_reason": weekly.get("rollback_reason"),
            "rollback_consecutive_guardrail_weeks": weekly.get("rollback_consecutive_guardrail_weeks"),
            "no_bet_status": weekly.get("no_bet_status"),
        }
        weekly = _patch_week_guardrail(week_label, weekly)
        patched[week_label] = weekly
        results.append(
            {
                "week_label": week_label,
                "status": "patched",
                "before": before,
                "scope": _as_dict(weekly.get("guardrail_monitoring")).get("scope"),
                "week_local": _as_dict(_as_dict(weekly.get("guardrail_monitoring")).get("week_local")),
            }
        )

    # 2) progress を読み、パッチ済み週で置換して古い順に推奨再計算
    progress = {"entries": []}
    if PROGRESS_PATH.is_file():
        progress = cast(dict[str, Any], json.loads(PROGRESS_PATH.read_text(encoding="utf-8")))
    raw_entries = progress.get("entries", [])
    entries: list[dict[str, Any]] = []
    if isinstance(raw_entries, list):
        for raw in raw_entries:
            entry = _as_dict(raw)
            label = str(entry.get("week_label", ""))
            if label in patched:
                entries.append(patched[label])
            elif entry:
                entries.append(entry)
    # progress に無いパッチ週を追加
    existing_labels = {str(e.get("week_label", "")) for e in entries}
    for label, weekly in patched.items():
        if label not in existing_labels:
            entries.append(weekly)
    entries_sorted = sorted(entries, key=lambda e: str(e.get("week_label", "")))

    for week_label in args.weeks:
        if week_label not in patched:
            continue
        weekly = patched[week_label]
        # entries_sorted 内の当該週を最新パッチに置換してから再計算
        entries_sorted = [weekly if str(e.get("week_label", "")) == week_label else e for e in entries_sorted]
        weekly = _recompute_recommendations(
            module=module,
            week_label=week_label,
            weekly=weekly,
            entries_sorted=entries_sorted,
        )
        patched[week_label] = weekly
        entries_sorted = [weekly if str(e.get("week_label", "")) == week_label else e for e in entries_sorted]
        for item in results:
            if item.get("week_label") == week_label and item.get("status") == "patched":
                item["after"] = {
                    "action": _as_dict(weekly.get("operation_recommendation")).get("action"),
                    "guardrail_triggered": bool(weekly.get("guardrail_triggered", False)),
                    "rollback_reason": weekly.get("rollback_reason"),
                    "rollback_consecutive_guardrail_weeks": weekly.get("rollback_consecutive_guardrail_weeks"),
                    "no_bet_status": weekly.get("no_bet_status"),
                    "no_bet_status_reason": weekly.get("no_bet_status_reason"),
                }
                item["status"] = "ok"

    if not args.dry_run:
        for week_label, weekly in patched.items():
            path = MVP_DIR / f"{week_label}.json"
            path.write_text(json.dumps(weekly, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        progress_out = {
            "entries": entries_sorted,
            "generated_at_note": "a1_week_local_guardrail_backfill_20260730",
        }
        # 既存 progress の他キーを維持
        for key, value in progress.items():
            if key != "entries":
                progress_out[key] = value
        progress_out["entries"] = entries_sorted
        PROGRESS_PATH.write_text(json.dumps(progress_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    payload = {"dry_run": bool(args.dry_run), "weeks": args.weeks, "results": results}
    args.output_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("a1_backfill_complete", output=str(args.output_json), dry_run=bool(args.dry_run))


if __name__ == "__main__":
    main()
