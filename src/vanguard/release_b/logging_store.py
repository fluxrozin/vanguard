"""Release B experimental イベントログ (JSONL)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from vanguard.release_b.contract import DEFAULT_CONTRACT, RELEASE_SCOPE

REQUIRED_EVENT_TYPES: tuple[str, ...] = (
    "recommendation_generated",
    "no_bet_decision",
    "purchase_submitted",
    "purchase_result",
    "daily_review_snapshot",
    "rollback_triggered",
)

REQUIRED_LOG_FIELDS: tuple[str, ...] = (
    "timestamp_utc",
    "event_type",
    "race_id",
    "race_date",
    "candidate_id",
    "policy_id",
    "horse_number",
    "detection_score_raw",
    "calibrated_score",
    "pre_race_odds_t6",
    "pre_race_popularity_t6",
    "skip_rule_id",
    "skip_reason",
    "bet_type",
    "bet_amount_jpy",
    "is_purchase",
    "is_hit",
    "payout_jpy",
    "profit_jpy",
    "daily_stake_cumulative_jpy",
    "equity_jpy",
    "release_scope_label",
)


def default_log_path() -> Path:
    from vanguard.config import settings_api

    return settings_api.release_b_event_log_path


def append_release_b_event(
    event: dict[str, Any],
    *,
    path: Path | None = None,
) -> Path:
    """JSONL に 1 イベントを追記する."""
    target = path or default_log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "candidate_id": DEFAULT_CONTRACT.candidate_id,
        "policy_id": DEFAULT_CONTRACT.policy_id,
        "release_scope_label": RELEASE_SCOPE,
        **event,
    }
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    return target


def read_recent_events(*, limit: int = 50, path: Path | None = None) -> list[dict[str, Any]]:
    """直近イベントを読み込む."""
    all_events = read_all_events(path=path)
    return all_events[-limit:]


def read_all_events(*, path: Path | None = None) -> list[dict[str, Any]]:
    """JSONL 全イベントを読み込む."""
    target = path or default_log_path()
    if not target.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows
