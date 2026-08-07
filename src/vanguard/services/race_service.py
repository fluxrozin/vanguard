"""レースデータ取得・加工のサービス層."""

import datetime
import time
import unicodedata
from collections.abc import Sequence
from threading import Lock
from typing import cast

import structlog

from vanguard.analysis.maiden_race import normalize_eligibility_codes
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
    RaceEntryOddsAnomalyRow,
    RacePreRaceWinOddsRow,
    fetch_default_race_date,
    fetch_race_data_timestamp,
    fetch_race_dates,
    fetch_race_entries,
    fetch_race_entry_odds_anomaly,
    fetch_race_ids_with_finish_positions,
    fetch_race_info,
    fetch_race_pre_race_win_odds_from_history,
    fetch_races_by_date,
)
from vanguard.services.race_condition_label import build_race_condition_line
from vanguard.services.race_result_status import (
    compute_result_confirmed,
    compute_result_confirmed_for_races,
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


_UNMEASURABLE_BODY_WEIGHT = 999


def _normalize_body_weight(body_weight: int | None) -> int | None:
    """馬体重を API 向けに正規化する.

    JV では 999 が計量不能を表すため、UI では欠損 (null) として扱う。
    """
    if body_weight is None or body_weight == _UNMEASURABLE_BODY_WEIGHT:
        return None
    return body_weight


def _format_weight_diff(weight_diff: int | None, sign: str | None) -> str:
    """馬体重増減を文字列に整形する.

    JV 想定は「符号なしの増減値 + weight_diff_sign」だが、取り込み先によっては
    weight_diff が負整数のまま格納され、かつ sign も '-' となることがある。
    その場合 ``-`` + ``-4`` となり UI 上でマイナスが二重に見えるため、
    負の数値は符号カラムに依存せず絶対値から ``-`` のみ付与する。

    ``weight_diff == 999`` は計量不能を表す JV センチネルであり、空文字を返す。
    """
    if weight_diff is None or weight_diff == 0:
        return "0"
    magnitude = abs(weight_diff)
    if magnitude == _UNMEASURABLE_BODY_WEIGHT:
        return ""
    if weight_diff < 0:
        return f"-{magnitude}"
    prefix = "-" if sign == "-" else "+"
    return f"{prefix}{magnitude}"


def _resolve_track_type(track_cd: str) -> str:
    """track_cd から芝/ダを判定する."""
    return TRACK_TYPES.get(track_cd, "芝" if int(track_cd) < 50 else "ダ")


_TRACK_ROTATION_RIGHT = frozenset({17, 18, 19, 20, 21, 22, 24, 26, 28})
_TRACK_ROTATION_LEFT = frozenset({11, 12, 13, 14, 15, 16, 23, 25, 27, 53})
_TRACK_ROTATION_STRAIGHT = frozenset({10, 29})


def _resolve_track_rotation(track_cd: str) -> str:
    """track_cd から回り(左/右/直)を返す。判定不能時は空文字."""
    raw = (track_cd or "").strip()
    if not raw:
        return ""
    try:
        code = int(raw)
    except ValueError:
        return ""
    if code in _TRACK_ROTATION_STRAIGHT:
        return "直"
    if code in _TRACK_ROTATION_RIGHT:
        return "右"
    if code in _TRACK_ROTATION_LEFT:
        return "左"
    return ""


def _resolve_course_width(course_type_cd: str | None) -> str:
    """course_type_cd からコース幅 A-E を返す."""
    raw = (course_type_cd or "").strip()
    if not raw:
        return ""
    letter = raw[0].upper()
    if letter in "ABCDE":
        return letter
    return ""


def _build_course_label(track_cd: str, course_type_cd: str | None) -> str:
    """UI 表示用のコース括弧表記を組み立てる。例 (右 B)、(左)、(直)."""
    rotation = _resolve_track_rotation(track_cd)
    width = _resolve_course_width(course_type_cd)
    if not rotation and not width:
        return ""
    if rotation and width:
        return f"({rotation} {width})"
    if rotation:
        return f"({rotation})"
    return f"({width})"


# race_name_bracket が以下の通称のとき、本題より bracket を優先する。
_RACE_NAME_BRACKET_PRIORITY: frozenset[str] = frozenset({"日本ダービー", "オークス"})


def _build_race_name(
    raw_name: str,
    race_number: int,
    *,
    race_name_short_10: str | None = None,
    race_name_netkeiba: str | None = None,
    race_name_bracket: str | None = None,
) -> str:
    """レース名を構築する.

    優先順:
    1. race_name_bracket (日本ダービー・オークスのみ)
    2. race_name(17文字以上なら race_name_short_10 へフォールバック)
    3. race_name_short_10
    4. race_name_netkeiba
    5. `N R` 形式
    """

    def _normalize_name(value: str | None) -> str:
        if value is None:
            return ""
        # 全角英数は半角へ正規化する。
        return unicodedata.normalize("NFKC", value).strip()

    normalized_bracket = _normalize_name(race_name_bracket)
    if normalized_bracket in _RACE_NAME_BRACKET_PRIORITY:
        return normalized_bracket

    normalized_raw = _normalize_name(raw_name)
    normalized_short = _normalize_name(race_name_short_10)
    normalized_netkeiba = _normalize_name(race_name_netkeiba)

    if normalized_raw:
        if len(normalized_raw) <= 16:
            return normalized_raw
        if normalized_short:
            return normalized_short
        if normalized_netkeiba:
            return normalized_netkeiba
        return normalized_raw
    if normalized_short:
        return normalized_short
    if normalized_netkeiba:
        return normalized_netkeiba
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


def get_default_race_date(reference_date: datetime.date | None = None) -> RaceDate:
    """基準日から最も近い開催日 (未来優先) を返す."""
    ref = reference_date or datetime.date.today()
    resolved = fetch_default_race_date(ref)
    return RaceDate(race_date=resolved)


def get_races_by_date(race_date: datetime.date) -> list[RaceSummary]:
    """指定日のレース一覧を返す."""
    rows = fetch_races_by_date(race_date)
    confirmed_by_race = compute_result_confirmed_for_races(
        [(row["race_id"], row.get("data_division")) for row in rows],
    )
    results: list[RaceSummary] = []
    for row in rows:
        race_number = _extract_race_number(row["race_id"])
        results.append(
            RaceSummary(
                race_id=row["race_id"],
                race_name=_build_race_name(
                    row["race_name"] or "",
                    race_number,
                    race_name_short_10=row.get("race_name_short_10"),
                    race_name_netkeiba=row.get("race_name_netkeiba"),
                    race_name_bracket=row.get("race_name_bracket"),
                ),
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
                data_division=row.get("data_division"),
                result_confirmed=confirmed_by_race.get(row["race_id"], False),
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
            body_weight=_normalize_body_weight(row.get("body_weight")),
            weight_diff=_format_weight_diff(row.get("weight_diff"), row.get("weight_diff_sign")),
            odds=row.get("odds"),
            popularity=row.get("popularity"),
            finish_position=row.get("finish_position"),
        )
        for row in entry_rows
    ]

    race_number = _extract_race_number(info["race_id"])
    db_data_timestamp_min, db_data_timestamp_max, db_timestamp_source = fetch_race_data_timestamp(race_id)
    has_finish_in_entries = any(row.get("finish_position") for row in entry_rows)
    finish_race_ids = fetch_race_ids_with_finish_positions([race_id])
    result_confirmed = compute_result_confirmed(
        race_id=race_id,
        data_division=info.get("data_division"),
        has_finish_position=has_finish_in_entries or race_id in finish_race_ids,
    )
    return RaceDetail(
        race_id=info["race_id"],
        race_name=_build_race_name(
            info["race_name"] or "",
            race_number,
            race_name_short_10=info.get("race_name_short_10"),
            race_name_netkeiba=info.get("race_name_netkeiba"),
            race_name_bracket=info.get("race_name_bracket"),
        ),
        race_number=race_number,
        race_date=info["race_date"],
        start_time=info.get("start_time") or "--:--",
        round_number=info.get("round_number"),
        day_number=info.get("day_number"),
        course_name=COURSE_NAMES.get(info["course_cd"], info["course_cd"]),
        track_type=_resolve_track_type(info["track_cd"]),
        distance=info["distance"],
        course_label=_build_course_label(info["track_cd"], info.get("course_type_cd")),
        track_condition=TRACK_CONDITION_NAMES.get(info.get("track_condition_cd") or "", "不明"),
        weather=WEATHER_NAMES.get(info.get("weather_cd") or "", "不明"),
        grade=GRADE_NAMES.get(info.get("grade_cd") or "", ""),
        condition_line=build_race_condition_line(
            race_type_cd=info.get("race_type_cd"),
            qualification_cd=info.get("qualification_cd"),
            weight_class_cd=info.get("weight_class_cd"),
            eligibility_codes=info.get("eligibility_codes"),
            eligibility_name=info.get("eligibility_name"),
        ),
        eligibility_codes=normalize_eligibility_codes(info.get("eligibility_codes")),
        starter_count=info.get("starter_count") or 0,
        data_division=info.get("data_division"),
        result_confirmed=result_confirmed,
        entries=entries,
        db_data_timestamp=db_data_timestamp_max,
        db_data_timestamp_min=db_data_timestamp_min,
        db_data_timestamp_max=db_data_timestamp_max,
        db_timestamp_source=db_timestamp_source,
    )


def get_race_snapshot_odds_by_minute(race_id: str) -> dict[int, dict[int, float]]:
    """指定レースの馬番別スナップショットオッズ(分前)を返す."""
    rows = fetch_race_entry_odds_anomaly(race_id)
    result: dict[int, dict[int, float]] = {}
    for row in rows:
        horse_number = int(row.get("horse_number") or 0)
        if horse_number <= 0:
            continue
        odds_map = _extract_snapshot_odds_by_minute(row)
        if odds_map:
            result[horse_number] = odds_map
    return result


def _resolve_applied_minutes_before_from_history(
    rows: Sequence[RacePreRaceWinOddsRow],
    *,
    odds_by_horse: dict[int, float],
) -> int | None:
    """pre-race 履歴行から参照オッズ時点の発走前分数 (最も発走に近い行) を返す.

    0 は発走時点の告知として扱う。予測実行時刻 (computed) とは独立する。
    """
    minutes_values: list[int] = []
    for row in rows:
        horse_number = int(row["horse_number"])
        if horse_number not in odds_by_horse:
            continue
        minute = int(row["minutes_before_start"])
        if minute < 0:
            continue
        minutes_values.append(minute)
    if not minutes_values:
        return None
    return min(minutes_values)


def get_race_pre_race_win_odds_for_prediction(
    race_id: str,
) -> tuple[dict[int, float], int | None, list[RacePreRaceWinOddsRow]]:
    """予測実行時点の odds_win_history pre-race 最新単勝オッズを返す.

    data_kbn は中間 (1) と前日売最終 (2) のみ採用する。
    発走時刻が分かる場合は announcement_timestamp を発走時刻以前に限定する。

    Returns:
        (馬番 -> オッズ, 参照オッズ時点の発走前分数, 採用した履歴行)。
        データが無い場合は ({}, None, [])。
    """
    rows = fetch_race_pre_race_win_odds_from_history(race_id)
    if not rows:
        return {}, None, []
    odds_by_horse: dict[int, float] = {}
    for row in rows:
        horse_number = int(row["horse_number"])
        odds_value = float(row["odds_value"])
        if horse_number <= 0 or odds_value <= 0:
            continue
        odds_by_horse[horse_number] = odds_value
    if not odds_by_horse:
        return {}, None, []
    applied = _resolve_applied_minutes_before_from_history(rows, odds_by_horse=odds_by_horse)
    return odds_by_horse, applied, rows


def _extract_snapshot_odds_by_minute(row: RaceEntryOddsAnomalyRow) -> dict[int, float]:
    odds_anomaly = row.get("odds_anomaly")
    if not isinstance(odds_anomaly, dict):
        return {}
    snapshots = odds_anomaly.get("snapshots")
    minutes_map = odds_anomaly.get("snapshot_minutes_before")
    if not isinstance(snapshots, dict) or not isinstance(minutes_map, dict):
        return {}
    minutes_lookup: dict[str, object] = {k: v for k, v in minutes_map.items() if isinstance(k, str)}
    output: dict[int, float] = {}
    for key, raw_odds in snapshots.items():
        if not isinstance(key, str):
            continue
        raw_minutes = minutes_lookup.get(key)
        if not isinstance(raw_minutes, (int, float)):
            continue
        if isinstance(raw_odds, bool) or not isinstance(raw_odds, (int, float)):
            continue
        odds = float(raw_odds)
        minute = int(raw_minutes)
        if minute <= 0 or odds <= 0:
            continue
        output[minute] = odds
    return output


def compute_minutes_before_start(*, race_date: datetime.date, start_time: str) -> int | None:
    """発走までの残り分数 (JST) を返す. 算出不能時は None."""
    start_time_text = (start_time or "").strip()
    parts = start_time_text.split(":")
    if len(parts) != 2:
        return None
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    start_at = datetime.datetime.combine(
        race_date,
        datetime.time(hour=hour, minute=minute),
        tzinfo=datetime.timezone(datetime.timedelta(hours=9)),
    )
    now = datetime.datetime.now(tz=start_at.tzinfo)
    return int((start_at - now).total_seconds() // 60)


def _t6_coverage_from_odds_anomaly(
    rows: Sequence[RaceEntryOddsAnomalyRow],
    *,
    expected: int,
) -> tuple[float, int]:
    """odds_anomaly.snapshots.t6 のカバレッジ比率を返す."""
    t6_count = 0
    for row in rows:
        odds_anomaly = row.get("odds_anomaly")
        if not isinstance(odds_anomaly, dict):
            continue
        snapshots = odds_anomaly.get("snapshots")
        if not isinstance(snapshots, dict):
            continue
        raw = cast(dict[str, object], snapshots).get("t6")
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            continue
        if float(raw) > 0:
            t6_count += 1
    ratio = t6_count / expected if expected > 0 else 0.0
    return ratio, t6_count


def _pre_race_odds_coverage_from_history(*, race_id: str, expected: int) -> float:
    """odds_win_history の pre-race 最新単勝オッズカバレッジ比率を返す."""
    if expected <= 0:
        return 0.0
    rows = fetch_race_pre_race_win_odds_from_history(race_id)
    covered = sum(1 for row in rows if float(row["odds_value"]) > 0)
    return covered / expected


def _resolve_t6_coverage_expected(*, starter_count: int, entry_row_count: int) -> int:
    """t6 カバレッジ分母を決定する.

    出走馬名表と本番出馬表の併存などで starter_count が約 2 倍になっているときは、
    代表区分の取得件数を優先する (自動予測が t6_ratio=0.5 で止まるのを防ぐ)。
    """
    if entry_row_count <= 0:
        return starter_count if starter_count > 0 else 1
    if starter_count <= 0:
        return entry_row_count
    if starter_count >= entry_row_count * 2:
        return entry_row_count
    return starter_count


def is_t6_odds_ready(*, race_id: str, starter_count: int, coverage_ratio: float) -> tuple[bool, float]:
    """t6 オッズスナップショットのカバレッジが閾値以上か判定する.

    odds_anomaly.t6 が未到着のときは odds_win_history の pre-race 最新値で代替判定する。
    """
    rows = fetch_race_entry_odds_anomaly(race_id)
    expected = _resolve_t6_coverage_expected(
        starter_count=starter_count,
        entry_row_count=len(rows),
    )
    anomaly_ratio, _ = _t6_coverage_from_odds_anomaly(rows, expected=expected)
    if anomaly_ratio >= coverage_ratio:
        return True, anomaly_ratio

    history_ratio = _pre_race_odds_coverage_from_history(race_id=race_id, expected=expected)
    ratio = max(anomaly_ratio, history_ratio)
    if ratio < coverage_ratio:
        logger.info(
            "t6 カバレッジ不足",
            race_id=race_id,
            starter_count=starter_count,
            expected=expected,
            entry_rows=len(rows),
            anomaly_ratio=round(anomaly_ratio, 3),
            history_ratio=round(history_ratio, 3),
            threshold=coverage_ratio,
        )
    return ratio >= coverage_ratio, ratio
