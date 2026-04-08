"""load_prev_k_position_pilot の横持ちロジック検証."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.data_loader import load_prev_k_position_pilot
from vanguard.analysis.features import get_feature_columns
from vanguard.analysis.loader_merged_column_sets import PREV_K_POSITION_PILOT_COLUMNS


def test_load_prev_k_position_pilot_pivots_positions() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1", "H1", "H2", "H2"],
            "target_race_date": pd.to_datetime(["2024-01-10", "2024-01-10", "2024-01-10", "2024-01-10", "2024-01-10"]),
            "prev_rank": [1, 2, 3, 1, 2],
            "prev_position": [4.0, 8.0, 2.0, 1.0, 3.0],
        }
    )
    out = load_prev_k_position_pilot(all_prev, max_k=5)
    h1 = out[(out["horse_cd"] == "H1") & (out["target_race_date"] == pd.Timestamp("2024-01-10"))]
    assert len(h1) == 1
    assert float(h1["prev1_position"].iloc[0]) == 4.0
    assert float(h1["prev2_position"].iloc[0]) == 8.0
    assert float(h1["prev3_position"].iloc[0]) == 2.0
    assert int(h1["prev_runs_available_5"].iloc[0]) == 3

    h2 = out[(out["horse_cd"] == "H2") & (out["target_race_date"] == pd.Timestamp("2024-01-10"))]
    assert int(h2["prev_runs_available_5"].iloc[0]) == 2


def test_load_prev_k_position_pilot_empty() -> None:
    out = load_prev_k_position_pilot(pd.DataFrame(), max_k=5)
    assert out.empty
    assert list(out.columns) == ["horse_cd", "target_race_date"]


def test_get_feature_columns_prev_k_pilot_default_off() -> None:
    cols = get_feature_columns()
    for name in PREV_K_POSITION_PILOT_COLUMNS:
        assert name not in cols


def test_get_feature_columns_prev_k_pilot_when_enabled() -> None:
    cols = get_feature_columns(include_prev_k_pilot=True)
    for name in PREV_K_POSITION_PILOT_COLUMNS:
        assert name in cols
