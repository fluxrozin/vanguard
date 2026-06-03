"""Phase J t6-native EV 再設計 ユニットテスト."""

from __future__ import annotations

import pandas as pd
import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_redesign import (
    _assign_score_decile,
    _monotonicity_from_deciles,
    _race_wise_normalize,
    compute_horse_score_decile_diagnostics,
    prepare_ev_redesign_pool,
)


def _mini_pool() -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for race_idx in range(2):
        race_id = f"R{race_idx}"
        for horse in range(1, 6):
            rows.append(
                {
                    "race_id": race_id,
                    "horse_number": horse,
                    "race_date": "2025-08-01",
                    "target_win": 1 if horse == 1 else 0,
                    "pre_race_odds_t6": float(horse * 2),
                    "pre_race_popularity_t6": horse,
                    "popularity": horse,
                    "settlement_odds": float(horse * 2),
                    "win_payout": 300.0 if horse == 1 else 0.0,
                    "pred_proba_raw": 0.4 / horse,
                    "pred_proba_platt": 0.3 / horse,
                    "pred_proba": 0.3 / horse,
                    "window": "eval_2025H2",
                    "oof_source": "i2_0",
                }
            )
    return pd.DataFrame(rows)


def _prepare_ev_redesign_pool_or_skip() -> pd.DataFrame:
    try:
        return prepare_ev_redesign_pool()
    except FileNotFoundError:
        pytest.skip("OOF CSV なし")


def test_race_wise_normalize_sums_to_one_per_race() -> None:
    pool = _mini_pool()
    out = _race_wise_normalize(pd.Series(pool["pred_proba_raw"], index=pool.index), pool["race_id"])
    grouped = out.groupby(pool["race_id"]).sum()
    assert grouped.between(0.999, 1.001).all()


def test_score_decile_range() -> None:
    scores = pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    deciles = _assign_score_decile(scores)
    assert deciles.min() >= 1
    assert deciles.max() <= 10


def test_monotonicity_detection() -> None:
    rows = [
        {"decile": 1, "available": True, "realized_roi": 0.5},
        {"decile": 2, "available": True, "realized_roi": 0.8},
    ]
    mono = _monotonicity_from_deciles(rows)
    assert mono["realized_roi_monotonic"] is True


def test_prepare_ev_redesign_pool_columns() -> None:
    pool = _prepare_ev_redesign_pool_or_skip()
    for col in ("edge_diff_raw", "edge_ratio_raw", "model_prob_blend"):
        assert col in pool.columns


def test_horse_score_decile_diagnostics_shape() -> None:
    pool = _prepare_ev_redesign_pool_or_skip()
    diag = compute_horse_score_decile_diagnostics(pool)
    raw = as_dict(as_dict(diag.get("by_probability_source")).get("raw"))
    edge_ratio = as_dict(raw.get("edge_ratio"))
    assert "by_decile" in edge_ratio
