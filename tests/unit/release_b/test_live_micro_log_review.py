"""Release B live micro ログ監査の単体テスト."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from vanguard.release_b.contract import CANDIDATE_ID, POLICY_ID, RELEASE_SCOPE
from vanguard.release_b.live_micro_log_review import run_live_micro_log_review


def _base_event(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "event_type": "recommendation_generated",
        "race_id": "202606080511",
        "race_date": "2026-06-08",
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


def test_run_live_micro_log_review_passes_with_manual_purchase_flow(tmp_path: Path) -> None:
    """evaluate dry-run + manual purchase のログが PASS になること."""
    events = [
        _base_event(event_type="recommendation_generated", dry_run=True),
        _base_event(
            event_type="purchase_submitted",
            dry_run=False,
            is_purchase=True,
            is_hit=None,
            payout_jpy=None,
            profit_jpy=None,
        ),
        _base_event(
            event_type="purchase_result",
            dry_run=False,
            is_purchase=False,
            is_hit=False,
            payout_jpy=0,
            profit_jpy=-100,
        ),
    ]
    log_path = tmp_path / "events.jsonl"
    log_path.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n", encoding="utf-8")

    portfolio_toml = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    baseline_sha = hashlib.sha256(portfolio_toml.read_bytes()).hexdigest()
    review = run_live_micro_log_review(
        log_path=log_path,
        baseline_production_toml_sha256=baseline_sha,
    )
    assert review["verdict"] == "PASS"
