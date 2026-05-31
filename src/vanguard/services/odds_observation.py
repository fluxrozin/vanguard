"""OddsObservation の構築・比較 — 観測契約統一 (Phase C)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from vanguard.models.odds_observation import OddsObservation, OddsObservationSource
from vanguard.models.race import RaceDetail
from vanguard.repositories.race_repository import RacePreRaceWinOddsRow


def build_odds_observations(
    detail: RaceDetail,
    *,
    source: OddsObservationSource,
    applied_minutes_before: int | None,
    history_rows: Sequence[RacePreRaceWinOddsRow] | None = None,
) -> list[OddsObservation]:
    """スナップショット適用後の出走表から観測リストを構築する."""
    minutes_by_horse: dict[int, int] = {}
    announcement_by_horse: dict[int, datetime | None] = {}
    if history_rows:
        for row in history_rows:
            horse_number = int(row["horse_number"])
            minute = int(row["minutes_before_start"])
            if minute < 0:
                continue
            minutes_by_horse[horse_number] = minute
            announcement_by_horse[horse_number] = row.get("announcement_timestamp")

    observations: list[OddsObservation] = []
    for entry in detail.entries:
        if entry.odds is None or entry.odds <= 0:
            continue
        horse_number = int(entry.horse_number)
        tau = minutes_by_horse.get(horse_number, applied_minutes_before)
        if tau is None:
            continue
        observations.append(
            OddsObservation(
                horse_number=horse_number,
                odds_value=float(entry.odds),
                minutes_before_start=int(tau),
                source=source,
                announcement_timestamp=announcement_by_horse.get(horse_number),
            )
        )
    return observations


def odds_observations_equal(
    left: Sequence[OddsObservation],
    right: Sequence[OddsObservation],
) -> bool:
    """観測集合が同一か (馬番・値・τ・出所)."""

    def _key(obs: OddsObservation) -> tuple[int, float, int, str]:
        return (obs.horse_number, obs.odds_value, obs.minutes_before_start, obs.source)

    return sorted(left, key=_key) == sorted(right, key=_key)


def odds_by_horse_number(observations: Sequence[OddsObservation]) -> dict[int, float]:
    """Meta / ポートフォリオ入力用の馬番→オッズ辞書."""
    return {obs.horse_number: obs.odds_value for obs in observations}
