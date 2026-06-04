"""レース一覧向けの運用ステータス集約."""

from __future__ import annotations

import datetime

from vanguard.models.prediction import (
    PredictionEvaluationResponse,
    RaceEvaluationOutcome,
    RaceOperationalStatusItem,
)
from vanguard.services.evaluation_snapshot_store import read_evaluation_snapshot
from vanguard.services.prediction_evaluation_service import ensure_pro_prediction_evaluations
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


def get_race_operational_statuses(
    *,
    user_id: str,
    race_date: datetime.date,
) -> list[RaceOperationalStatusItem]:
    """指定日のレースごとに運用ステータスを返す."""
    races = get_races_by_date(race_date)
    return [_pro_status_for_race(user_id=user_id, race_id=race.race_id) for race in races]
