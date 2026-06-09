"""裁量予算 vessel — API 向けスナップショットと ledger 記録."""

from __future__ import annotations

from vanguard.analysis.discretionary_budget import (
    DiscretionaryBetInput,
    record_discretionary_bet,
    summarize_discretionary_week,
)
from vanguard.models.discretionary_budget_ops import (
    DiscretionaryBetRecordRequest,
    DiscretionaryBetRecordResponse,
    DiscretionaryBudgetWeekSnapshot,
)
from vanguard.services.portfolio_mutation_service import get_latest_weekly_kelly_sync


def _resolve_reference_bankroll_jpy() -> int:
    """週次 kelly 推奨 bankroll を裁量上限の基準にする."""
    sync = get_latest_weekly_kelly_sync()
    raw = sync.recommended_kelly_bankroll_jpy
    if isinstance(raw, int) and raw > 0:
        return raw
    current = sync.current_kelly_bankroll_jpy
    if isinstance(current, int) and current > 0:
        return current
    return 857_000


def get_discretionary_budget_snapshot(*, week_label: str) -> DiscretionaryBudgetWeekSnapshot:
    """指定週の裁量予算スナップショットを返す."""
    bankroll = _resolve_reference_bankroll_jpy()
    summary = summarize_discretionary_week(
        week_label=week_label,
        reference_bankroll_jpy=bankroll,
    )
    return DiscretionaryBudgetWeekSnapshot(
        week_label=str(summary.get("week_label", week_label)),
        cap_jpy=int(summary.get("cap_jpy", 0)),
        used_jpy=int(summary.get("used_jpy", 0)),
        remaining_jpy=int(summary.get("remaining_jpy", 0)),
        n_bets=int(summary.get("n_bets", 0)),
        fraction=float(summary.get("fraction", 0.01)),
        reference_bankroll_jpy=bankroll,
        isolated_vessel=True,
    )


def record_discretionary_bet_for_user(
    *,
    request: DiscretionaryBetRecordRequest,
) -> DiscretionaryBetRecordResponse:
    """裁量購入を ledger に記録する (本格統計から隔離)."""
    bankroll = _resolve_reference_bankroll_jpy()
    record = record_discretionary_bet(
        DiscretionaryBetInput(
            week_label=request.week_label,
            race_id=request.race_id,
            bet_type=request.bet_type,
            bet_amount_jpy=request.bet_amount_jpy,
            profit_jpy=request.profit_jpy,
            note=request.note,
        ),
        reference_bankroll_jpy=bankroll,
    )
    return DiscretionaryBetRecordResponse(
        recorded_at=str(record.get("recorded_at", "")),
        week_label=str(record.get("week_label", request.week_label)),
        race_id=str(record.get("race_id", request.race_id)),
        bet_type=str(record.get("bet_type", request.bet_type)),
        bet_amount_jpy=int(record.get("bet_amount_jpy", request.bet_amount_jpy)),
        profit_jpy=record.get("profit_jpy") if record.get("profit_jpy") is not None else None,
        loss_class=str(record.get("loss_class", "DISCRETIONARY_OVERRIDE")),
        note=str(record.get("note", "")),
    )
