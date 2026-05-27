"""P10 敗因タクソノミー DECISION READ 01-04 (Plan §5.10.4 / Vol.II §05).

race-meta 系 READ 01/02 (Plan §5.9.3) とは別番号である。Decision 層の
boost / penalty として prev_loss 列と race-meta / Pre-Off 列を読む。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from vanguard.analysis.decision_contract import (
    BODY_WEIGHT_TODAY_Z_COLUMN,
    pace_scenario_prob_column,
)
from vanguard.analysis.prev_loss_features import PREV_LOSS_ONE_HOT_COLUMNS

# Plan §5.10.4 / Vol.II §05 カード記載値
P10_DECISION_READ_01_BOOST = 0.05
P10_DECISION_READ_02_BOOST = 0.04
P10_DECISION_READ_03_PENALTY = -0.08
P10_DECISION_READ_04_BOOST = 0.03
P10_DECISION_READ_CONTRIBUTION_CAP = 0.12

P10_READ_01_HIGH_PACE_OPPOSITE_THRESHOLD = 0.35
P10_READ_02_MIN_FINISH = 5
P10_READ_03_BODY_WEIGHT_Z_THRESHOLD = -1.0
P10_READ_04_TRACK_BIAS_MAGNITUDE = 0.15

_HEAVY_TRACK_CONDITIONS = frozenset({"3", "4", "重", "不良"})
_GOOD_TRACK_CONDITIONS = frozenset({"1", "2", "良", "稍重", "稍"})


def _float_value(value: object, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        parsed = float(str(value).strip())
    except ValueError:
        return default
    return parsed if np.isfinite(parsed) else default


def _int_value(value: object, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float) and np.isfinite(value):
        return int(value)
    try:
        return int(str(value).strip())
    except ValueError:
        return default


def _track_condition_label(value: object) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    return str(value).strip()


def _is_heavy_track(condition: object) -> bool:
    label = _track_condition_label(condition)
    return label in _HEAVY_TRACK_CONDITIONS


def _is_good_track(condition: object) -> bool:
    label = _track_condition_label(condition)
    return label in _GOOD_TRACK_CONDITIONS


def compute_p10_decision_read_01_delta(
    *,
    prev_loss_pace: float,
    pace_prob_high: float,
    pace_prob_super_high: float,
) -> float:
    """DECISION READ 01: 展開負けの巻き返し (+0.05)."""
    if prev_loss_pace < 0.5:
        return 0.0
    high_mass = pace_prob_high + pace_prob_super_high
    if high_mass < P10_READ_01_HIGH_PACE_OPPOSITE_THRESHOLD:
        return P10_DECISION_READ_01_BOOST
    return 0.0


def compute_p10_decision_read_02_delta(
    *,
    prev_loss_trouble: float,
    prev_finish_position: int,
) -> float:
    """DECISION READ 02: 不利明けの信頼 (+0.04)."""
    if prev_loss_trouble >= 0.5 and prev_finish_position >= P10_READ_02_MIN_FINISH:
        return P10_DECISION_READ_02_BOOST
    return 0.0


def compute_p10_decision_read_03_delta(
    *,
    prev_loss_condition: float,
    body_weight_today_z: float,
    prev_loss_condition_streak: int = 1,
) -> float:
    """DECISION READ 03: 気配負けの警戒 (NO_BET 寄せ -0.08)."""
    streak_ok = prev_loss_condition_streak >= 2 or prev_loss_condition >= 0.5
    if not streak_ok:
        return 0.0
    if np.isfinite(body_weight_today_z) and body_weight_today_z <= P10_READ_03_BODY_WEIGHT_Z_THRESHOLD:
        return P10_DECISION_READ_03_PENALTY
    if prev_loss_condition >= 0.5 and np.isfinite(body_weight_today_z) and body_weight_today_z < -0.5:
        return P10_DECISION_READ_03_PENALTY * 0.625
    return 0.0


def compute_p10_decision_read_04_delta(
    *,
    prev_loss_track_bias: float,
    track_bias_inner_outer: float,
    prev_track_condition: object,
    current_track_condition: object,
) -> float:
    """DECISION READ 04: 馬場負けの巻き返し (+0.03)."""
    if prev_loss_track_bias < 0.5:
        return 0.0
    if _is_heavy_track(prev_track_condition) and _is_good_track(current_track_condition):
        return P10_DECISION_READ_04_BOOST
    if abs(track_bias_inner_outer) >= P10_READ_04_TRACK_BIAS_MAGNITUDE:
        return P10_DECISION_READ_04_BOOST
    return 0.0


def compute_p10_decision_read_deltas_for_row(row: pd.Series) -> dict[str, float]:
    """1 行分の P10 READ 01-04 delta を列名付きで返す."""
    prev_loss_pace = _float_value(row.get("prev_loss_pace"))
    prev_loss_trouble = _float_value(row.get("prev_loss_trouble"))
    prev_loss_condition = _float_value(row.get("prev_loss_condition"))
    prev_loss_track_bias = _float_value(row.get("prev_loss_track_bias"))
    prev_finish = _int_value(row.get("prev_position"), default=99)

    pace_high = _float_value(row.get(pace_scenario_prob_column("HIGH")))
    pace_super_high = _float_value(row.get(pace_scenario_prob_column("SUPER_HIGH")))
    body_z = _float_value(row.get(BODY_WEIGHT_TODAY_Z_COLUMN), default=float("nan"))
    track_bias_io = _float_value(row.get("track_bias_pred_inner_outer"))

    condition_streak = (
        2 if prev_loss_condition >= 0.5 and _float_value(row.get("prev_loss_condition_prev")) >= 0.5 else 1
    )

    d01 = compute_p10_decision_read_01_delta(
        prev_loss_pace=prev_loss_pace,
        pace_prob_high=pace_high,
        pace_prob_super_high=pace_super_high,
    )
    d02 = compute_p10_decision_read_02_delta(
        prev_loss_trouble=prev_loss_trouble,
        prev_finish_position=prev_finish,
    )
    d03 = compute_p10_decision_read_03_delta(
        prev_loss_condition=prev_loss_condition,
        body_weight_today_z=body_z,
        prev_loss_condition_streak=condition_streak,
    )
    d04 = compute_p10_decision_read_04_delta(
        prev_loss_track_bias=prev_loss_track_bias,
        track_bias_inner_outer=track_bias_io,
        prev_track_condition=row.get("prev_condition", row.get("prev_track_condition")),
        current_track_condition=row.get("track_condition", row.get("condition")),
    )
    return {
        "p10_read_01_pace_reversal": d01,
        "p10_read_02_trouble_trust": d02,
        "p10_read_03_condition_alert": d03,
        "p10_read_04_track_bias_reversal": d04,
    }


def _cap_prev_loss_read_contributions(contributions: dict[str, float]) -> dict[str, float]:
    total_abs = sum(abs(v) for v in contributions.values())
    if total_abs <= P10_DECISION_READ_CONTRIBUTION_CAP or total_abs <= 0.0:
        return contributions
    scale = P10_DECISION_READ_CONTRIBUTION_CAP / total_abs
    return {name: value * scale for name, value in contributions.items()}


def apply_prev_loss_read_score_adjustment(
    base_scores: np.ndarray,
    work_frame: pd.DataFrame,
) -> tuple[np.ndarray, pd.DataFrame]:
    """P10 DECISION READ 01-04 を Decision スコアへ加算する.

    Args:
        base_scores: モデル出力確率 (0-1)。
        work_frame: prev_loss / race-meta / Pre-Off 列を含む行 DataFrame。

    Returns:
        調整後スコアと行ごとの寄与 DataFrame。
    """
    adjusted = base_scores.astype(np.float64, copy=True)
    contrib_rows: list[dict[str, float]] = []
    for i in range(len(work_frame)):
        row = work_frame.iloc[i]
        contribs = compute_p10_decision_read_deltas_for_row(row)
        capped = _cap_prev_loss_read_contributions(contribs)
        delta = sum(capped.values())
        adjusted[i] = float(np.clip(adjusted[i] + delta, 0.0, 1.0))
        row_out = {**capped, "p10_read_delta": delta}
        contrib_rows.append(row_out)
    return adjusted, pd.DataFrame(contrib_rows, index=work_frame.index)


def ensure_prev_loss_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """欠損 prev_loss 列を 0 で補完する (Shadow / スコアリング用)."""
    out = frame.copy()
    for col in PREV_LOSS_ONE_HOT_COLUMNS:
        if col not in out.columns:
            out[col] = 0.0
        else:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0.0)
    if "prev_position" not in out.columns:
        out["prev_position"] = 99
    return out
