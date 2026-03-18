"""レースデータ取得・加工のサービス層."""

import datetime
import time
from threading import Lock

import structlog

from vanguard.models.race import (
    COURSE_NAMES,
    GRADE_NAMES,
    SEX_NAMES,
    TRACK_CONDITION_NAMES,
    TRACK_TYPES,
    WEATHER_NAMES,
    RaceDate,
    RaceDetail,
    RaceEntry,
    RaceSummary,
)
from vanguard.repositories.race_repository import (
    fetch_race_dates,
    fetch_race_entries,
    fetch_race_info,
    fetch_races_by_date,
)

logger = structlog.get_logger()
_RACE_DATES_CACHE_TTL_SEC = 300.0
_race_dates_cache: list[RaceDate] = []
_race_dates_cache_at = 0.0
_race_dates_cache_lock = Lock()


def _extract_race_number(race_id: str) -> int:
    """race_id の末尾 2 桁からレース番号を抽出する."""
    try:
        return int(race_id[-2:])
    except (ValueError, IndexError):
        return 0


def _format_weight_diff(weight_diff: int | None, sign: str | None) -> str:
    """馬体重増減を文字列に整形する."""
    if weight_diff is None or weight_diff == 0:
        return "0"
    prefix = "-" if sign == "-" else "+"
    return f"{prefix}{weight_diff}"


def _resolve_track_type(track_cd: str) -> str:
    """track_cd から芝/ダを判定する."""
    return TRACK_TYPES.get(track_cd, "芝" if int(track_cd) < 50 else "ダ")


def _build_race_name(raw_name: str, race_number: int) -> str:
    """レース名を構築する。名前が空なら 'N R' 形式にする."""
    if raw_name:
        return raw_name
    return f"{race_number}R"


def get_race_dates() -> list[RaceDate]:
    """開催日一覧を返す."""
    global _race_dates_cache_at

    now = time.monotonic()
    with _race_dates_cache_lock:
        if _race_dates_cache and (now - _race_dates_cache_at) < _RACE_DATES_CACHE_TTL_SEC:
            return list(_race_dates_cache)

    rows = fetch_race_dates()
    dates = [RaceDate(race_date=row["race_date"]) for row in rows]

    with _race_dates_cache_lock:
        _race_dates_cache_at = now
        _race_dates_cache.clear()
        _race_dates_cache.extend(dates)

    return dates


def get_races_by_date(race_date: datetime.date) -> list[RaceSummary]:
    """指定日のレース一覧を返す."""
    rows = fetch_races_by_date(race_date)
    results: list[RaceSummary] = []
    for row in rows:
        race_number = _extract_race_number(row["race_id"])
        results.append(
            RaceSummary(
                race_id=row["race_id"],
                race_name=_build_race_name(row["race_name"] or "", race_number),
                race_number=race_number,
                course_cd=row["course_cd"],
                course_name=COURSE_NAMES.get(row["course_cd"], row["course_cd"]),
                start_time=row.get("start_time") or "--:--",
                track_type=_resolve_track_type(row["track_cd"]),
                distance=row["distance"],
                track_condition=TRACK_CONDITION_NAMES.get(row.get("track_condition_cd") or "", "不明"),
                weather=WEATHER_NAMES.get(row.get("weather_cd") or "", "不明"),
                grade=GRADE_NAMES.get(row.get("grade_cd") or "", ""),
                starter_count=row.get("starter_count") or 0,
            )
        )
    logger.info("レース一覧を取得", date=str(race_date), count=len(results))
    return results


def get_race_detail(race_id: str) -> RaceDetail | None:
    """レース詳細 + 出馬表を返す."""
    info = fetch_race_info(race_id)
    if info is None:
        return None

    entry_rows = fetch_race_entries(race_id)
    entries = [
        RaceEntry(
            bracket_number=row.get("bracket_number") or 0,
            horse_number=row.get("horse_number") or 0,
            horse_name=row.get("horse_name") or "",
            sex=SEX_NAMES.get(row.get("horse_sex_cd") or "", row.get("horse_sex_cd") or ""),
            age=row.get("horse_age") or 0,
            jockey_name=row.get("jockey_name") or "",
            trainer_name=row.get("trainer_name") or "",
            impost_weight=row.get("impost_weight") or 0.0,
            body_weight=row.get("body_weight"),
            weight_diff=_format_weight_diff(row.get("weight_diff"), row.get("weight_diff_sign")),
            odds=row.get("odds"),
            popularity=row.get("popularity"),
        )
        for row in entry_rows
    ]

    race_number = _extract_race_number(info["race_id"])
    return RaceDetail(
        race_id=info["race_id"],
        race_name=_build_race_name(info["race_name"] or "", race_number),
        race_number=race_number,
        race_date=info["race_date"],
        course_name=COURSE_NAMES.get(info["course_cd"], info["course_cd"]),
        track_type=_resolve_track_type(info["track_cd"]),
        distance=info["distance"],
        track_condition=TRACK_CONDITION_NAMES.get(info.get("track_condition_cd") or "", "不明"),
        weather=WEATHER_NAMES.get(info.get("weather_cd") or "", "不明"),
        grade=GRADE_NAMES.get(info.get("grade_cd") or "", ""),
        starter_count=info.get("starter_count") or 0,
        entries=entries,
    )
