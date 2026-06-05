"""Release B ログ監査の単体テスト."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from vanguard.analysis.object_coercion import as_dict, as_list
from vanguard.release_b.contract import CANDIDATE_ID, DEFAULT_CONTRACT, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.log_review import LogReviewThresholds, run_log_review


def _base_event(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "event_type": "recommendation_generated",
        "race_id": "202605010811",
        "race_date": "2026-05-10",
        "candidate_id": CANDIDATE_ID,
        "policy_id": POLICY_ID,
        "horse_number": 1,
        "detection_score_raw": 0.9,
        "calibrated_score": 0.2,
        "pre_race_odds_t6": 5.0,
        "pre_race_popularity_t6": 1,
        "skip_rule_id": None,
        "skip_reason": None,
        "bet_type": "win",
        "bet_amount_jpy": 100,
        "is_purchase": True,
        "is_hit": None,
        "payout_jpy": None,
        "profit_jpy": None,
        "daily_stake_cumulative_jpy": 100,
        "equity_jpy": 100000,
        "release_scope_label": RELEASE_SCOPE,
        "dry_run": True,
    }
    row.update(overrides)
    return row


def _write_log(path: Path, events: list[dict[str, object]]) -> None:
    path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")


def test_run_log_review_passes_with_clean_fixture(tmp_path: Path) -> None:
    """整合したログは PASS になること."""
    start = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    events = [
        _base_event(
            timestamp_utc=(start + timedelta(hours=i * 8, seconds=i)).isoformat(),
            horse_number=1 if i % 2 == 0 else 2,
            is_purchase=i < 2,
            bet_amount_jpy=100 if i < 2 else 0,
            event_type="recommendation_generated" if i < 2 else "no_bet_decision",
        )
        for i in range(4)
    ]
    events.append(
        _base_event(
            timestamp_utc=(start + timedelta(hours=30)).isoformat(),
            race_id="__rollback__",
            horse_number=0,
            event_type="rollback_triggered",
            skip_rule_id="rollback_switch",
            skip_reason="rollback activated",
            bet_type="none",
            bet_amount_jpy=0,
            is_purchase=False,
        )
    )
    events.append(
        _base_event(
            timestamp_utc=(start + timedelta(hours=30, seconds=5)).isoformat(),
            event_type="no_bet_decision",
            is_purchase=False,
            bet_amount_jpy=0,
            horse_number=1,
        )
    )
    log_path = tmp_path / "events.jsonl"
    _write_log(log_path, events)
    result = run_log_review(
        log_path=log_path,
        baseline_production_toml_sha256="a6acc300e80a6a51cc23e75e970e15b052f4fdaad2e6f18afb6f9ea4ad76fca3",
        thresholds=LogReviewThresholds(
            min_observation_hours=24.0,
            max_synthetic_race_fraction=0.2,
            require_post_rollback_no_bet=True,
        ),
    )
    assert result["verdict"] == "PASS"


def test_run_log_review_fails_on_dry_run_violation(tmp_path: Path) -> None:
    """dry_run=false は NG になること."""
    events = [_base_event(dry_run=False)]
    log_path = tmp_path / "events.jsonl"
    _write_log(log_path, events)
    result = run_log_review(
        log_path=log_path,
        baseline_production_toml_sha256="a6acc300e80a6a51cc23e75e970e15b052f4fdaad2e6f18afb6f9ea4ad76fca3",
        thresholds=LogReviewThresholds(min_observation_hours=0, max_synthetic_race_fraction=1.0),
    )
    assert result["verdict"] == "NG"
    checks = {str(as_dict(c).get("check_id")): as_dict(c) for c in as_list(result["checks"])}
    assert checks["dry_run_forced"]["pass_"] is False


def test_run_log_review_fails_on_budget_violation(tmp_path: Path) -> None:
    """日次上限超過は NG になること."""
    events = [
        _base_event(
            daily_stake_cumulative_jpy=DEFAULT_CONTRACT.max_stake_per_day_jpy + 1,
            is_purchase=True,
        )
    ]
    log_path = tmp_path / "events.jsonl"
    _write_log(log_path, events)
    result = run_log_review(
        log_path=log_path,
        baseline_production_toml_sha256="a6acc300e80a6a51cc23e75e970e15b052f4fdaad2e6f18afb6f9ea4ad76fca3",
        thresholds=LogReviewThresholds(min_observation_hours=0, max_synthetic_race_fraction=1.0),
    )
    checks = {str(as_dict(c).get("check_id")): as_dict(c) for c in as_list(result["checks"])}
    assert checks["budget_guard"]["pass_"] is False
