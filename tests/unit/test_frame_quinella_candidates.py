"""枠連(frame_quinella)候補生成のユニットテスト."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _brackets_of_top_two_finishers,
    _build_frame_quinella_candidates,
    _nested_quinella_bracket_odds,
)


def _race_with_brackets(*, n_horses: int = 6) -> pd.DataFrame:
    """枠番=馬番の簡易レース(1着=馬1・2着=馬2)."""
    rng = np.random.default_rng(7)
    probas = np.sort(rng.uniform(0.08, 0.25, n_horses))[::-1]
    odds = np.clip(1.0 / probas * 0.75, 1.2, 30.0)
    # 1着=馬番1(枠1)・2着=馬番2(枠2)。他頭は 3着〜n着。
    positions = [1, 2, *list(range(3, n_horses + 1))]
    return pd.DataFrame(
        {
            "race_id": ["R_FQ"] * n_horses,
            "race_date": pd.Timestamp("2026-02-01"),
            "horse_number": list(range(1, n_horses + 1)),
            "bracket_number": list(range(1, n_horses + 1)),
            "pred_proba": probas,
            "odds": odds,
            "popularity": list(range(1, n_horses + 1)),
            "post_final_position": positions,
        }
    )


def test_nested_quinella_bracket_odds_groups_by_race_id() -> None:
    df = pd.DataFrame(
        {
            "race_id": ["A", "A", "B"],
            "bracket_low": [1, 2, 1],
            "bracket_high": [2, 3, 3],
            "odds_value": [10.0, 20.0, 30.0],
        }
    )
    nested = _nested_quinella_bracket_odds(df)
    assert nested["A"][(1, 2)] == 10.0
    assert nested["A"][(2, 3)] == 20.0
    assert nested["B"][(1, 3)] == 30.0


def test_brackets_of_top_two_finishers_returns_sorted_pair() -> None:
    df = _race_with_brackets()
    assert _brackets_of_top_two_finishers(df) == (1, 2)


def test_build_frame_quinella_empty_when_weight_zero() -> None:
    df = _race_with_brackets()
    params = PortfolioParams(w_frame_quinella=0.0)
    out = _build_frame_quinella_candidates(df, params)
    assert out.empty


def test_build_frame_quinella_empty_without_bracket_column() -> None:
    df = _race_with_brackets().drop(columns=["bracket_number"])
    params = PortfolioParams(w_frame_quinella=0.2, ev_threshold_frame_quinella=-999.0)
    out = _build_frame_quinella_candidates(df, params)
    assert out.empty


def test_build_frame_quinella_prefers_qb_odds_map_over_heuristic() -> None:
    """qb_odds_by_pair があれば odds_raw に DB 相当値をそのまま使う."""
    df = _race_with_brackets(n_horses=6)
    params = PortfolioParams(
        w_frame_quinella=0.15,
        frame_quinella_pair_topk=6,
        ev_threshold_frame_quinella=-999.0,
        min_odds_frame_quinella=1.05,
        max_odds_frame_quinella=500.0,
        tau_frame_quinella=-1.0,
        use_robust_ev=False,
    )
    qb_map = {(1, 2): 77.5}
    out = _build_frame_quinella_candidates(df, params, calibrators=None, qb_odds_by_pair=qb_map)
    row = out[(out["horse_number"] == 1) & (out["horse_number_2"] == 2)].iloc[0]
    assert float(row["odds_raw"]) == pytest.approx(77.5)


def test_build_frame_quinella_generates_rows_and_hit_flag() -> None:
    df = _race_with_brackets(n_horses=6)
    params = PortfolioParams(
        w_frame_quinella=0.15,
        frame_quinella_pair_topk=6,
        ev_threshold_frame_quinella=-999.0,
        min_odds_frame_quinella=1.05,
        max_odds_frame_quinella=500.0,
        tau_frame_quinella=-1.0,
        use_robust_ev=False,
    )
    out = _build_frame_quinella_candidates(df, params, calibrators=None)
    assert not out.empty
    fq = out[out["bet_type"] == "frame_quinella"]
    assert not fq.empty
    pair_1_2 = fq[(fq["horse_number"] == 1) & (fq["horse_number_2"] == 2)]
    assert len(pair_1_2) == 1
    assert int(pair_1_2.iloc[0]["is_hit"]) == 1
