"""レース結果確定判定 (UI / 評価表示用).

JV ``data_division`` の瞬間値だけに依存すると、土曜夜の出馬表 (2) 再配信で
確定済みレースが未確定扱いになるため、払戻・着順も併用する。
"""

from __future__ import annotations

from collections.abc import Sequence

from vanguard.repositories.payout_repository import (
    fetch_payouts_for_race,
    fetch_race_ids_with_payouts,
)
from vanguard.repositories.race_repository import fetch_race_ids_with_finish_positions

_RESULT_DIVISIONS = frozenset({"3", "4", "5", "6", "7"})


def is_data_division_result_confirmed(data_division: str | None) -> bool:
    """``data_division`` が速報〜成績 (3-7) かどうか."""
    return (data_division or "").strip() in _RESULT_DIVISIONS


def race_has_finalized_payouts(race_id: str) -> bool:
    """当該レースの確定払戻が DB に存在するか."""
    payout_rows = fetch_payouts_for_race(race_id)
    return any(int(row.get("payout_amount") or 0) > 0 for row in payout_rows)


def compute_result_confirmed(
    *,
    race_id: str,
    data_division: str | None,
    has_finish_position: bool = False,
    has_payouts: bool | None = None,
) -> bool:
    """レース結果確定シグナルを統合して判定する."""
    if is_data_division_result_confirmed(data_division):
        return True
    if has_finish_position:
        return True
    if has_payouts is True:
        return True
    if has_payouts is False:
        return False
    return race_has_finalized_payouts(race_id)


def compute_result_confirmed_for_races(
    rows: Sequence[tuple[str, str | None]],
) -> dict[str, bool]:
    """複数レースの ``result_confirmed`` をバッチで計算する."""
    if not rows:
        return {}
    race_ids = [race_id for race_id, _ in rows]
    payout_ids = fetch_race_ids_with_payouts(race_ids)
    finish_ids = fetch_race_ids_with_finish_positions(race_ids)
    return {
        race_id: compute_result_confirmed(
            race_id=race_id,
            data_division=data_division,
            has_finish_position=race_id in finish_ids,
            has_payouts=race_id in payout_ids,
        )
        for race_id, data_division in rows
    }
