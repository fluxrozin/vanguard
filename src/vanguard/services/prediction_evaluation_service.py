"""予測チケットと DB 払戻の突合せ(UI 評価モード用)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, cast

import numpy as np
import structlog

from vanguard.exceptions import DbConnectionError
from vanguard.models.prediction import (
    EvaluatedTicketResult,
    EvaluationResultPlace,
    LatestPredictionResponse,
    PredictionEvaluationResponse,
    PredictionSnapshotListItem,
    PredictionTicket,
    RaceEvaluationOutcome,
)
from vanguard.repositories.payout_repository import PayoutRow, fetch_payouts_for_race
from vanguard.repositories.race_repository import fetch_race_result_top_places
from vanguard.services.evaluation_snapshot_store import (
    read_evaluation_snapshot,
    read_play_evaluation_snapshot,
    write_evaluation_snapshot,
    write_play_evaluation_snapshot,
)
from vanguard.services.play_session_service import (
    get_play_prediction_by_version,
    list_play_prediction_snapshots,
)
from vanguard.services.prediction_service import get_latest_prediction, get_prediction_by_version
from vanguard.services.prediction_snapshot_store import (
    list_prediction_snapshots,
    resolve_default_pro_prediction_version,
)

logger = structlog.get_logger(__name__)

_PAIR_UNORDERED_TYPES = frozenset({"wide", "quinella", "umaren"})
_PAIR_ORDERED_TYPES = frozenset({"exacta", "umatan"})
_TRIPLE_UNORDERED_TYPES = frozenset({"trio", "sanrenpuku"})
_TRIPLE_ORDERED_TYPES = frozenset({"trifecta", "sanrentan"})


def _parse_horse_numbers(raw: object) -> list[int]:
    """horse_numbers 列を整数リストに正規化する."""
    if isinstance(raw, str):
        return [int(x.strip()) for x in raw.split("-") if x.strip().isdigit()]
    if isinstance(raw, list):
        return [int(cast(Any, x)) for x in raw]
    if isinstance(raw, np.ndarray):
        return [int(cast(Any, x)) for x in raw.flat]
    return []


def _row_popularity(row: PayoutRow) -> int | None:
    """払戻行の人気順位。欠損・0 以下は None."""
    raw = row.get("popularity")
    if raw is None:
        return None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


class _PayoutIndex:
    """1 レース分の払戻インデックス."""

    def __init__(self, rows: list[PayoutRow]) -> None:
        self.win: dict[int, int] = defaultdict(int)
        self.place: dict[int, int] = defaultdict(int)
        self.wide: dict[tuple[int, int], int] = defaultdict(int)
        self.quinella: dict[tuple[int, int], int] = defaultdict(int)
        self.quinella_bracket: dict[tuple[int, int], int] = defaultdict(int)
        self.exacta: dict[tuple[int, int], int] = defaultdict(int)
        self.trio: dict[tuple[int, int, int], int] = defaultdict(int)
        self.trifecta: dict[tuple[int, int, int], int] = defaultdict(int)
        self.win_pop: dict[int, int] = {}
        self.place_pop: dict[int, int] = {}
        self.wide_pop: dict[tuple[int, int], int] = {}
        self.quinella_pop: dict[tuple[int, int], int] = {}
        self.quinella_bracket_pop: dict[tuple[int, int], int] = {}
        self.exacta_pop: dict[tuple[int, int], int] = {}
        self.trio_pop: dict[tuple[int, int, int], int] = {}
        self.trifecta_pop: dict[tuple[int, int, int], int] = {}

        for row in rows:
            ptype = (row["payout_type"] or "").strip().lower()
            amt = int(row["payout_amount"] or 0)
            pop = _row_popularity(row)
            parts = _parse_horse_numbers(row["horse_numbers"])
            if not parts:
                continue

            if ptype == "win" and len(parts) >= 1:
                self.win[parts[0]] += amt
                if amt > 0 and pop is not None:
                    self.win_pop[parts[0]] = pop
            elif ptype == "place" and len(parts) >= 1:
                self.place[parts[0]] += amt
                if amt > 0 and pop is not None:
                    self.place_pop[parts[0]] = pop
            elif ptype == "wide" and len(parts) >= 2:
                a, b = min(parts[0], parts[1]), max(parts[0], parts[1])
                self.wide[(a, b)] += amt
                if amt > 0 and pop is not None:
                    self.wide_pop[(a, b)] = pop
            elif ptype == "quinella_bracket" and len(parts) >= 2:
                a, b = min(parts[0], parts[1]), max(parts[0], parts[1])
                self.quinella_bracket[(a, b)] += amt
                if amt > 0 and pop is not None:
                    self.quinella_bracket_pop[(a, b)] = pop
            elif ptype in _PAIR_UNORDERED_TYPES and len(parts) >= 2:
                a, b = min(parts[0], parts[1]), max(parts[0], parts[1])
                self.quinella[(a, b)] += amt
                if amt > 0 and pop is not None:
                    self.quinella_pop[(a, b)] = pop
            elif ptype in _PAIR_ORDERED_TYPES and len(parts) >= 2:
                self.exacta[(parts[0], parts[1])] += amt
                if amt > 0 and pop is not None:
                    self.exacta_pop[(parts[0], parts[1])] = pop
            elif ptype in _TRIPLE_UNORDERED_TYPES and len(parts) >= 3:
                s = sorted([parts[0], parts[1], parts[2]])
                self.trio[(s[0], s[1], s[2])] += amt
                if amt > 0 and pop is not None:
                    self.trio_pop[(s[0], s[1], s[2])] = pop
            elif ptype in _TRIPLE_ORDERED_TYPES and len(parts) >= 3:
                key = (parts[0], parts[1], parts[2])
                self.trifecta[key] += amt
                if amt > 0 and pop is not None:
                    self.trifecta_pop[key] = pop

    def has_any_row(self) -> bool:
        return bool(
            self.win
            or self.place
            or self.wide
            or self.quinella
            or self.quinella_bracket
            or self.exacta
            or self.trio
            or self.trifecta
        )


def _stake_return_jpy(*, stake_jpy: int, payout_per_100: int) -> int:
    """100 円あたり払戻と購入額から払戻金額(円・切り捨て)を計算する."""
    if payout_per_100 <= 0 or stake_jpy <= 0:
        return 0
    return (stake_jpy * payout_per_100) // 100


def evaluate_prediction_tickets_only(
    tickets: list[PredictionTicket],
    payout_rows: list[PayoutRow],
) -> list[EvaluatedTicketResult]:
    """ユニットテスト用: 払戻行とチケットのみで評価する."""
    return evaluate_tickets_against_payouts(tickets, _PayoutIndex(payout_rows))


def evaluate_tickets_against_payouts(
    tickets: list[PredictionTicket],
    index: _PayoutIndex,
) -> list[EvaluatedTicketResult]:
    """チケット一覧を払戻インデックスに対して評価する."""
    out: list[EvaluatedTicketResult] = []
    for i, t in enumerate(tickets):
        stake = int(t.recommended_bet_unit)
        payout_per_100 = 0
        payout_popularity: int | None = None
        is_hit = False

        if t.bet_type == "win":
            payout_per_100 = int(index.win.get(t.horse_number, 0))
            is_hit = payout_per_100 > 0
            if is_hit:
                payout_popularity = index.win_pop.get(t.horse_number)
        elif t.bet_type == "show":
            payout_per_100 = int(index.place.get(t.horse_number, 0))
            is_hit = payout_per_100 > 0
            if is_hit:
                payout_popularity = index.place_pop.get(t.horse_number)
        elif t.bet_type == "wide":
            if t.horse_number_2 is not None:
                a, b = min(t.horse_number, t.horse_number_2), max(t.horse_number, t.horse_number_2)
                payout_per_100 = int(index.wide.get((a, b), 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.wide_pop.get((a, b))
        elif t.bet_type == "frame_quinella":
            if t.horse_number_2 is not None:
                a, b = min(t.horse_number, t.horse_number_2), max(t.horse_number, t.horse_number_2)
                payout_per_100 = int(index.quinella_bracket.get((a, b), 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.quinella_bracket_pop.get((a, b))
        elif t.bet_type == "quinella":
            if t.horse_number_2 is not None:
                a, b = min(t.horse_number, t.horse_number_2), max(t.horse_number, t.horse_number_2)
                payout_per_100 = int(index.quinella.get((a, b), 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.quinella_pop.get((a, b))
        elif t.bet_type == "exacta":
            if t.horse_number_2 is not None:
                payout_per_100 = int(index.exacta.get((t.horse_number, t.horse_number_2), 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.exacta_pop.get((t.horse_number, t.horse_number_2))
        elif t.bet_type == "trio":
            if t.horse_number_2 is not None and t.horse_number_3 is not None:
                s = sorted([t.horse_number, t.horse_number_2, t.horse_number_3])
                payout_per_100 = int(index.trio.get((s[0], s[1], s[2]), 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.trio_pop.get((s[0], s[1], s[2]))
        elif t.bet_type == "trifecta":
            if t.horse_number_2 is not None and t.horse_number_3 is not None:
                key = (t.horse_number, t.horse_number_2, t.horse_number_3)
                payout_per_100 = int(index.trifecta.get(key, 0))
                is_hit = payout_per_100 > 0
                if is_hit:
                    payout_popularity = index.trifecta_pop.get(key)

        ret = _stake_return_jpy(stake_jpy=stake, payout_per_100=payout_per_100) if is_hit else 0
        out.append(
            EvaluatedTicketResult(
                ticket_index=i,
                bet_type=t.bet_type,
                horse_number=t.horse_number,
                horse_number_2=t.horse_number_2,
                horse_number_3=t.horse_number_3,
                recommended_bet_unit=stake,
                is_hit=is_hit,
                payout_amount_per_100=payout_per_100 if is_hit else 0,
                payout_popularity=payout_popularity if is_hit else None,
                return_jpy=ret,
                profit_jpy=ret - stake,
            )
        )
    return out


def build_evaluation_response(
    *,
    prediction: LatestPredictionResponse,
    payout_rows: list[PayoutRow],
) -> PredictionEvaluationResponse:
    """予測レスポンスと払戻行から評価結果を組み立てる."""
    index = _PayoutIndex(payout_rows)
    if not index.has_any_row():
        raise ValueError("PAYOUTS_NOT_FOUND")

    tickets = list(prediction.tickets)
    evaluated = evaluate_tickets_against_payouts(tickets, index)
    total_stake = sum(t.recommended_bet_unit for t in tickets)
    total_return = sum(e.return_jpy for e in evaluated)
    total_profit = total_return - total_stake
    recovery = (total_return / total_stake) if total_stake > 0 else 0.0

    place_rows = fetch_race_result_top_places(prediction.race_id)
    result_places = [
        EvaluationResultPlace(
            finish_position=r["finish_position"],
            horse_number=r["horse_number"],
            horse_name=r["horse_name"],
        )
        for r in place_rows
    ]

    return PredictionEvaluationResponse(
        race_id=prediction.race_id,
        prediction_version=prediction.prediction_version,
        total_stake_jpy=total_stake,
        total_return_jpy=total_return,
        total_profit_jpy=total_profit,
        recovery_rate=round(float(recovery), 6),
        result_places=result_places,
        tickets=evaluated,
    )


def evaluate_stored_prediction(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str | None,
) -> PredictionEvaluationResponse:
    """メモリ保持済み予測を払戻と突合せする."""
    if prediction_version:
        pred = get_prediction_by_version(
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction_version,
        )
    else:
        version = resolve_default_pro_prediction_version(user_id=user_id, race_id=race_id)
        if version is not None:
            pred = get_prediction_by_version(
                user_id=user_id,
                race_id=race_id,
                prediction_version=version,
            )
        else:
            pred = get_latest_prediction(user_id=user_id, race_id=race_id)
    if pred is None:
        raise ValueError("PREDICTION_NOT_FOUND")
    if pred.race_id != race_id:
        raise ValueError("RACE_MISMATCH")
    if pred.decision != "BET":
        raise ValueError("EVALUATION_NOT_APPLICABLE")
    if not pred.tickets:
        raise ValueError("EVALUATION_NOT_APPLICABLE")

    payout_rows = fetch_payouts_for_race(race_id)
    return build_evaluation_response(prediction=pred, payout_rows=payout_rows)


def race_has_finalized_payouts(race_id: str) -> bool:
    """当該レースの確定払戻が DB に存在するか."""
    payout_rows = fetch_payouts_for_race(race_id)
    return _PayoutIndex(payout_rows).has_any_row()


def _safe_race_has_finalized_payouts(race_id: str) -> bool:
    """DB 未接続時は False を返し、評価の自動永続化をスキップする."""
    try:
        return race_has_finalized_payouts(race_id)
    except DbConnectionError:
        return False


def _try_persist_prediction_evaluation(
    *,
    prediction: LatestPredictionResponse,
    payout_rows: list[PayoutRow],
) -> PredictionEvaluationResponse | None:
    if prediction.decision != "BET" or not prediction.tickets:
        return None
    try:
        return build_evaluation_response(prediction=prediction, payout_rows=payout_rows)
    except ValueError:
        return None


def ensure_pro_prediction_evaluations(*, user_id: str, race_id: str) -> int:
    """レース確定後、未評価の PRO 予測スナップショットをすべて評価して保存する."""
    snapshots = list_prediction_snapshots(user_id=user_id, race_id=race_id)
    if not snapshots:
        return 0
    if not _safe_race_has_finalized_payouts(race_id):
        return 0

    try:
        payout_rows = fetch_payouts_for_race(race_id)
    except DbConnectionError:
        return 0

    persisted = 0
    for item in snapshots:
        if (
            read_evaluation_snapshot(
                user_id=user_id,
                race_id=race_id,
                prediction_version=item.prediction_version,
            )
            is not None
        ):
            continue
        prediction = get_prediction_by_version(
            user_id=user_id,
            race_id=race_id,
            prediction_version=item.prediction_version,
        )
        if prediction is None:
            continue
        evaluation = _try_persist_prediction_evaluation(
            prediction=prediction,
            payout_rows=payout_rows,
        )
        if evaluation is None:
            continue
        write_evaluation_snapshot(user_id=user_id, evaluation=evaluation)
        persisted += 1
        logger.info(
            "PRO 予測を自動評価した",
            user_id=user_id,
            race_id=race_id,
            prediction_version=prediction.prediction_version,
        )
    return persisted


def evaluation_outcome_from_response(
    evaluation: PredictionEvaluationResponse | None,
) -> RaceEvaluationOutcome | None:
    """評価レスポンスからレース単位の的中/外れを返す."""
    if evaluation is None or not evaluation.tickets:
        return None
    return "hit" if any(ticket.is_hit for ticket in evaluation.tickets) else "miss"


def enrich_pro_prediction_snapshot_list(
    *,
    user_id: str,
    race_id: str,
    rows: list[PredictionSnapshotListItem],
) -> list[PredictionSnapshotListItem]:
    """予測履歴一覧の各行に購入推奨 run の評価結果を付与する."""
    if not rows:
        return rows
    if _safe_race_has_finalized_payouts(race_id):
        ensure_pro_prediction_evaluations(user_id=user_id, race_id=race_id)
    enriched: list[PredictionSnapshotListItem] = []
    for row in rows:
        outcome: RaceEvaluationOutcome | None = None
        if row.decision == "BET":
            stored = read_evaluation_snapshot(
                user_id=user_id,
                race_id=race_id,
                prediction_version=row.prediction_version,
            )
            outcome = evaluation_outcome_from_response(stored)
        enriched.append(row.model_copy(update={"evaluation_outcome": outcome}))
    return enriched


def enrich_play_prediction_snapshot_list(
    *,
    session_id: str,
    race_id: str,
    rows: list[PredictionSnapshotListItem],
) -> list[PredictionSnapshotListItem]:
    """PLAY 予測履歴一覧の各行に購入推奨 run の評価結果を付与する."""
    if not rows:
        return rows
    if _safe_race_has_finalized_payouts(race_id):
        ensure_play_prediction_evaluations(session_id=session_id, race_id=race_id)
    enriched: list[PredictionSnapshotListItem] = []
    for row in rows:
        outcome: RaceEvaluationOutcome | None = None
        if row.decision == "BET":
            stored = read_play_evaluation_snapshot(
                session_id=session_id,
                race_id=race_id,
                prediction_version=row.prediction_version,
            )
            outcome = evaluation_outcome_from_response(stored)
        enriched.append(row.model_copy(update={"evaluation_outcome": outcome}))
    return enriched


def ensure_play_prediction_evaluations(*, session_id: str, race_id: str) -> int:
    """レース確定後、未評価の PLAY 予測スナップショットをすべて評価して保存する."""
    snapshots = list_play_prediction_snapshots(session_id=session_id, race_id=race_id)
    if not snapshots:
        return 0
    if not _safe_race_has_finalized_payouts(race_id):
        return 0

    try:
        payout_rows = fetch_payouts_for_race(race_id)
    except DbConnectionError:
        return 0

    persisted = 0
    for item in snapshots:
        if (
            read_play_evaluation_snapshot(
                session_id=session_id,
                race_id=race_id,
                prediction_version=item.prediction_version,
            )
            is not None
        ):
            continue
        prediction = get_play_prediction_by_version(
            session_id=session_id,
            race_id=race_id,
            prediction_version=item.prediction_version,
        )
        if prediction is None:
            continue
        evaluation = _try_persist_prediction_evaluation(
            prediction=prediction,
            payout_rows=payout_rows,
        )
        if evaluation is None:
            continue
        write_play_evaluation_snapshot(session_id=session_id, evaluation=evaluation)
        persisted += 1
        logger.info(
            "PLAY 予測を自動評価した",
            session_id=session_id,
            race_id=race_id,
            prediction_version=prediction.prediction_version,
        )
    return persisted
