"""レース関連の API エンドポイント."""

import datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from vanguard.models.race import RaceDate, RaceDetail, RaceSummary
from vanguard.services.race_service import get_race_dates, get_race_detail, get_races_by_date

router = APIRouter(prefix="/races", tags=["races"])


@router.get("/dates", response_model=list[RaceDate])
def list_race_dates() -> list[RaceDate]:
    """開催日一覧を返す."""
    return get_race_dates()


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
