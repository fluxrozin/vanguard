"""P10 前走敗因特徴量の単体テスト."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.prev_loss_features import (
    PREV_LOSS_ONE_HOT_COLUMNS,
    build_prev_loss_feature_frame,
    merge_prev_loss_features,
)


def _sample_all_prev() -> pd.DataFrame:
    rows: list[dict[str, object]] = [
        {
            "horse_cd": "H1",
            "target_race_date": "2025-01-10",
            "prev_race_id": "R1",
            "prev_rank": 1,
            "prev_position": 12,
            "prev_margin_length": 1.0,
            "prev_condition": "1",
            "prev_pace_position_4c_ratio": 0.9,
        },
        {
            "horse_cd": "H1",
            "target_race_date": "2025-01-10",
            "prev_race_id": "R0",
            "prev_rank": 2,
            "prev_position": 8,
            "prev_margin_length": 2.0,
            "prev_condition": "1",
            "prev_pace_position_4c_ratio": 0.5,
        },
    ]
    for i in range(2, 15):
        rows.append(
            {
                "horse_cd": f"H{i}",
                "target_race_date": "2025-01-11",
                "prev_race_id": "R1",
                "prev_rank": 1,
                "prev_position": i,
                "prev_margin_length": 1.0,
                "prev_condition": "1",
                "prev_pace_position_4c_ratio": 0.5,
            }
        )
    return pd.DataFrame(rows)


class TestBuildPrevLossFeatureFrame:
    def test_pace_one_hot_for_high_pace_back(self) -> None:
        frame = build_prev_loss_feature_frame(_sample_all_prev())
        row = frame.loc[(frame["horse_cd"] == "H1") & (frame["target_race_date"] == "2025-01-10")].iloc[0]
        assert row["prev_loss_pace"] == 1.0
        assert row["prev_loss_normal"] == 0.0

    def test_count_columns_present(self) -> None:
        frame = build_prev_loss_feature_frame(_sample_all_prev())
        assert "loss_pace_count_3runs" in frame.columns
        assert int(frame.iloc[0]["loss_pace_count_3runs"]) >= 0


class TestMergePrevLossFeatures:
    def test_merge_adds_zero_fill_when_empty(self) -> None:
        main = pd.DataFrame({"horse_cd": ["H1"], "race_date": ["2025-01-10"], "race_id": ["X"], "horse_number": [1]})
        merged = merge_prev_loss_features(main, pd.DataFrame())
        for col in PREV_LOSS_ONE_HOT_COLUMNS:
            assert col in merged.columns
            assert merged[col].iloc[0] == 0.0
