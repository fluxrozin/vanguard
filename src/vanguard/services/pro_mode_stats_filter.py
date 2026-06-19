"""本格モード (PRO) 集計から PLAY mode を除外するフィルタ (P17 Stage 1)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

SESSION_MODE_FIELD = "session_mode"
MONITOR_ONLY_FIELD = "monitor_only"
STATS_COLLECTION_EXCLUDED_FIELD = "stats_collection_excluded"
DEFAULT_SESSION_MODE = "pro"


def session_mode_of(record: Mapping[str, Any]) -> str:
    """レコードから session_mode を取得する (未指定時 pro)."""
    raw = record.get(SESSION_MODE_FIELD, DEFAULT_SESSION_MODE)
    return str(raw) if raw is not None else DEFAULT_SESSION_MODE


def is_monitor_only_record(record: Mapping[str, Any]) -> bool:
    """monitor_only / シャドウ実績など採用ゲート集計から除外する行か."""
    if record.get(MONITOR_ONLY_FIELD) is True:
        return True
    if record.get(STATS_COLLECTION_EXCLUDED_FIELD) is True:
        return True
    raw_mode = record.get("collection_mode")
    return isinstance(raw_mode, str) and raw_mode.strip().lower() == "monitor_only"


def is_pro_mode_record(record: Mapping[str, Any]) -> bool:
    """本格モード集計対象か (PLAY mode · monitor_only は False)."""
    if session_mode_of(record) == "play":
        return False
    return not is_monitor_only_record(record)


def filter_pro_mode_records(records: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """PLAY mode · monitor_only を除外した PRO 集計用レコードリスト."""
    return [dict(record) for record in records if is_pro_mode_record(record)]


def aggregate_pro_mode_n_bets(records: Iterable[Mapping[str, Any]]) -> int:
    """PRO mode レコードの n_bets 合計 (PLAY · monitor_only 混入ゼロを保証)."""
    total = 0
    for record in records:
        if not is_pro_mode_record(record):
            continue
        raw = record.get("n_bets", 0)
        total += int(raw) if raw is not None else 0
    return total


def should_include_in_pro_bankroll_log(entry: Mapping[str, Any]) -> bool:
    """bankroll_log.jsonl 行が本格モード集計対象か."""
    return is_pro_mode_record(entry)


def exclude_play_from_mvp_weekly_bet_rows(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """mvp_weekly 集計入力から PLAY mode · monitor_only 行を除外する."""
    return filter_pro_mode_records(rows)
