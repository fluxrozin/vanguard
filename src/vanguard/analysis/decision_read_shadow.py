"""DECISION READ 01/02 の Shadow 寄与評価 (Plan §5.9.3 / Gate 3 P9).

層 B オフライン評価用。本番 Decision スコア配線前に race-meta delta の
発火件数・合計寄与を集計する。
"""

from __future__ import annotations

from typing import Any, TypedDict

import pandas as pd

from vanguard.analysis.decision_contract import (
    PACE_CONTROLLER_STRENGTH_COLUMN,
    pace_scenario_prob_column,
)
from vanguard.analysis.decision_race_meta_wiring import (
    compute_decision_read_01_delta,
    compute_decision_read_02_delta,
)


class DecisionReadShadowSummary(TypedDict):
    """READ 01/02 Shadow 集計."""

    n_rows: int
    read_01_fired: int
    read_02_fired: int
    read_01_total_delta: float
    read_02_total_delta: float
    read_combined_total_delta: float
    read_01_fire_rate: float
    read_02_fire_rate: float


def derive_style_pred(
    *,
    horse_front_runner_prob: float,
    horse_stalker_prob: float,
    horse_closer_prob: float,
) -> str:
    """脚質確率から style_pred ラベルを近似する (Shadow 用)."""
    probs = {
        "逃げ": horse_front_runner_prob,
        "差し": horse_stalker_prob,
        "追込": horse_closer_prob,
    }
    return max(probs.items(), key=lambda item: item[1])[0]


def compute_decision_read_deltas_for_row(row: pd.Series) -> tuple[float, float]:
    """1 行分の READ 01/02 delta を返す."""
    style = derive_style_pred(
        horse_front_runner_prob=float(row.get("horse_front_runner_prob", 0.0) or 0.0),
        horse_stalker_prob=float(row.get("horse_stalker_prob", 0.0) or 0.0),
        horse_closer_prob=float(row.get("horse_closer_prob", 0.0) or 0.0),
    )
    d01 = compute_decision_read_01_delta(
        style_pred=style,
        pace_scenario_prob_high=float(row.get(pace_scenario_prob_column("HIGH"), 0.0) or 0.0),
    )
    d02 = compute_decision_read_02_delta(
        pace_controller_strength=float(row.get(PACE_CONTROLLER_STRENGTH_COLUMN, 0.0) or 0.0),
        pace_scenario_prob_super_slow=float(row.get(pace_scenario_prob_column("SUPER_SLOW"), 0.0) or 0.0),
    )
    return d01, d02


def evaluate_decision_read_shadow(
    decision_df: pd.DataFrame,
    *,
    predictions: pd.DataFrame | None = None,
) -> DecisionReadShadowSummary:
    """Decision v0.2+race-meta 行から READ 01/02 Shadow 寄与を集計する."""
    required = [
        pace_scenario_prob_column("HIGH"),
        pace_scenario_prob_column("SUPER_SLOW"),
        PACE_CONTROLLER_STRENGTH_COLUMN,
    ]
    missing = [c for c in required if c not in decision_df.columns]
    if missing:
        msg = f"race-meta 列が不足: {missing}"
        raise ValueError(msg)

    work = decision_df.copy()
    style_cols = ("horse_front_runner_prob", "horse_stalker_prob", "horse_closer_prob")
    if predictions is not None and any(c in predictions.columns for c in style_cols):
        pred = predictions.copy()
        pred["race_id"] = pred["race_id"].astype(str)
        merge_cols = ["race_id", "horse_number", *[c for c in style_cols if c in pred.columns]]
        work = work.merge(pred[merge_cols], on=["race_id", "horse_number"], how="left")

    n = len(work)
    if n == 0:
        return DecisionReadShadowSummary(
            n_rows=0,
            read_01_fired=0,
            read_02_fired=0,
            read_01_total_delta=0.0,
            read_02_total_delta=0.0,
            read_combined_total_delta=0.0,
            read_01_fire_rate=0.0,
            read_02_fire_rate=0.0,
        )

    d01_list: list[float] = []
    d02_list: list[float] = []
    for _, row in work.iterrows():
        d01, d02 = compute_decision_read_deltas_for_row(row)
        d01_list.append(d01)
        d02_list.append(d02)

    d01_arr = pd.Series(d01_list)
    d02_arr = pd.Series(d02_list)
    fired_01 = int((d01_arr != 0.0).sum())
    fired_02 = int((d02_arr != 0.0).sum())
    total_01 = float(d01_arr.sum())
    total_02 = float(d02_arr.sum())
    return DecisionReadShadowSummary(
        n_rows=n,
        read_01_fired=fired_01,
        read_02_fired=fired_02,
        read_01_total_delta=total_01,
        read_02_total_delta=total_02,
        read_combined_total_delta=total_01 + total_02,
        read_01_fire_rate=fired_01 / n,
        read_02_fire_rate=fired_02 / n,
    )


def normalize_weekly_predictions_for_decision(predictions: pd.DataFrame) -> pd.DataFrame:
    """週次 ``predictions_meta_week.csv`` を Decision ビルダ入力に正規化する."""
    out = predictions.copy()
    if "odds" not in out.columns and "odds_t30" in out.columns:
        out["odds"] = pd.to_numeric(out["odds_t30"], errors="coerce")
    if "win_payout" not in out.columns:
        out["win_payout"] = 0.0
    if "popularity" not in out.columns and "odds_rank" in out.columns:
        out["popularity"] = pd.to_numeric(out["odds_rank"], errors="coerce")
    if "pred_proba" not in out.columns and "pred_proba_calibrated" in out.columns:
        out["pred_proba"] = pd.to_numeric(out["pred_proba_calibrated"], errors="coerce")
    return out


def evaluate_decision_read_shadow_from_predictions(
    predictions: pd.DataFrame,
    *,
    include_v0_2_extras: bool = True,
) -> dict[str, Any]:
    """predictions から Decision v0.2+race-meta を構築し READ Shadow を評価する."""
    from vanguard.analysis.decision_dataset import build_decision_dataset_from_predictions

    normalized = normalize_weekly_predictions_for_decision(predictions)
    decision_df = build_decision_dataset_from_predictions(
        normalized,
        include_v0_2_extras=include_v0_2_extras,
        include_race_meta=True,
    )
    summary = evaluate_decision_read_shadow(decision_df, predictions=normalized)
    return {"decision_read_shadow": summary, "n_predictions_rows": len(predictions)}
