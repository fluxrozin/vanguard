"""レース一覧向けの運用ステータス集約."""

from __future__ import annotations

import datetime

from vanguard.models.prediction import (
    PredictionEvaluationResponse,
    RaceEvaluationOutcome,
    RaceOperationalStatusItem,
)
from vanguard.models.session import SessionMode
from vanguard.repositories.payout_repository import fetch_payouts_for_race
from vanguard.services.evaluation_snapshot_store import (
    read_evaluation_snapshot,
    read_play_evaluation_snapshot,
)
from vanguard.services.play_session_service import (
    PlaySessionServiceError,
    get_play_prediction_by_version,
    list_play_prediction_snapshots,
    load_play_session,
    require_play_session_for_user,
)
from vanguard.services.prediction_evaluation_service import (
    build_evaluation_response,
    ensure_play_prediction_evaluations,
    ensure_pro_prediction_evaluations,
)
from vanguard.services.prediction_snapshot_store import (
    list_prediction_snapshots,
    read_pro_adopted_prediction,
)
from vanguard.services.race_service import get_races_by_date


def _evaluation_outcome(evaluation: PredictionEvaluationResponse | None) -> RaceEvaluationOutcome | None:
    if evaluation is None or not evaluation.tickets:
        return None
    return "hit" if any(ticket.is_hit for ticket in evaluation.tickets) else "miss"


def _pro_evaluation_outcome(
    *,
    user_id: str,
    race_id: str,
    prediction_version: str | None,
) -> RaceEvaluationOutcome | None:
    if prediction_version is None:
        return None
    stored = read_evaluation_snapshot(
        user_id=user_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if stored is not None:
        return _evaluation_outcome(stored)
    return None


def _play_evaluation_outcome(
    *,
    session_id: str,
    race_id: str,
    prediction_version: str,
) -> RaceEvaluationOutcome | None:
    stored = read_play_evaluation_snapshot(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if stored is not None:
        return _evaluation_outcome(stored)
    prediction = get_play_prediction_by_version(
        session_id=session_id,
        race_id=race_id,
        prediction_version=prediction_version,
    )
    if prediction is None or prediction.decision != "BET" or not prediction.tickets:
        return None
    try:
        payout_rows = fetch_payouts_for_race(race_id)
        evaluation = build_evaluation_response(prediction=prediction, payout_rows=payout_rows)
    except ValueError:
        return None
    return _evaluation_outcome(evaluation)


def _pro_status_for_race(*, user_id: str, race_id: str) -> RaceOperationalStatusItem:
    snapshots = list_prediction_snapshots(user_id=user_id, race_id=race_id)
    if snapshots:
        ensure_pro_prediction_evaluations(user_id=user_id, race_id=race_id)
    adopted = read_pro_adopted_prediction(user_id=user_id, race_id=race_id)
    adopted_version = adopted.prediction_version if adopted else None
    return RaceOperationalStatusItem(
        race_id=race_id,
        has_prediction=len(snapshots) > 0,
        snapshot_count=len(snapshots),
        adopted_prediction_version=adopted_version,
        evaluation_outcome=_pro_evaluation_outcome(
            user_id=user_id,
            race_id=race_id,
            prediction_version=adopted_version,
        ),
    )


def _play_status_for_race(*, session_id: str, race_id: str) -> RaceOperationalStatusItem:
    record = load_play_session(session_id)
    snapshots = list_play_prediction_snapshots(session_id=session_id, race_id=race_id)
    if snapshots:
        ensure_play_prediction_evaluations(session_id=session_id, race_id=race_id)
    decision = record.race_decisions.get(race_id) if record is not None else None
    purchase_status = decision.status if decision is not None else None
    purchase_version = decision.prediction_version if decision is not None else None
    evaluation_outcome = None
    if purchase_status == "committed" and purchase_version is not None:
        evaluation_outcome = _play_evaluation_outcome(
            session_id=session_id,
            race_id=race_id,
            prediction_version=purchase_version,
        )
    return RaceOperationalStatusItem(
        race_id=race_id,
        has_prediction=len(snapshots) > 0,
        snapshot_count=len(snapshots),
        purchase_status=purchase_status,
        purchase_prediction_version=purchase_version,
        evaluation_outcome=evaluation_outcome,
    )


def get_race_operational_statuses(
    *,
    user_id: str,
    race_date: datetime.date,
    session_mode: SessionMode,
    play_session_id: str | None = None,
) -> list[RaceOperationalStatusItem]:
    """指定日のレースごとに運用ステータスを返す."""
    if session_mode == "play" and not play_session_id:
        msg = "session_mode=play では play_session_id が必須である"
        raise ValueError(msg)
    if session_mode == "play":
        assert play_session_id is not None
        try:
            require_play_session_for_user(session_id=play_session_id, user_id=user_id)
        except PlaySessionServiceError as exc:
            msg = f"PLAY セッションが存在しない: {play_session_id}"
            raise ValueError(msg) from exc
    races = get_races_by_date(race_date)
    if session_mode == "play":
        assert play_session_id is not None
        return [_play_status_for_race(session_id=play_session_id, race_id=race.race_id) for race in races]
    return [_pro_status_for_race(user_id=user_id, race_id=race.race_id) for race in races]
