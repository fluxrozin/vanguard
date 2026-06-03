"""購入後取消・全返還馬券の損益ゼロ決済.

返還を miss 扱いにせず、stake 返還・profit=0 として分離記録する。
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from vanguard.models.prediction import BetType, EvaluatedTicketResult, PredictionTicket, SettlementOutcome

REFUND_PAYOUT_TYPES: frozenset[str] = frozenset({"refund", "full_refund", "return"})


@dataclass(frozen=True)
class RefundContext:
    """1 レース分の返還・取消コンテキスト."""

    race_cancelled: bool
    cancelled_horses: frozenset[int]
    force_full_refund: bool


def _truthy_cell(val: object) -> bool:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return False
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    s = str(val).strip().lower()
    return s in {"1", "true", "t", "yes", "y"}


def _collect_cancelled_horses(race_df: pd.DataFrame) -> frozenset[int]:
    if "is_cancelled" not in race_df.columns or "horse_number" not in race_df.columns:
        return frozenset()
    cancelled: set[int] = set()
    for _, row in race_df.iterrows():
        if _truthy_cell(row.get("is_cancelled")):
            try:
                cancelled.add(int(row["horse_number"]))
            except (TypeError, ValueError):
                continue
    return frozenset(cancelled)


def build_refund_context_from_race_df(race_df: pd.DataFrame) -> RefundContext:
    """race_df から返還・取消コンテキストを構築する."""
    race_cancelled = False
    force_full_refund = False
    for col in ("race_cancelled", "is_race_cancelled", "refund_all_tickets"):
        if col in race_df.columns and any(_truthy_cell(v) for v in race_df[col].tolist()):
            if col == "refund_all_tickets":
                force_full_refund = True
            else:
                race_cancelled = True

    cancelled_horses = _collect_cancelled_horses(race_df)
    if race_df.shape[0] > 0 and cancelled_horses and len(cancelled_horses) == race_df.shape[0]:
        race_cancelled = True

    return RefundContext(
        race_cancelled=race_cancelled,
        cancelled_horses=cancelled_horses,
        force_full_refund=force_full_refund,
    )


def _ticket_horse_numbers(ticket: PredictionTicket) -> list[int]:
    horses = [int(ticket.horse_number)]
    if ticket.horse_number_2 is not None:
        horses.append(int(ticket.horse_number_2))
    if ticket.horse_number_3 is not None:
        horses.append(int(ticket.horse_number_3))
    return horses


def classify_ticket_settlement_outcome(
    ticket: PredictionTicket,
    ctx: RefundContext,
) -> SettlementOutcome | None:
    """返還対象なら outcome を返す。通常決済なら None."""
    if ctx.race_cancelled or ctx.force_full_refund:
        return "race_cancelled" if ctx.race_cancelled else "full_refund"
    if not ctx.cancelled_horses:
        return None
    horses = _ticket_horse_numbers(ticket)
    if any(h in ctx.cancelled_horses for h in horses):
        return "horse_scratched"
    return None


def build_full_refund_evaluated_result(
    ticket: PredictionTicket,
    *,
    ticket_index: int,
    outcome: SettlementOutcome,
) -> EvaluatedTicketResult:
    """全返還・取消馬券を stake 返還・profit=0 として評価する."""
    stake = int(ticket.recommended_bet_unit)
    return EvaluatedTicketResult(
        ticket_index=ticket_index,
        bet_type=ticket.bet_type,
        horse_number=ticket.horse_number,
        horse_number_2=ticket.horse_number_2,
        horse_number_3=ticket.horse_number_3,
        recommended_bet_unit=stake,
        is_hit=False,
        payout_amount_per_100=0,
        payout_popularity=None,
        return_jpy=stake,
        profit_jpy=0,
        settlement_outcome=outcome,
    )


def partition_tickets_by_refund(
    tickets: list[PredictionTicket],
    ctx: RefundContext,
) -> tuple[list[tuple[int, PredictionTicket, SettlementOutcome]], list[tuple[int, PredictionTicket]]]:
    """(返還チケット, 通常決済チケット) に分割する。各要素は (元 index, ticket)。"""
    refunded: list[tuple[int, PredictionTicket, SettlementOutcome]] = []
    normal: list[tuple[int, PredictionTicket]] = []
    for idx, ticket in enumerate(tickets):
        outcome = classify_ticket_settlement_outcome(ticket, ctx)
        if outcome is None:
            normal.append((idx, ticket))
        else:
            refunded.append((idx, ticket, outcome))
    return refunded, normal


def supplement_has_refund_markers(rows: list[dict[str, object]]) -> bool:
    """補助払戻 CSV に返還マーカー行が含まれるか."""
    for row in rows:
        ptype = str(row.get("payout_type", "")).strip().lower()
        if ptype in REFUND_PAYOUT_TYPES:
            return True
    return False


def bet_types_in_tickets(tickets: list[PredictionTicket]) -> set[BetType]:
    """チケット集合の券種一覧."""
    return {t.bet_type for t in tickets}
