"""Zone Doctrine (rank_ratio) の単体テスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.zone import append_rank_ratio_zone_columns, compute_rank_ratio, resolve_rank_ratio, zone_of


class TestComputeRankRatio:
    def test_zone_a_pop1_18_horses(self) -> None:
        ratio = compute_rank_ratio(1, 18)
        assert ratio == pytest.approx(1 / 18)
        assert zone_of(ratio) == "A"

    def test_zone_b_pop5_18_horses(self) -> None:
        ratio = compute_rank_ratio(5, 18)
        assert ratio == pytest.approx(5 / 18)
        assert zone_of(ratio) == "B"

    def test_zone_c_pop13_18_horses(self) -> None:
        ratio = compute_rank_ratio(13, 18)
        assert ratio == pytest.approx(13 / 18)
        assert zone_of(ratio) == "C"

    def test_boundary_0_25_is_zone_a(self) -> None:
        ratio = compute_rank_ratio(2, 8)
        assert ratio == pytest.approx(0.25)
        assert zone_of(ratio) == "A"

    def test_invalid_n_horses(self) -> None:
        with pytest.raises(ValueError, match="n_horses"):
            compute_rank_ratio(1, 0)

    def test_invalid_popularity_low(self) -> None:
        with pytest.raises(ValueError, match="popularity"):
            compute_rank_ratio(0, 10)

    def test_invalid_popularity_high(self) -> None:
        with pytest.raises(ValueError, match="popularity"):
            compute_rank_ratio(11, 10)


class TestResolveRankRatio:
    def test_clamps_high_popularity(self) -> None:
        ratio, zone = resolve_rank_ratio(99, 10)
        assert ratio == pytest.approx(1.0)
        assert zone == "C"

    def test_clamps_zero_popularity(self) -> None:
        ratio, zone = resolve_rank_ratio(0, 10)
        assert ratio == pytest.approx(0.1)
        assert zone == "A"

    def test_nan_popularity_defaults_to_zone_c(self) -> None:
        ratio, zone = resolve_rank_ratio(float("nan"), 10)
        assert ratio == pytest.approx(1.0)
        assert zone == "C"


class TestAppendRankRatioZoneColumns:
    def test_appends_rank_ratio_and_zone(self) -> None:
        import pandas as pd

        frame = pd.DataFrame(
            {
                "race_id": ["r1", "r1", "r2", "r2", "r2", "r2"],
                "popularity": [1, 5, 1, 2, 3, 4],
            }
        )
        out = append_rank_ratio_zone_columns(frame)
        assert "rank_ratio" in out.columns
        assert "zone" in out.columns
        assert out.loc[0, "zone"] == "B"
        assert out.loc[1, "zone"] == "C"
        assert out.loc[2, "zone"] == "A"
        assert out.loc[5, "zone"] == "C"
