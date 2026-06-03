"""単体レース最適化バックテスト向け: predictions CSV と補助払戻でチケットを決済する."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import pandas as pd

from vanguard.analysis.settlement_refund import (
    build_full_refund_evaluated_result,
    build_refund_context_from_race_df,
    partition_tickets_by_refund,
)
from vanguard.models.prediction import BetType, EvaluatedTicketResult, PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_evaluation_service import evaluate_prediction_tickets_only

_COMBO_BET_TYPES: frozenset[BetType] = frozenset({"wide", "frame_quinella", "quinella", "exacta", "trio", "trifecta"})


def normalize_horse_numbers_for_settlement_csv(raw: object) -> str:
    """DB の horse_numbers (文字列・配列等) を補助 CSV 用の ``3`` / ``3-5`` 形式に揃える."""
    if raw is None:
        return ""
    if isinstance(raw, (list, tuple)):
        parts: list[str] = []
        for x in raw:
            try:
                parts.append(str(int(cast(Any, x))))
            except (TypeError, ValueError):
                parts.append(str(cast(Any, x)).strip())
        return "-".join(parts)
    s = str(raw).strip()
    return s


@dataclass(frozen=True)
class SingleRaceSettlementSummary:
    """1 レース分の決済集計(期待値検証用)."""

    total_stake_jpy: int
    total_return_jpy: int
    total_profit_jpy: int
    n_hits: int
    n_tickets: int
    n_full_refund: int = 0
    n_race_cancelled: int = 0
    n_horse_scratched: int = 0


def _int_payout_cell(val: object) -> int:
    x = pd.to_numeric(val, errors="coerce")
    if pd.isna(x):
        return 0
    return int(x)


def payout_rows_from_predictions_race_dataframe(*, race_id: str, race_df: pd.DataFrame) -> list[PayoutRow]:
    """runner 行に載った win_payout / place_payout から PayoutRow を組み立てる.

    Stage1 の predictions.csv と同形を想定する。100 円あたり払戻金額(JRA 形式)である。
    """
    rows: list[PayoutRow] = []
    for _, r in race_df.iterrows():
        hn = int(r["horse_number"])
        wp = _int_payout_cell(r.get("win_payout"))
        pp = _int_payout_cell(r.get("place_payout"))
        if wp > 0:
            rows.append(
                {
                    "race_id": race_id,
                    "payout_type": "win",
                    "horse_numbers": str(hn),
                    "payout_amount": wp,
                }
            )
        if pp > 0:
            rows.append(
                {
                    "race_id": race_id,
                    "payout_type": "place",
                    "horse_numbers": str(hn),
                    "payout_amount": pp,
                }
            )
    return rows


def load_payout_supplement_csv(path: Path) -> list[PayoutRow]:
    """連系など predictions に無い払戻を長形式 CSV から読み込む.

    必須列: ``race_id``, ``payout_type``, ``horse_numbers``, ``payout_amount``。
    ``horse_numbers`` は評価モードと同じく ``"3"`` / ``"3-5"`` / ``"3-5-7"`` 形式とする。
    ``payout_type`` は DB と同様に ``wide`` / ``quinella_bracket`` / ``quinella`` / ``umaren`` /
    ``exacta`` / ``umatan`` / ``trio`` / ``sanrenpuku`` / ``trifecta`` / ``sanrentan`` 等を想定する。

    単勝・複勝をここに重複載せると ``_PayoutIndex`` 上で金額が加算されるため、
    原則として連系のみを載せ、単勝複勝は predictions 側に任せること。
    """
    df = pd.read_csv(path)
    required = {"race_id", "payout_type", "horse_numbers", "payout_amount"}
    missing = sorted(required - set(df.columns))
    if missing:
        msg = f"補助払戻 CSV に必須列が不足している: {missing} ({path})"
        raise ValueError(msg)
    out: list[PayoutRow] = []
    for _, r in df.iterrows():
        raw_hn = r["horse_numbers"]
        hn_str = "" if raw_hn is None or (isinstance(raw_hn, float) and pd.isna(raw_hn)) else str(raw_hn).strip()
        out.append(
            {
                "race_id": str(r["race_id"]).strip(),
                "payout_type": str(r["payout_type"]).strip(),
                "horse_numbers": hn_str,
                "payout_amount": _int_payout_cell(r.get("payout_amount")),
            }
        )
    return out


def _bet_types_in_tickets(tickets: Sequence[PredictionTicket]) -> set[BetType]:
    return {t.bet_type for t in tickets}


def _payout_type_tokens(rows: Sequence[PayoutRow]) -> set[str]:
    return {(row["payout_type"] or "").strip().lower() for row in rows}


def _coverage_error_for_tickets(
    tickets: Sequence[PredictionTicket],
    rows: Sequence[PayoutRow],
) -> str | None:
    """チケット集合に対し、マージ済み払戻行が各券種の参照に十分か検査する."""
    needed = _bet_types_in_tickets(tickets)
    tokens = _payout_type_tokens(rows)
    if "win" in needed and "win" not in tokens:
        return "skipped_missing_win_payout_rows"
    if "show" in needed and "place" not in tokens:
        return "skipped_missing_place_payout_rows"
    if "wide" in needed and "wide" not in tokens:
        return "skipped_missing_wide_payout_rows"
    if "frame_quinella" in needed and "quinella_bracket" not in tokens:
        return "skipped_missing_frame_quinella_payout_rows"
    if "quinella" in needed and not (tokens & {"quinella", "umaren"}):
        return "skipped_missing_quinella_payout_rows"
    if "exacta" in needed and not (tokens & {"exacta", "umatan"}):
        return "skipped_missing_exacta_payout_rows"
    if "trio" in needed and not (tokens & {"trio", "sanrenpuku"}):
        return "skipped_missing_trio_payout_rows"
    if "trifecta" in needed and not (tokens & {"trifecta", "sanrentan"}):
        return "skipped_missing_trifecta_payout_rows"
    return None


def _race_supplement_rows(*, race_id: str, supplement: Sequence[PayoutRow] | None) -> list[PayoutRow]:
    if not supplement:
        return []
    return [row for row in supplement if str(row["race_id"]).strip() == str(race_id).strip()]


def evaluate_tickets_with_refund_handling(
    *,
    race_df: pd.DataFrame,
    tickets: list[PredictionTicket],
    payout_rows: list[PayoutRow],
) -> list[EvaluatedTicketResult]:
    """返還・取消を損益ゼロとして分離したうえで、残りを通常決済する."""
    ctx = build_refund_context_from_race_df(race_df)
    refunded, normal = partition_tickets_by_refund(tickets, ctx)
    results: list[EvaluatedTicketResult | None] = [None] * len(tickets)

    for idx, ticket, outcome in refunded:
        results[idx] = build_full_refund_evaluated_result(ticket, ticket_index=idx, outcome=outcome)

    if normal:
        normal_tickets = [ticket for _, ticket in normal]
        evaluated = evaluate_prediction_tickets_only(normal_tickets, payout_rows)
        for (orig_idx, _), result in zip(normal, evaluated, strict=True):
            results[orig_idx] = result.model_copy(update={"ticket_index": orig_idx, "settlement_outcome": "settled"})

    missing = [idx for idx, row in enumerate(results) if row is None]
    if missing:
        msg = f"settlement results incomplete for ticket indices: {missing}"
        raise RuntimeError(msg)
    return cast(list[EvaluatedTicketResult], [results[i] for i in range(len(tickets))])


def try_settle_tickets_with_predictions_csv(
    *,
    race_id: str,
    race_df: pd.DataFrame,
    tickets: list[PredictionTicket],
    supplement_payout_rows: Sequence[PayoutRow] | None = None,
) -> tuple[SingleRaceSettlementSummary | None, str | None]:
    """predictions の単勝・複勝列と、任意の補助払戻行でチケットを決済する.

    Args:
        race_id: 対象レース ID。
        race_df: 当該レースの runner 行のみを含む DataFrame。
        tickets: 決済対象チケット。
        supplement_payout_rows: 全レース分の連系払戻など。当該 ``race_id`` の行だけがマージされる。

    Returns:
        (集計, None) または (None, スキップ理由コード)。

    連系を含むチケットを正しく決済するには、``supplement_payout_rows`` に当該レースの
    必要な ``payout_type`` が含まれている必要がある。
    """
    if not tickets:
        return None, "skipped_empty_tickets"

    ctx = build_refund_context_from_race_df(race_df)
    refunded, normal = partition_tickets_by_refund(tickets, ctx)
    normal_tickets = [ticket for _, ticket in normal]

    needed_bt = _bet_types_in_tickets(normal_tickets)
    cols = set(race_df.columns)
    if "win" in needed_bt and "win_payout" not in cols:
        return None, "skipped_missing_win_payout_column"
    if "show" in needed_bt and "place_payout" not in cols:
        return None, "skipped_missing_place_payout_column"

    base_rows = payout_rows_from_predictions_race_dataframe(race_id=race_id, race_df=race_df)
    extra = _race_supplement_rows(race_id=race_id, supplement=supplement_payout_rows)
    all_rows = [*base_rows, *extra]

    if normal_tickets:
        if not all_rows:
            return None, "skipped_no_payout_rows"
        cov = _coverage_error_for_tickets(normal_tickets, all_rows)
        if cov is not None:
            return None, cov
    elif not refunded:
        return None, "skipped_empty_tickets"

    evaluated = evaluate_tickets_with_refund_handling(
        race_df=race_df,
        tickets=tickets,
        payout_rows=all_rows,
    )
    total_stake = sum(int(t.recommended_bet_unit) for t in tickets)
    total_return = sum(e.return_jpy for e in evaluated)
    total_profit = sum(e.profit_jpy for e in evaluated)
    n_hits = sum(1 for e in evaluated if e.is_hit)
    n_full_refund = sum(1 for e in evaluated if e.settlement_outcome == "full_refund")
    n_race_cancelled = sum(1 for e in evaluated if e.settlement_outcome == "race_cancelled")
    n_horse_scratched = sum(1 for e in evaluated if e.settlement_outcome == "horse_scratched")
    return (
        SingleRaceSettlementSummary(
            total_stake_jpy=total_stake,
            total_return_jpy=total_return,
            total_profit_jpy=total_profit,
            n_hits=n_hits,
            n_tickets=len(evaluated),
            n_full_refund=n_full_refund,
            n_race_cancelled=n_race_cancelled,
            n_horse_scratched=n_horse_scratched,
        ),
        None,
    )
