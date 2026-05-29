"""レース関連の API エンドポイント."""

import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.models.prediction import RaceOperationalStatusItem
from vanguard.models.race import RaceDate, RaceDetail, RaceSnapshotOddsByMinuteResponse, RaceSummary
from vanguard.models.session import SessionMode
from vanguard.services.race_operational_status_service import get_race_operational_statuses
from vanguard.services.race_service import (
    get_default_race_date,
    get_race_dates,
    get_race_detail,
    get_race_snapshot_odds_by_minute,
    get_races_by_date,
)

router = APIRouter(prefix="/races", tags=["races"])


@router.get("/dates/default", response_model=RaceDate)
def resolve_default_race_date(
    reference: Annotated[
        datetime.date | None,
        Query(description="基準日 (YYYY-MM-DD)。省略時はサーバー当日"),
    ] = None,
) -> RaceDate:
    """出馬表データがある最も近い開催日 (未来優先) を返す."""
    return get_default_race_date(reference_date=reference)


@router.get("/dates", response_model=list[RaceDate])
def list_race_dates() -> list[RaceDate]:
    """開催日一覧を返す."""
    return get_race_dates()


@router.get("/operational-status", response_model=list[RaceOperationalStatusItem])
def list_race_operational_status(
    user: Annotated[UserContext, Depends(get_current_user)],
    date: Annotated[datetime.date, Query(description="レース開催日 (YYYY-MM-DD)")],
    session_mode: Annotated[SessionMode, Query(description="本格 (pro) または遊び (play)")] = "pro",
    play_session_id: Annotated[
        str | None,
        Query(description="session_mode=play 時に必須"),
    ] = None,
) -> list[RaceOperationalStatusItem]:
    """指定日のレース運用ステータス (予測・購入・評価) を返す."""
    try:
        return get_race_operational_statuses(
            user_id=user.user_id,
            race_date=date,
            session_mode=session_mode,
            play_session_id=play_session_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_OPERATIONAL_STATUS_REQUEST",
                "message": str(exc),
                "details": {"session_mode": session_mode},
            },
        ) from exc


@router.get("", response_model=list[RaceSummary])
def list_races(
    date: Annotated[datetime.date, Query(description="レース開催日 (YYYY-MM-DD)")],
) -> list[RaceSummary]:
    """指定日のレース一覧を返す."""
    return get_races_by_date(date)


@router.get("/{race_id}", response_model=RaceDetail)
def get_race(race_id: str) -> RaceDetail:
    """レース詳細 (出馬表付き) を返す."""
    detail = get_race_detail(race_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="レースが見つからない")
    return detail


@router.get("/{race_id}/snapshot-odds-by-minute", response_model=RaceSnapshotOddsByMinuteResponse)
def get_race_snapshot_odds(race_id: str) -> RaceSnapshotOddsByMinuteResponse:
    """旧予測スナップショット向け: odds_anomaly 由来の分前別単勝オッズを返す (§9.10.4 フォールバック)."""
    detail = get_race_detail(race_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="レースが見つからない")
    return RaceSnapshotOddsByMinuteResponse(
        race_id=race_id,
        odds_by_horse_and_minute=get_race_snapshot_odds_by_minute(race_id),
    )
