"""OTP 段階 4 (E): オッズ軌道特徴 — 研究用コア.

``odds_win_history`` または ``odds_anomaly`` 分前スナップショットから、
実行時点 τ までの観測のみを用いてドリフト等を算出する (リーク防止)。
本番 Stage1 / Meta への配線は Sprint 1 スコープ外 (オフライン ablation 用)。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import NotRequired, TypedDict

import pandas as pd

from vanguard.repositories.race_repository import (
    RacePreRaceWinOddsHistoryPointRow,
    RacePreRaceWinOddsRow,
)

# 設計正本列名 (`odds-time-pipeline-design.md` §5.3)
ODDS_AT_TAU_NOW_COLUMN = "odds_at_tau_now"
DRIFT_60_30_COLUMN = "drift_60_30"
LATE_DRIFT_COLUMN = "late_drift"
POPULARITY_SHIFT_COLUMN = "popularity_shift"
OTP_E_N_SNAPSHOTS_COLUMN = "otp_e_n_snapshots"

OTP_E_TRAJECTORY_FEATURE_COLUMNS: tuple[str, ...] = (
    ODDS_AT_TAU_NOW_COLUMN,
    DRIFT_60_30_COLUMN,
    LATE_DRIFT_COLUMN,
    POPULARITY_SHIFT_COLUMN,
    OTP_E_N_SNAPSHOTS_COLUMN,
)


class OddsTrajectoryPoint(TypedDict):
    """1 時点の単勝オッズ観測."""

    minutes_before: int
    odds: float
    popularity: NotRequired[int | None]


class OddsTrajectoryFeatureRow(TypedDict):
    """馬 x レース単位の軌道特徴 (欠損は NaN)."""

    horse_number: int
    odds_at_tau_now: float
    drift_60_30: float
    late_drift: float
    popularity_shift: float
    otp_e_n_snapshots: int


def _nan_row(horse_number: int) -> OddsTrajectoryFeatureRow:
    nan = float("nan")
    return OddsTrajectoryFeatureRow(
        horse_number=horse_number,
        odds_at_tau_now=nan,
        drift_60_30=nan,
        late_drift=nan,
        popularity_shift=nan,
        otp_e_n_snapshots=0,
    )


def _valid_points_for_tau(
    points: Sequence[OddsTrajectoryPoint],
    *,
    tau_minutes: int,
) -> list[OddsTrajectoryPoint]:
    """τ 時点で未来リークしない観測のみ (発走 ``tau_minutes`` 分前以降の告知は除外)."""
    tau = max(0, int(tau_minutes))
    out: list[OddsTrajectoryPoint] = []
    for raw in points:
        minutes = int(raw["minutes_before"])
        odds = float(raw["odds"])
        if minutes < tau or odds <= 0:
            continue
        row: OddsTrajectoryPoint = {
            "minutes_before": minutes,
            "odds": odds,
        }
        pop = raw.get("popularity")
        if pop is not None:
            row["popularity"] = int(pop)
        out.append(row)
    return out


def _pick_odds_at_anchor(
    valid: Sequence[OddsTrajectoryPoint],
    anchor_minutes: int,
) -> float | None:
    """発走 ``anchor_minutes`` 分前に最も近い (それより早い) 観測オッズ."""
    anchor = int(anchor_minutes)
    candidates = [p for p in valid if int(p["minutes_before"]) >= anchor]
    if not candidates:
        return None
    best = min(candidates, key=lambda p: int(p["minutes_before"]))
    return float(best["odds"])


def _pick_odds_near_tau(valid: Sequence[OddsTrajectoryPoint], *, tau_minutes: int) -> float | None:
    """実行 τ に最も近い観測オッズ (``minutes_before`` が τ に近い方)."""
    if not valid:
        return None
    tau = max(0, int(tau_minutes))
    best = min(valid, key=lambda p: abs(int(p["minutes_before"]) - tau))
    return float(best["odds"])


def _relative_drift(odds_end: float, odds_start: float) -> float:
    if odds_start <= 0 or odds_end <= 0:
        return float("nan")
    return (odds_end - odds_start) / odds_start


def compute_horse_odds_trajectory_features(
    points: Sequence[OddsTrajectoryPoint],
    *,
    horse_number: int,
    tau_minutes: int,
    min_snapshots: int = 2,
) -> OddsTrajectoryFeatureRow:
    """1 頭分の軌道特徴を算出する.

    Args:
        points: 時系列観測 (``minutes_before`` = 発走前分数)。
        horse_number: 馬番 (出力用)。
        tau_minutes: 推論実行時点 τ。これより発走に近い観測は使わない。
        min_snapshots: 有効観測がこれ未満なら全列 NaN。
    """
    valid = _valid_points_for_tau(points, tau_minutes=tau_minutes)
    if len(valid) < min_snapshots:
        return _nan_row(horse_number)

    odds_tau = _pick_odds_near_tau(valid, tau_minutes=tau_minutes)
    odds_60 = _pick_odds_at_anchor(valid, 60)
    odds_30 = _pick_odds_at_anchor(valid, 30)

    drift_60_30 = _relative_drift(odds_30, odds_60) if odds_60 is not None and odds_30 is not None else float("nan")

    tau = max(0, int(tau_minutes))
    late_window = [p for p in valid if tau <= int(p["minutes_before"]) <= 30]
    late_drift = float("nan")
    if len(late_window) >= 2:
        late_sorted = sorted(late_window, key=lambda p: int(p["minutes_before"]), reverse=True)
        o_start = float(late_sorted[0]["odds"])
        o_end = float(late_sorted[-1]["odds"])
        late_drift = _relative_drift(o_end, o_start)
    elif len(valid) >= 2:
        # 30 分以内の告知が DB に無い場合: τ 截止後で発走に最も近い 2 観測を代用 (Sprint 2 研究メモ R-τ-E1)
        nearest = sorted(valid, key=lambda p: int(p["minutes_before"]))[:2]
        late_drift = _relative_drift(float(nearest[1]["odds"]), float(nearest[0]["odds"]))

    pop_shift = float("nan")
    pop_60 = _pick_popularity_at_anchor(valid, 60)
    pop_tau = _pick_popularity_near_tau(valid, tau_minutes=tau_minutes)
    if pop_60 is not None and pop_tau is not None:
        pop_shift = float(pop_tau - pop_60)

    return OddsTrajectoryFeatureRow(
        horse_number=horse_number,
        odds_at_tau_now=float(odds_tau) if odds_tau is not None else float("nan"),
        drift_60_30=drift_60_30,
        late_drift=late_drift,
        popularity_shift=pop_shift,
        otp_e_n_snapshots=len(valid),
    )


def _pick_popularity_at_anchor(
    valid: Sequence[OddsTrajectoryPoint],
    anchor_minutes: int,
) -> int | None:
    anchor = int(anchor_minutes)
    candidates = [p for p in valid if int(p["minutes_before"]) >= anchor and p.get("popularity") is not None]
    if not candidates:
        return None
    best = min(candidates, key=lambda p: int(p["minutes_before"]))
    pop = best.get("popularity")
    return int(pop) if pop is not None else None


def _pick_popularity_near_tau(
    valid: Sequence[OddsTrajectoryPoint],
    *,
    tau_minutes: int,
) -> int | None:
    tau = max(0, int(tau_minutes))
    candidates = [p for p in valid if p.get("popularity") is not None]
    if not candidates:
        return None
    best = min(candidates, key=lambda p: abs(int(p["minutes_before"]) - tau))
    pop = best.get("popularity")
    return int(pop) if pop is not None else None


def points_from_snapshot_odds_by_minute(snapshot: Mapping[int, float]) -> list[OddsTrajectoryPoint]:
    """``odds_anomaly`` 分前キー (分 -> オッズ) から観測列を構築する."""
    out: list[OddsTrajectoryPoint] = []
    for raw_minute, raw_odds in snapshot.items():
        minute = int(raw_minute)
        odds = float(raw_odds)
        if minute <= 0 or odds <= 0:
            continue
        out.append(OddsTrajectoryPoint(minutes_before=minute, odds=odds))
    return out


def resolve_tau_minutes(
    applied_minutes_before: float | int | None,
    *,
    default_tau: int = 30,
) -> int:
    """予測行の ``applied_minutes_before`` を OTP-E の τ に変換する."""
    if applied_minutes_before is None:
        return max(0, default_tau)
    try:
        tau = round(float(applied_minutes_before))
    except (TypeError, ValueError):
        return max(0, default_tau)
    return max(0, int(tau))


def _dedupe_points_by_minute(points: Sequence[OddsTrajectoryPoint]) -> list[OddsTrajectoryPoint]:
    """同一分前の重複告知は最初の行 (最新告知) を残す."""
    seen: dict[int, OddsTrajectoryPoint] = {}
    for point in points:
        minute = int(point["minutes_before"])
        if minute not in seen:
            seen[minute] = point
    return list(seen.values())


def points_from_history_rows(
    rows: Sequence[RacePreRaceWinOddsRow],
) -> dict[int, list[OddsTrajectoryPoint]]:
    """``fetch_race_pre_race_win_odds_history_series`` 戻り値を馬番別にグループ化する."""
    by_horse: dict[int, list[OddsTrajectoryPoint]] = {}
    for raw in rows:
        horse_number = int(raw["horse_number"])
        odds_value = float(raw["odds_value"])
        minutes_before = int(raw["minutes_before_start"])
        if horse_number <= 0 or odds_value <= 0:
            continue
        point: OddsTrajectoryPoint = {
            "minutes_before": minutes_before,
            "odds": odds_value,
        }
        by_horse.setdefault(horse_number, []).append(point)
    return by_horse


def points_from_history_rows_by_race(
    rows: Sequence[RacePreRaceWinOddsHistoryPointRow],
) -> dict[tuple[str, int], list[OddsTrajectoryPoint]]:
    """一括時系列 SQL の戻り値を (race_id, 馬番) 別にグループ化する."""
    grouped: dict[tuple[str, int], list[OddsTrajectoryPoint]] = {}
    for raw in rows:
        race_id = str(raw["race_id"]).strip()
        horse_number = int(raw["horse_number"])
        odds_value = float(raw["odds_value"])
        minutes_before = int(raw["minutes_before_start"])
        if not race_id or horse_number <= 0 or odds_value <= 0:
            continue
        key = (race_id, horse_number)
        grouped.setdefault(key, []).append(
            OddsTrajectoryPoint(minutes_before=minutes_before, odds=odds_value),
        )
    return {key: _dedupe_points_by_minute(pts) for key, pts in grouped.items()}


def compute_race_odds_trajectory_frame(
    points_by_horse: Mapping[int, Sequence[OddsTrajectoryPoint]],
    *,
    tau_minutes: int,
    min_snapshots: int = 2,
) -> pd.DataFrame:
    """レース内全馬の軌道特徴 DataFrame (列は ``OTP_E_TRAJECTORY_FEATURE_COLUMNS``)."""
    rows: list[OddsTrajectoryFeatureRow] = []
    for horse_number in sorted(points_by_horse):
        row = compute_horse_odds_trajectory_features(
            points_by_horse[horse_number],
            horse_number=horse_number,
            tau_minutes=tau_minutes,
            min_snapshots=min_snapshots,
        )
        rows.append(row)
    if not rows:
        return pd.DataFrame(columns=["horse_number", *OTP_E_TRAJECTORY_FEATURE_COLUMNS])
    frame = pd.DataFrame(rows)
    return frame[["horse_number", *OTP_E_TRAJECTORY_FEATURE_COLUMNS]]


def summarize_trajectory_coverage(frame: pd.DataFrame) -> dict[str, float]:
    """プローブ用: 各特徴の非 NaN 率."""
    if frame.empty:
        return {col: 0.0 for col in OTP_E_TRAJECTORY_FEATURE_COLUMNS}
    out: dict[str, float] = {}
    for col in OTP_E_TRAJECTORY_FEATURE_COLUMNS:
        if col not in frame.columns:
            out[col] = 0.0
            continue
        series = pd.to_numeric(frame[col], errors="coerce")
        out[col] = float(series.notna().mean()) if len(series) else 0.0
    return out
