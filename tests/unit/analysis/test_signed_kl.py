"""signed KL x Zone 6 マスの単体テスト (Plan §5.3)."""

from __future__ import annotations

from typing import cast

import pytest

from vanguard.analysis.zone import (
    ZoneLabel,
    implied_probability,
    kl_zone_multiplier,
    signed_kl,
    zone_of,
)


class TestImpliedProbability:
    def test_single_odds(self) -> None:
        assert implied_probability(4.0) == pytest.approx(0.25)

    def test_normalized_across_race(self) -> None:
        p1 = implied_probability(2.0, [4.0, 10.0])
        total = p1 + implied_probability(4.0, [2.0, 10.0]) + implied_probability(10.0, [2.0, 4.0])
        assert total == pytest.approx(1.0, rel=1e-6)

    def test_invalid_odds(self) -> None:
        with pytest.raises(ValueError, match="odds"):
            implied_probability(0.0)


class TestSignedKl:
    def test_positive_when_model_above_market(self) -> None:
        assert signed_kl(0.20, 0.10) > 0

    def test_negative_when_model_below_market(self) -> None:
        assert signed_kl(0.08, 0.12) < 0


class TestKlZoneMultiplier:
    """6 マス x 境界・非境界 (12 ケース)."""

    @pytest.mark.parametrize(
        ("zone", "skl", "expected"),
        [
            ("A", 0.05, 1.00),
            ("A", -0.01, 0.00),
            ("B", 0.10, 1.20),
            ("B", 0.05, 1.10),
            ("B", -0.05, 0.50),
            ("B", -0.01, 0.50),
            ("C", 0.20, 1.50),
            ("C", 0.10, 1.40),
            ("C", 0.05, 0.00),
            ("C", -0.10, 0.00),
            ("C", 0.15, 1.45),
            ("C", 0.09, 0.00),
        ],
    )
    def test_six_cells(self, zone: str, skl: float, expected: float) -> None:
        assert kl_zone_multiplier(cast(ZoneLabel, zone), skl, theta_high=0.10, gamma=2.0) == pytest.approx(expected)

    def test_zone_b_at_theta_boundary(self) -> None:
        assert kl_zone_multiplier("B", 0.10, theta_high=0.10) == pytest.approx(1.20)

    def test_zone_c_below_theta(self) -> None:
        assert kl_zone_multiplier("C", 0.099, theta_high=0.10) == 0.00


class TestZoneOfIntegration:
    def test_rank_ratio_maps_to_zone_a(self) -> None:
        assert zone_of(0.1) == "A"
