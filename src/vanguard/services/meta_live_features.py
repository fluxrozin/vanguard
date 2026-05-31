"""リアルタイム Meta live 推論向けの単レース特徴量生成."""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from vanguard.analysis.meta_feature_derivation import append_meta_derived_features
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.race import RaceDetail
from vanguard.services.odds_observation import odds_by_horse_number


def build_single_race_meta_frame(
    detail: RaceDetail,
    stage1_predictions: list[tuple[int, float]],
    *,
    odds_observations: Sequence[OddsObservation] | None = None,
) -> pd.DataFrame | None:
    """Stage1 出力とレース詳細から Meta 推論用 1 レース DataFrame を構築する.

    Args:
        detail: スナップショットオッズ適用済みのレース詳細。
        stage1_predictions: (馬番, pred_proba) のリスト。

    Returns:
        派生特徴量付き DataFrame。有効行が無いとき None。
    """
    if not stage1_predictions:
        return None

    observed_odds = odds_by_horse_number(odds_observations) if odds_observations else {}
    odds_by_hn = {
        entry.horse_number: observed_odds.get(entry.horse_number)
        or (float(entry.odds) if entry.odds is not None and entry.odds > 0 else None)
        for entry in detail.entries
    }
    pop_by_hn = {
        entry.horse_number: float(entry.popularity) if entry.popularity is not None else None
        for entry in detail.entries
    }

    rows: list[dict[str, object]] = []
    for horse_number, pred_proba in stage1_predictions:
        odds_t30 = odds_by_hn.get(horse_number)
        if odds_t30 is None or odds_t30 <= 0:
            continue
        tau_minutes: int | float | None = None
        if odds_observations:
            for obs in odds_observations:
                if obs.horse_number == horse_number:
                    tau_minutes = obs.minutes_before_start
                    break
        row: dict[str, object] = {
            "race_id": str(detail.race_id),
            "horse_number": int(horse_number),
            "race_date": detail.race_date.isoformat(),
            "pred_proba": float(pred_proba),
            "odds_t30": float(odds_t30),
            "popularity": pop_by_hn.get(horse_number),
        }
        if tau_minutes is not None:
            row["applied_minutes_before"] = int(tau_minutes)
        rows.append(row)

    if not rows:
        return None

    frame = append_meta_derived_features(pd.DataFrame(rows))
    return frame
