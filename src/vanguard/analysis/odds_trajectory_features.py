"""OTP 段階 4 (E): オッズ軌道特徴 — 研究用コア.

``odds_win_history`` または ``odds_anomaly`` 分前スナップショットから、
実行時点 τ までの観測のみを用いてドリフト等を算出する (リーク防止)。

Phase T T6 — T-30 Layer1 契約 (``prediction_cutoff = t6 = 発走30分前``):
- 使ってよい: t2〜t6 のオッズ・人気順位・変化・欠損フラグ (いずれも発走 30 分前以降の告知)
- 使ってはいけない: t6 より後のオッズ、最終オッズ、確定オッズ、レース後人気、払戻後データ
- t1 は時刻非固定のため初回 ablation では除外
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NotRequired, TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.repositories.race_repository import (
    RacePreRaceWinOddsHistoryPointRow,
    RacePreRaceWinOddsRow,
)

logger = structlog.get_logger()

# T-30 Layer1 契約: 発走 30 分前 (t6) を予測境界とする
T30_PREDICTION_CUTOFF_MINUTES = 30
# odds_anomaly.snapshots (t2〜t6) の DB 格納開始日 (これより前はスナップ無し)
ODDS_SNAPSHOT_AVAILABLE_FROM = "2025-01-01"
SNAPSHOT_EVAL_WINDOW_KEY = "eval_2025_01_2026_02_snapshot"
SNAPSHOT_EVAL_END = "2026-02-28"
ODDS_TRAJECTORY_SNAPSHOT_KEYS: tuple[str, ...] = ("t2", "t3", "t4", "t5", "t6")
ODDS_TRAJECTORY_SNAPSHOT_MINUTES_BEFORE: dict[str, int] = {
    "t2": 240,
    "t3": 120,
    "t4": 90,
    "t5": 60,
    "t6": 30,
}
ODDS_TRAJECTORY_T2_T6_DELTA_PAIRS: tuple[tuple[str, str], ...] = (
    ("t2", "t6"),
    ("t3", "t6"),
    ("t4", "t6"),
    ("t5", "t6"),
)
ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS: tuple[str, ...] = (
    "log_odds_delta_t2_t6",
    "log_odds_delta_t3_t6",
    "log_odds_delta_t4_t6",
    "log_odds_delta_t5_t6",
    "rank_delta_t2_t6",
    "rank_delta_t3_t6",
    "rank_delta_t4_t6",
    "rank_delta_t5_t6",
    "implied_prob_delta_t2_t6",
    "implied_prob_delta_t5_t6",
    "num_odds_down_steps_t2_t6",
    "num_odds_up_steps_t2_t6",
    "odds_log_volatility_t2_t6",
    "max_log_odds_jump_t2_t6",
    "missing_snapshot_count_t2_t6",
)
FEATURE_SET_ODDS_TRAJECTORY_T2_TO_T6 = "odds_trajectory_features_t2_to_t6"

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


class OddsTrajectoryT2T6FeatureRow(TypedDict):
    """T-30 契約の t2〜t6 軌道特徴 (馬 x レース)."""

    horse_number: int
    log_odds_delta_t2_t6: float
    log_odds_delta_t3_t6: float
    log_odds_delta_t4_t6: float
    log_odds_delta_t5_t6: float
    rank_delta_t2_t6: float
    rank_delta_t3_t6: float
    rank_delta_t4_t6: float
    rank_delta_t5_t6: float
    implied_prob_delta_t2_t6: float
    implied_prob_delta_t5_t6: float
    num_odds_down_steps_t2_t6: float
    num_odds_up_steps_t2_t6: float
    odds_log_volatility_t2_t6: float
    max_log_odds_jump_t2_t6: float
    missing_snapshot_count_t2_t6: float


def _nan_t2_t6_row(horse_number: int) -> OddsTrajectoryT2T6FeatureRow:
    nan = float("nan")
    return OddsTrajectoryT2T6FeatureRow(
        horse_number=horse_number,
        log_odds_delta_t2_t6=nan,
        log_odds_delta_t3_t6=nan,
        log_odds_delta_t4_t6=nan,
        log_odds_delta_t5_t6=nan,
        rank_delta_t2_t6=nan,
        rank_delta_t3_t6=nan,
        rank_delta_t4_t6=nan,
        rank_delta_t5_t6=nan,
        implied_prob_delta_t2_t6=nan,
        implied_prob_delta_t5_t6=nan,
        num_odds_down_steps_t2_t6=nan,
        num_odds_up_steps_t2_t6=nan,
        odds_log_volatility_t2_t6=nan,
        max_log_odds_jump_t2_t6=nan,
        missing_snapshot_count_t2_t6=nan,
    )


def _safe_log_odds(odds: float) -> float:
    if odds <= 0 or not math.isfinite(odds):
        return float("nan")
    return float(math.log(odds))


def _safe_implied_prob(odds: float) -> float:
    if odds <= 0 or not math.isfinite(odds):
        return float("nan")
    return float(1.0 / odds)


def _odds_by_snapshot_key(
    snapshots: Mapping[str, float | None],
) -> dict[str, float]:
    """スナップショットキー t2〜t6 の正のオッズのみ抽出."""
    out: dict[str, float] = {}
    for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS:
        raw = snapshots.get(key)
        if raw is None:
            continue
        odds = float(raw)
        if odds > 0 and math.isfinite(odds):
            out[key] = odds
    return out


def _ranks_by_snapshot_key(
    odds_by_key: Mapping[str, float],
    ranks: Mapping[str, int | None] | None = None,
) -> dict[str, float]:
    """各スナップショットの人気順位 (1=本命). 未指定時はオッズから単独では算出不可."""
    out: dict[str, float] = {}
    if ranks is not None:
        for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS:
            if key not in odds_by_key:
                continue
            raw = ranks.get(key)
            if raw is not None and int(raw) > 0:
                out[key] = float(int(raw))
    return out


def compute_race_snapshot_ranks(odds_frame: pd.DataFrame, *, odds_col_prefix: str = "odds_snap_") -> pd.DataFrame:
    """レース内で各スナップショットキーのオッズ昇順人気順位を付与する."""
    work = odds_frame.copy()
    for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS:
        odds_col = f"{odds_col_prefix}{key}"
        rank_col = f"rank_snap_{key}"
        if odds_col not in work.columns:
            work[rank_col] = np.nan
            continue
        odds = pd.to_numeric(work[odds_col], errors="coerce")
        work[rank_col] = odds.groupby(work["race_id"], sort=False).rank(method="min", ascending=True)
        invalid = ~np.isfinite(odds.to_numpy(dtype=np.float64, copy=False)) | (odds <= 0)
        work.loc[invalid, rank_col] = np.nan
    return work


def compute_horse_odds_trajectory_t2_t6_features(
    snapshots: Mapping[str, float | None],
    *,
    horse_number: int,
    ranks: Mapping[str, int | None] | None = None,
    tau_minutes: int = T30_PREDICTION_CUTOFF_MINUTES,
) -> OddsTrajectoryT2T6FeatureRow:
    """t2〜t6 スナップショットから T-30 契約の軌道特徴を算出する."""
    if int(tau_minutes) != T30_PREDICTION_CUTOFF_MINUTES:
        msg = f"tau_minutes は {T30_PREDICTION_CUTOFF_MINUTES} 固定 (got {tau_minutes})"
        raise ValueError(msg)

    odds_by_key = _odds_by_snapshot_key(snapshots)
    if "t6" not in odds_by_key:
        row = dict(_nan_t2_t6_row(horse_number))
        row["missing_snapshot_count_t2_t6"] = float(len(ODDS_TRAJECTORY_SNAPSHOT_KEYS))
        return cast(OddsTrajectoryT2T6FeatureRow, row)

    rank_by_key = _ranks_by_snapshot_key(odds_by_key, ranks=ranks)
    odds_t6 = odds_by_key["t6"]
    log_t6 = _safe_log_odds(odds_t6)
    ip_t6 = _safe_implied_prob(odds_t6)
    rank_t6 = rank_by_key.get("t6")

    row: dict[str, object] = dict(_nan_t2_t6_row(horse_number))
    missing = sum(1 for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS if key not in odds_by_key)
    row["missing_snapshot_count_t2_t6"] = float(missing)

    for start_key, end_key in ODDS_TRAJECTORY_T2_T6_DELTA_PAIRS:
        if end_key != "t6":
            continue
        start_odds = odds_by_key.get(start_key)
        if start_odds is None:
            continue
        log_start = _safe_log_odds(start_odds)
        ip_start = _safe_implied_prob(start_odds)
        if math.isfinite(log_start) and math.isfinite(log_t6):
            row[f"log_odds_delta_{start_key}_t6"] = log_t6 - log_start
        if math.isfinite(ip_start) and math.isfinite(ip_t6) and start_key in ("t2", "t5"):
            row[f"implied_prob_delta_{start_key}_t6"] = ip_t6 - ip_start
        start_rank = rank_by_key.get(start_key)
        if start_rank is not None and rank_t6 is not None:
            row[f"rank_delta_{start_key}_t6"] = float(rank_t6 - start_rank)

    ordered_keys = [k for k in ODDS_TRAJECTORY_SNAPSHOT_KEYS if k in odds_by_key]
    log_series = [_safe_log_odds(odds_by_key[k]) for k in ordered_keys]
    finite_logs = [v for v in log_series if math.isfinite(v)]
    if len(finite_logs) >= 2:
        row["odds_log_volatility_t2_t6"] = float(np.std(finite_logs, ddof=0))
        jumps = [abs(finite_logs[i] - finite_logs[i - 1]) for i in range(1, len(finite_logs))]
        row["max_log_odds_jump_t2_t6"] = float(max(jumps))

    down_steps = 0
    up_steps = 0
    for i in range(1, len(ordered_keys)):
        prev_odds = odds_by_key[ordered_keys[i - 1]]
        curr_odds = odds_by_key[ordered_keys[i]]
        if curr_odds < prev_odds:
            down_steps += 1
        elif curr_odds > prev_odds:
            up_steps += 1
    if ordered_keys:
        row["num_odds_down_steps_t2_t6"] = float(down_steps)
        row["num_odds_up_steps_t2_t6"] = float(up_steps)

    return cast(OddsTrajectoryT2T6FeatureRow, row)


def compute_race_odds_trajectory_t2_t6_frame(
    odds_frame: pd.DataFrame,
    *,
    odds_col_prefix: str = "odds_snap_",
    rank_col_prefix: str = "rank_snap_",
    tau_minutes: int = T30_PREDICTION_CUTOFF_MINUTES,
) -> pd.DataFrame:
    """レース内全馬の t2〜t6 軌道特徴 DataFrame."""
    rows: list[OddsTrajectoryT2T6FeatureRow] = []
    for _, horse_row in odds_frame.iterrows():
        horse_number = int(horse_row["horse_number"])
        snapshots: dict[str, float | None] = {}
        ranks: dict[str, int | None] = {}
        for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS:
            odds_col = f"{odds_col_prefix}{key}"
            rank_col = f"{rank_col_prefix}{key}"
            if odds_col in horse_row.index:
                raw_odds = horse_row[odds_col]
                snapshots[key] = float(raw_odds) if pd.notna(raw_odds) else None
            if rank_col in horse_row.index:
                raw_rank = horse_row[rank_col]
                ranks[key] = int(raw_rank) if pd.notna(raw_rank) else None
        rows.append(
            compute_horse_odds_trajectory_t2_t6_features(
                snapshots,
                horse_number=horse_number,
                ranks=ranks,
                tau_minutes=tau_minutes,
            )
        )
    if not rows:
        return pd.DataFrame(columns=["horse_number", *ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS])
    frame = pd.DataFrame(rows)
    return frame[["horse_number", *ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS]]


def _race_date_bounds_from_frame(frame: pd.DataFrame) -> tuple[str, str] | None:
    if "race_date" not in frame.columns:
        return None
    parsed = pd.to_datetime(frame["race_date"], errors="coerce").dt.date
    parsed = parsed.dropna()
    if parsed.empty:
        return None
    start = parsed.min()
    end = parsed.max()
    return start.isoformat(), end.isoformat()


def append_odds_trajectory_t2_t6_features_from_snapshots(
    frame: pd.DataFrame,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
    statement_timeout_ms: int | None = 120_000,
) -> pd.DataFrame:
    """``odds_anomaly.snapshots`` t2〜t6 から軌道特徴列を付与する (T-30 契約)."""
    from vanguard.analysis.data_loader import load_odds_snapshot

    work = frame.copy()
    work["race_id"] = work["race_id"].astype(str).str.strip()
    work["horse_number"] = pd.to_numeric(work["horse_number"], errors="coerce").astype(int)

    bounds = _race_date_bounds_from_frame(work)
    raw_start = start_date or (bounds[0] if bounds else None)
    load_start = max(raw_start, ODDS_SNAPSHOT_AVAILABLE_FROM) if raw_start is not None else ODDS_SNAPSHOT_AVAILABLE_FROM
    load_end = end_date or (bounds[1] if bounds else None)

    for key in ODDS_TRAJECTORY_SNAPSHOT_KEYS:
        snap = load_odds_snapshot(
            load_start,
            load_end,
            snapshot_key=key,
            statement_timeout_ms=statement_timeout_ms,
        )
        if snap.empty:
            work[f"odds_snap_{key}"] = np.nan
            continue
        snap = snap.copy()
        snap["race_id"] = snap["race_id"].astype(str).str.strip()
        snap["horse_number"] = pd.to_numeric(snap["horse_number"], errors="coerce").astype(int)
        snap = snap.drop_duplicates(subset=["race_id", "horse_number"], keep="first")
        merged = work[["race_id", "horse_number"]].merge(
            snap[["race_id", "horse_number", "odds_snapshot"]],
            on=["race_id", "horse_number"],
            how="left",
        )
        work[f"odds_snap_{key}"] = pd.to_numeric(merged["odds_snapshot"], errors="coerce")

    snap_cols = ["race_id", "horse_number", *[f"odds_snap_{k}" for k in ODDS_TRAJECTORY_SNAPSHOT_KEYS]]
    ranked = compute_race_snapshot_ranks(work[snap_cols])
    feat_parts: list[pd.DataFrame] = []
    for race_id, _grp in work.groupby("race_id", observed=True):
        race_odds = ranked.loc[ranked["race_id"] == race_id].copy()
        feat = compute_race_odds_trajectory_t2_t6_frame(race_odds)
        feat["race_id"] = race_id
        feat_parts.append(feat)
    if not feat_parts:
        for col in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS:
            work[col] = np.nan
        return work

    feat_df = pd.concat(feat_parts, ignore_index=True)
    work = work.merge(feat_df, on=["race_id", "horse_number"], how="left", validate="many_to_one")
    for col in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS:
        if col not in work.columns:
            work[col] = np.nan

    drop_cols = [f"odds_snap_{k}" for k in ODDS_TRAJECTORY_SNAPSHOT_KEYS]
    drop_cols += [f"rank_snap_{k}" for k in ODDS_TRAJECTORY_SNAPSHOT_KEYS]
    work = work.drop(columns=[c for c in drop_cols if c in work.columns], errors="ignore")

    coverage = {
        col: float(pd.to_numeric(work[col], errors="coerce").notna().mean())
        for col in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS
    }
    logger.info("t2_t6_trajectory_features_attached", coverage=coverage, n_rows=len(work))
    return work


def summarize_t2_t6_trajectory_coverage(frame: pd.DataFrame) -> dict[str, float]:
    """t2〜t6 軌道特徴の非 NaN 率."""
    if frame.empty:
        return {col: 0.0 for col in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS}
    out: dict[str, float] = {}
    for col in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS:
        if col not in frame.columns:
            out[col] = 0.0
            continue
        series = pd.to_numeric(frame[col], errors="coerce")
        out[col] = float(series.notna().mean()) if len(series) else 0.0
    return out


def filter_frame_to_snapshot_available_period(frame: pd.DataFrame) -> pd.DataFrame:
    """スナップショットが存在する期間 (``ODDS_SNAPSHOT_AVAILABLE_FROM`` 以降) の行だけ返す."""
    if "race_date" not in frame.columns:
        msg = "race_date 列が無い"
        raise ValueError(msg)
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = dates >= pd.Timestamp(ODDS_SNAPSHOT_AVAILABLE_FROM)
    return frame.loc[mask].copy()


def snapshot_available_eval_mask(frame: pd.DataFrame) -> pd.Series:
    """軌道 ablation 用 eval 窓: 2025-01-01 〜 ``SNAPSHOT_EVAL_END``."""
    if "race_date" not in frame.columns:
        msg = "race_date 列が無い"
        raise ValueError(msg)
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(ODDS_SNAPSHOT_AVAILABLE_FROM)) & (dates <= pd.Timestamp(SNAPSHOT_EVAL_END))


def count_snapshot_eval_races(frame: pd.DataFrame) -> int:
    """軌道 ablation 比較窓のレース数 (race_id ユニーク)."""
    subset = frame.loc[snapshot_available_eval_mask(frame)]
    if subset.empty or "race_id" not in subset.columns:
        return 0
    return int(subset["race_id"].nunique())


def write_snapshot_eval_oof_window(
    oof: pd.DataFrame,
    *,
    output_root: Path,
) -> dict[str, Path]:
    """スナップ有効期間のみの OOF CSV を 1 窓で書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    filtered = filter_frame_to_snapshot_available_period(oof)
    filtered = filtered.loc[snapshot_available_eval_mask(filtered)]
    path = output_root / f"oof_predictions_{SNAPSHOT_EVAL_WINDOW_KEY}.csv"
    filtered.to_csv(path, index=False)
    return {SNAPSHOT_EVAL_WINDOW_KEY: path}


def t30_layer1_contract_summary() -> dict[str, object]:
    """T-30 Layer1 契約の要約 (evidence 用)."""
    return {
        "prediction_cutoff": "t6",
        "prediction_cutoff_minutes_before_start": T30_PREDICTION_CUTOFF_MINUTES,
        "odds_snapshot_available_from": ODDS_SNAPSHOT_AVAILABLE_FROM,
        "snapshot_eval_window": {
            "key": SNAPSHOT_EVAL_WINDOW_KEY,
            "start": ODDS_SNAPSHOT_AVAILABLE_FROM,
            "end": SNAPSHOT_EVAL_END,
        },
        "allowed_snapshot_keys": list(ODDS_TRAJECTORY_SNAPSHOT_KEYS),
        "allowed_snapshot_minutes_before": dict(ODDS_TRAJECTORY_SNAPSHOT_MINUTES_BEFORE),
        "excluded": [
            "t6より後のオッズ",
            "最終オッズ",
            "確定オッズ",
            "レース後人気",
            "払戻後データ",
            "t1 (初回 ablation 除外)",
            f"スナップ比較窓外 (eval 窓は {ODDS_SNAPSHOT_AVAILABLE_FROM} 〜 {SNAPSHOT_EVAL_END})",
        ],
        "feature_columns": list(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS),
        "feature_set_id": FEATURE_SET_ODDS_TRAJECTORY_T2_TO_T6,
    }
