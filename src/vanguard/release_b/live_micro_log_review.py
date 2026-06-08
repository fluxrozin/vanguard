"""Release B live micro 手動購入ログ監査."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from vanguard.analysis.object_coercion import as_int
from vanguard.release_b.log_review import (
    LogCheckResult,
    audit_admin_only_scope,
    audit_budget_guard,
    audit_exact_duplicates,
    audit_log_completeness,
    audit_policy_consistency,
    audit_production_isolation,
    audit_top2_per_race,
    audit_ui_labels,
    summarize_log_events,
)
from vanguard.release_b.logging_store import read_all_events


@dataclass(frozen=True)
class LiveMicroLogReviewThresholds:
    """live micro ログ監査の閾値."""

    min_manual_purchase_pairs: int = 1
    min_evaluate_events: int = 1


def audit_manual_purchase_pairs(events: list[dict[str, object]]) -> LogCheckResult:
    """submitted / result のペアが記録されていること."""
    submitted = {
        (str(e.get("race_id", "")), as_int(e.get("horse_number", 0)))
        for e in events
        if e.get("event_type") == "purchase_submitted"
    }
    results = {
        (str(e.get("race_id", "")), as_int(e.get("horse_number", 0)))
        for e in events
        if e.get("event_type") == "purchase_result"
    }
    pairs = submitted & results
    ok = len(pairs) >= 1
    return {
        "check_id": "manual_purchase_pairs",
        "pass_": ok,
        "detail": f"submitted={len(submitted)} result={len(results)} pairs={len(pairs)}",
        "count": len(pairs),
    }


def audit_evaluate_dry_run_only(events: list[dict[str, object]]) -> LogCheckResult:
    """evaluate 由来イベントは dry-run 固定であること."""
    violations = 0
    for event in events:
        event_type = str(event.get("event_type", ""))
        if event_type not in {"recommendation_generated", "no_bet_decision"}:
            continue
        if event.get("dry_run") is not True:
            violations += 1
    return {
        "check_id": "evaluate_dry_run_only",
        "pass_": violations == 0,
        "detail": f"evaluate_not_dry_run={violations}",
        "count": violations,
    }


def audit_manual_purchase_not_automated(events: list[dict[str, object]]) -> LogCheckResult:
    """手動購入ログは purchase_* イベントとして記録されること."""
    violations = 0
    for event in events:
        event_type = str(event.get("event_type", ""))
        if event_type not in {"purchase_submitted", "purchase_result"}:
            continue
        if event.get("dry_run") is True:
            violations += 1
        if event_type == "purchase_submitted" and event.get("is_purchase") is not True:
            violations += 1
    return {
        "check_id": "manual_purchase_not_automated",
        "pass_": violations == 0,
        "detail": f"manual_purchase_violations={violations}",
        "count": violations,
    }


def audit_live_micro_event_presence(
    events: list[dict[str, object]],
    *,
    thresholds: LiveMicroLogReviewThresholds,
) -> LogCheckResult:
    """live micro 運用に必要なイベント種別が存在すること."""
    evaluate_count = sum(
        1 for e in events if str(e.get("event_type", "")) in {"recommendation_generated", "no_bet_decision"}
    )
    pair_check = audit_manual_purchase_pairs(events)
    ok = evaluate_count >= thresholds.min_evaluate_events and pair_check["pass_"]
    return {
        "check_id": "live_micro_event_presence",
        "pass_": ok,
        "detail": f"evaluate_events={evaluate_count} {pair_check['detail']}",
        "count": evaluate_count,
    }


def run_live_micro_log_review_events(
    events: list[dict[str, object]],
    *,
    baseline_production_toml_sha256: str,
    thresholds: LiveMicroLogReviewThresholds | None = None,
    log_path: str = "",
    race_date_window: str | None = None,
) -> dict[str, object]:
    """イベント列に対して live micro ログ監査を実行する."""
    limits = thresholds or LiveMicroLogReviewThresholds()
    checks: list[LogCheckResult] = [
        audit_live_micro_event_presence(events, thresholds=limits),
        audit_manual_purchase_pairs(events),
        audit_evaluate_dry_run_only(events),
        audit_manual_purchase_not_automated(events),
        audit_admin_only_scope(events),
        audit_policy_consistency(events),
        audit_top2_per_race(events),
        audit_log_completeness(events),
        audit_exact_duplicates(events),
        audit_budget_guard(events),
        audit_production_isolation(baseline_sha256=baseline_production_toml_sha256),
        audit_ui_labels(),
    ]
    all_pass = all(c["pass_"] for c in checks)
    return {
        "verdict": "PASS" if all_pass else "NG",
        "all_pass": all_pass,
        "checks": checks,
        "summary": summarize_log_events(events),
        "thresholds": {
            "min_manual_purchase_pairs": limits.min_manual_purchase_pairs,
            "min_evaluate_events": limits.min_evaluate_events,
        },
        "log_path": log_path,
        "race_date_window": race_date_window,
        "event_count": len(events),
    }


def run_live_micro_log_review(
    *,
    log_path: Path,
    baseline_production_toml_sha256: str,
    thresholds: LiveMicroLogReviewThresholds | None = None,
    race_date: str | None = None,
) -> dict[str, object]:
    """live micro JSONL ログ監査を実行する."""
    events = read_all_events(path=log_path)
    if race_date is not None:
        events = [event for event in events if str(event.get("race_date", "")) == race_date]
    return run_live_micro_log_review_events(
        events,
        baseline_production_toml_sha256=baseline_production_toml_sha256,
        thresholds=thresholds,
        log_path=str(log_path),
        race_date_window=race_date,
    )
