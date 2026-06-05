"""Release B dry-run JSONL ログ監査."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict

import pandas as pd

from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.logging_store import REQUIRED_LOG_FIELDS, read_all_events

SYNTHETIC_TEST_RACE_IDS: frozenset[str] = frozenset({"r0001", "__rollback__"})
PRODUCTION_PORTFOLIO_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
FRONTEND_LABELS = Path("frontend/src/constants/release-b-experimental-labels.ts")


class LogCheckResult(TypedDict):
    check_id: str
    pass_: bool
    detail: str
    count: int


@dataclass(frozen=True)
class LogReviewThresholds:
    """ログ監査の閾値."""

    min_events: int = 4
    min_observation_hours: float = 24.0
    min_distinct_race_dates: int = 1
    max_exact_duplicates: int = 0
    max_synthetic_race_fraction: float = 0.2
    require_rollback_event: bool = True
    require_post_rollback_no_bet: bool = True


def _file_sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _horse_count(batch: list[dict[str, Any]]) -> int:
    return sum(1 for e in batch if int(e.get("horse_number", 0)) > 0)


def _event_batches(events: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """同一 evaluate 呼び出し単位でイベントを束ねる (top2 = 最大 2 頭)."""
    if not events:
        return []
    sorted_events = sorted(events, key=lambda e: str(e.get("timestamp_utc", "")))
    batches: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = [sorted_events[0]]
    for event in sorted_events[1:]:
        prev_ts = _parse_ts(str(current[-1].get("timestamp_utc", datetime.now(UTC).isoformat())))
        cur_ts = _parse_ts(str(event.get("timestamp_utc", datetime.now(UTC).isoformat())))
        same_race = event.get("race_id") == current[-1].get("race_id")
        close_in_time = (cur_ts - prev_ts).total_seconds() <= 0.05
        batch_full = _horse_count(current) >= DEFAULT_CONTRACT.top_k_per_race
        if same_race and close_in_time and not batch_full:
            current.append(event)
        else:
            batches.append(current)
            current = [event]
    batches.append(current)
    return batches


def audit_log_completeness(events: list[dict[str, Any]]) -> LogCheckResult:
    """21 必須項目の欠損を数える."""
    missing_rows = 0
    for event in events:
        if any(field not in event for field in REQUIRED_LOG_FIELDS):
            missing_rows += 1
    return {
        "check_id": "logging_field_completeness",
        "pass_": missing_rows == 0,
        "detail": f"missing_rows={missing_rows}",
        "count": missing_rows,
    }


def audit_admin_only_scope(events: list[dict[str, Any]]) -> LogCheckResult:
    """admin-only スコープ違反を数える."""
    violations = 0
    for event in events:
        scope = str(event.get("release_scope_label", ""))
        if scope != RELEASE_SCOPE:
            violations += 1
        candidate = event.get("candidate_id")
        if candidate is not None and candidate != CANDIDATE_ID:
            violations += 1
    return {
        "check_id": "admin_only_scope",
        "pass_": violations == 0,
        "detail": f"scope_violations={violations}",
        "count": violations,
    }


def audit_dry_run_forced(events: list[dict[str, Any]]) -> LogCheckResult:
    """real_betting 相当のログが無いことを確認する."""
    violations = 0
    for event in events:
        dry_run = event.get("dry_run")
        if dry_run is not True:
            violations += 1
        if event.get("event_type") == "purchase_submitted":
            violations += 1
        if event.get("is_purchase") is True and dry_run is not True:
            violations += 1
    return {
        "check_id": "dry_run_forced",
        "pass_": violations == 0,
        "detail": f"real_betting_violations={violations}",
        "count": violations,
    }


def audit_top2_per_race(events: list[dict[str, Any]]) -> LogCheckResult:
    """top2_per_race の候補数を確認する."""
    violations = 0
    for batch in _event_batches(events):
        race_id = str(batch[0].get("race_id", ""))
        if race_id == "__rollback__":
            continue
        horse_events = [e for e in batch if int(e.get("horse_number", 0)) > 0]
        if len(horse_events) > DEFAULT_CONTRACT.top_k_per_race:
            violations += 1
    return {
        "check_id": "top2_per_race",
        "pass_": violations == 0,
        "detail": f"over_topk_batches={violations}",
        "count": violations,
    }


def audit_no_bet_recording(events: list[dict[str, Any]]) -> LogCheckResult:
    """no-bet / skip 理由が記録されていること."""
    violations = 0
    for event in events:
        if event.get("is_purchase") is True:
            continue
        event_type = str(event.get("event_type", ""))
        if event_type not in {"no_bet_decision", "recommendation_generated", "rollback_triggered"}:
            violations += 1
    return {
        "check_id": "no_bet_recording",
        "pass_": violations == 0,
        "detail": f"invalid_no_bet_types={violations}",
        "count": violations,
    }


def audit_exact_duplicates(events: list[dict[str, Any]]) -> LogCheckResult:
    """race / horse / timestamp の完全一致重複を数える."""
    seen: set[tuple[str, int, str]] = set()
    duplicates = 0
    for event in events:
        key = (
            str(event.get("race_id", "")),
            int(event.get("horse_number", 0)),
            str(event.get("timestamp_utc", "")),
        )
        if key in seen:
            duplicates += 1
        seen.add(key)
    return {
        "check_id": "exact_duplicate_events",
        "pass_": duplicates <= 0,
        "detail": f"exact_duplicates={duplicates}",
        "count": duplicates,
    }


def audit_budget_guard(events: list[dict[str, Any]]) -> LogCheckResult:
    """日次上限と購入単価の整合を確認する."""
    violations = 0
    for event in events:
        daily = int(event.get("daily_stake_cumulative_jpy", 0))
        if daily > DEFAULT_CONTRACT.max_stake_per_day_jpy:
            violations += 1
        bet = int(event.get("bet_amount_jpy", 0))
        if event.get("is_purchase") is True:
            if bet > DEFAULT_CONTRACT.stake_per_ticket_jpy:
                violations += 1
            if bet > DEFAULT_CONTRACT.max_stake_per_race_jpy:
                violations += 1
    for batch in _event_batches(events):
        race_bet = sum(int(e.get("bet_amount_jpy", 0)) for e in batch if e.get("is_purchase") is True)
        if race_bet > DEFAULT_CONTRACT.max_stake_per_race_jpy:
            violations += 1
    return {
        "check_id": "budget_guard",
        "pass_": violations == 0,
        "detail": f"budget_violations={violations}",
        "count": violations,
    }


def audit_observation_period(
    events: list[dict[str, Any]],
    *,
    thresholds: LogReviewThresholds,
) -> LogCheckResult:
    """監査に必要な観測期間があること."""
    if not events:
        return {
            "check_id": "observation_period",
            "pass_": False,
            "detail": "no_events",
            "count": 0,
        }
    timestamps = [_parse_ts(str(e.get("timestamp_utc", datetime.now(UTC).isoformat()))) for e in events]
    span_hours = (max(timestamps) - min(timestamps)).total_seconds() / 3600.0
    race_dates = {str(e.get("race_date", "")) for e in events if e.get("race_date")}
    synthetic = sum(1 for e in events if str(e.get("race_id", "")) in SYNTHETIC_TEST_RACE_IDS)
    synthetic_fraction = synthetic / len(events)
    ok = (
        len(events) >= thresholds.min_events
        and span_hours >= thresholds.min_observation_hours
        and len(race_dates) >= thresholds.min_distinct_race_dates
        and synthetic_fraction <= thresholds.max_synthetic_race_fraction
    )
    return {
        "check_id": "observation_period",
        "pass_": ok,
        "detail": (
            f"events={len(events)} span_hours={span_hours:.2f} "
            f"race_dates={len(race_dates)} synthetic_fraction={synthetic_fraction:.2f}"
        ),
        "count": len(events),
    }


def audit_rollback_behavior(
    events: list[dict[str, Any]],
    *,
    thresholds: LogReviewThresholds,
) -> LogCheckResult:
    """rollback イベントと停止ログがあること."""
    rollback_events = [e for e in events if e.get("event_type") == "rollback_triggered"]
    activated = [e for e in rollback_events if e.get("skip_rule_id") == "rollback_switch"]
    if thresholds.require_rollback_event and not activated:
        return {
            "check_id": "rollback_behavior",
            "pass_": False,
            "detail": "rollback_triggered_missing",
            "count": 0,
        }
    if not thresholds.require_post_rollback_no_bet:
        return {
            "check_id": "rollback_behavior",
            "pass_": True,
            "detail": f"rollback_events={len(rollback_events)}",
            "count": len(rollback_events),
        }
    if not activated:
        return {
            "check_id": "rollback_behavior",
            "pass_": False,
            "detail": "rollback_activation_missing",
            "count": 0,
        }
    rollback_ts = _parse_ts(str(activated[-1].get("timestamp_utc", datetime.now(UTC).isoformat())))
    post_events = [
        e
        for e in events
        if _parse_ts(str(e.get("timestamp_utc", datetime.now(UTC).isoformat()))) > rollback_ts
        and int(e.get("horse_number", 0)) > 0
    ]
    if not post_events:
        return {
            "check_id": "rollback_behavior",
            "pass_": len(activated) > 0,
            "detail": "rollback_logged_no_post_evaluate",
            "count": len(rollback_events),
        }
    post_no_bet = all(e.get("is_purchase") is not True for e in post_events)
    return {
        "check_id": "rollback_behavior",
        "pass_": post_no_bet,
        "detail": f"rollback_events={len(rollback_events)} post_no_bet={post_no_bet}",
        "count": len(rollback_events),
    }


def audit_production_isolation(
    *,
    baseline_sha256: str,
) -> LogCheckResult:
    """本番 TOML が activation 時から変化していないこと."""
    current = _file_sha256(PRODUCTION_PORTFOLIO_TOML)
    unchanged = bool(baseline_sha256) and current == baseline_sha256
    return {
        "check_id": "production_toml_unchanged",
        "pass_": unchanged,
        "detail": f"baseline={baseline_sha256[:16]} current={current[:16]}",
        "count": 0 if unchanged else 1,
    }


def audit_ui_labels() -> LogCheckResult:
    """experimental / research / admin-only ラベル定義があること."""
    if not FRONTEND_LABELS.is_file():
        return {
            "check_id": "ui_labels",
            "pass_": False,
            "detail": "labels_file_missing",
            "count": 1,
        }
    text = FRONTEND_LABELS.read_text(encoding="utf-8")
    ok = "Experimental" in text and "研究" in text and "管理者限定" in text and "正式本番モデルではありません" in text
    return {
        "check_id": "ui_labels",
        "pass_": ok,
        "detail": "experimental_research_admin_only",
        "count": 0 if ok else 1,
    }


def audit_policy_consistency(events: list[dict[str, Any]]) -> LogCheckResult:
    """候補と policy が正本どおりであること."""
    violations = 0
    for event in events:
        candidate = event.get("candidate_id")
        policy = event.get("policy_id")
        if candidate is not None and candidate != CANDIDATE_ID:
            violations += 1
        if policy is not None and policy != POLICY_ID:
            violations += 1
    return {
        "check_id": "policy_consistency",
        "pass_": violations == 0,
        "detail": f"policy_violations={violations}",
        "count": violations,
    }


def summarize_log_events(events: list[dict[str, Any]]) -> dict[str, object]:
    """ログ概要統計."""
    if not events:
        return {"event_count": 0}
    timestamps = [_parse_ts(str(e.get("timestamp_utc", datetime.now(UTC).isoformat()))) for e in events]
    df = pd.DataFrame(events)
    return {
        "event_count": len(events),
        "first_timestamp_utc": min(timestamps).isoformat(),
        "last_timestamp_utc": max(timestamps).isoformat(),
        "observation_span_hours": (max(timestamps) - min(timestamps)).total_seconds() / 3600.0,
        "distinct_race_dates": int(df["race_date"].nunique()) if "race_date" in df.columns else 0,
        "distinct_race_ids": int(df["race_id"].nunique()) if "race_id" in df.columns else 0,
        "purchase_events": int((df["is_purchase"] == True).sum()) if "is_purchase" in df.columns else 0,  # noqa: E712
        "no_bet_events": int((df["is_purchase"] == False).sum()) if "is_purchase" in df.columns else 0,  # noqa: E712
        "event_types": df["event_type"].value_counts().to_dict() if "event_type" in df.columns else {},
    }


def run_log_review(
    *,
    log_path: Path,
    baseline_production_toml_sha256: str,
    thresholds: LogReviewThresholds | None = None,
) -> dict[str, object]:
    """JSONL ログ監査を実行する."""
    limits = thresholds or LogReviewThresholds()
    events = read_all_events(path=log_path)
    checks: list[LogCheckResult] = [
        audit_observation_period(events, thresholds=limits),
        audit_admin_only_scope(events),
        audit_dry_run_forced(events),
        audit_policy_consistency(events),
        audit_top2_per_race(events),
        audit_no_bet_recording(events),
        audit_log_completeness(events),
        audit_exact_duplicates(events),
        audit_budget_guard(events),
        audit_rollback_behavior(events, thresholds=limits),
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
            "min_events": limits.min_events,
            "min_observation_hours": limits.min_observation_hours,
            "min_distinct_race_dates": limits.min_distinct_race_dates,
            "max_synthetic_race_fraction": limits.max_synthetic_race_fraction,
        },
        "log_path": str(log_path),
        "event_count": len(events),
    }
