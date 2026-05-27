"""暗黙知特徴量 (P8) の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.implicit_knowledge_features import (
    BODY_WEIGHT_Z_3RUNS_COLUMN,
    build_body_weight_z_3runs_stats,
    merge_body_weight_z_3runs,
)


def test_build_body_weight_z_3runs_stats_and_merge() -> None:
    all_prev = pd.DataFrame(
        {
            "horse_cd": ["H1", "H1", "H1", "H2"],
            "target_race_date": ["2024-01-10"] * 3 + ["2024-01-10"],
            "prev_rank": [1, 2, 3, 1],
            "prev_body_weight": [480.0, 470.0, 460.0, 500.0],
        }
    )
    stats = build_body_weight_z_3runs_stats(all_prev)
    assert len(stats) == 2

    main = pd.DataFrame(
        {
            "horse_cd": ["H1", "H2"],
            "race_date": ["2024-01-10", "2024-01-10"],
            "body_weight": [490.0, 510.0],
        }
    )
    out = merge_body_weight_z_3runs(main, stats)
    assert BODY_WEIGHT_Z_3RUNS_COLUMN in out.columns
    z_h1 = float(out.loc[out["horse_cd"] == "H1", BODY_WEIGHT_Z_3RUNS_COLUMN].iloc[0])
    assert z_h1 > 0.0


def test_merge_body_weight_z_3runs_invalid_current() -> None:
    stats = pd.DataFrame(
        {
            "horse_cd": ["H1"],
            "target_race_date": ["2024-01-10"],
            "body_weight_mean_3runs": [480.0],
            "body_weight_std_3runs": [5.0],
        }
    )
    main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2024-01-10"], "body_weight": [999.0]})
    out = merge_body_weight_z_3runs(main, stats)
    assert pd.isna(out[BODY_WEIGHT_Z_3RUNS_COLUMN].iloc[0])
