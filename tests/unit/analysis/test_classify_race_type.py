"""race_type 5 分類の単体テスト (Plan §5.6)."""

from __future__ import annotations

import pandas as pd

from vanguard.analysis.race_type import classify_race_type, classify_race_type_from_df


class TestClassifyRaceType:
    def test_skip_obstacle(self) -> None:
        assert classify_race_type({"track_type": 2, "jra_track": True, "grade_cd": "A", "n_horses": 14}) == "SKIP"

    def test_skip_local(self) -> None:
        assert classify_race_type({"track_type": 1, "jra_track": False, "grade_cd": "A", "n_horses": 14}) == "SKIP"

    def test_g1_small(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "A", "n_horses": 12}) == "G1_small"

    def test_g1_large(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "A", "n_horses": 16}) == "G1_large"

    def test_op_g2_g3_grade_b(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "B", "n_horses": 14}) == "OP_G2_G3"

    def test_op_g2_g3_grade_c(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "C", "n_horses": 14}) == "OP_G2_G3"

    def test_conditional_newcomer(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "L", "n_horses": 16}) == "CONDITIONAL"

    def test_conditional_one_win(self) -> None:
        assert classify_race_type({"track_type": 1, "grade_cd": "H", "n_horses": 14}) == "CONDITIONAL"

    def test_from_dataframe(self) -> None:
        df = pd.DataFrame(
            {
                "track_type": [1] * 14,
                "grade_cd": ["A"] * 14,
                "odds": [3.0] * 14,
                "pred_proba": [0.1] * 14,
            }
        )
        assert classify_race_type_from_df(df) == "G1_large"

    def test_from_dataframe_skip_obstacle(self) -> None:
        df = pd.DataFrame({"track_type": [2], "grade_cd": ["B"], "pred_proba": [0.1]})
        assert classify_race_type_from_df(df) == "SKIP"
