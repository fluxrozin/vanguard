"""Phase T Release B dry-run log review gate の単体テスト."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pytest_mock import MockerFixture
from tests.unit.release_b.toml_sha_support import (
    DRY_RUN_ACTIVATION_JSON,
    dry_run_activation_json_with_current_toml,
)

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_release_b_dry_run_log_review import (
    evaluate_log_review_gate,
    run_phase_t_release_b_dry_run_log_review,
    verify_activation_prerequisite,
)
from vanguard.release_b.contract import CANDIDATE_ID, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.log_review import LogReviewThresholds


def _event(**overrides: object) -> dict[str, object]:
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


def test_verify_activation_prerequisite_ok() -> None:
    """activation 前提が満たされていること."""
    result = verify_activation_prerequisite()
    assert result["ok"] is True
    assert result.get("runtime_source") in {"runtime_file", "evidence_snapshot"}


def test_evaluate_log_review_gate_blocked_on_ng() -> None:
    """review NG なら live readiness は blocked."""
    gate = evaluate_log_review_gate(
        {"verdict": "NG"},
        prerequisite={"ok": True},
    )
    assert gate["dry_run_log_review"] == "NG"
    assert gate["live_micro_experiment_readiness"] == "blocked"


def test_run_phase_t_release_b_dry_run_log_review_writes_artifact(tmp_path: Path, mocker: MockerFixture) -> None:
    """evidence が生成されること."""
    original_load = __import__(
        "vanguard.analysis.phase_t_release_b_dry_run_log_review",
        fromlist=["_load_json"],
    )._load_json

    def _patched_load(path: Path) -> dict[str, object]:
        if path == DRY_RUN_ACTIVATION_JSON:
            return dry_run_activation_json_with_current_toml()
        return original_load(path)

    mocker.patch(
        "vanguard.analysis.phase_t_release_b_dry_run_log_review._load_json",
        side_effect=_patched_load,
    )
    start = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    events = [
        _event(
            timestamp_utc=(start + timedelta(hours=i * 8, seconds=i)).isoformat(),
            horse_number=1 if i % 2 == 0 else 2,
            is_purchase=i < 2,
            bet_amount_jpy=100 if i < 2 else 0,
            event_type="recommendation_generated" if i < 2 else "no_bet_decision",
        )
        for i in range(4)
    ]
    events.append(
        _event(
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
    log_path = tmp_path / "events.jsonl"
    log_path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")

    json_path = tmp_path / "artifact.json"
    md_path = tmp_path / "artifact.md"
    artifact = run_phase_t_release_b_dry_run_log_review(
        json_path=json_path,
        md_path=md_path,
        log_path=log_path,
        thresholds=LogReviewThresholds(min_observation_hours=24.0, max_synthetic_race_fraction=0.2),
    )
    gate = as_dict(artifact.get("gate_verdict"))
    assert gate.get("dry_run_log_review") == "PASS"
    assert gate.get("live_micro_experiment_readiness") == "allowed"
    assert json_path.is_file()
    assert md_path.is_file()
