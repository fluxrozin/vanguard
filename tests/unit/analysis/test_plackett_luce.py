"""Plackett-Luce 確率推定の単体テスト."""

from __future__ import annotations

from vanguard.analysis.plackett_luce import (
    PlackettLuceMcCache,
    estimate_pl_trifecta_probability,
    estimate_pl_trio_probability,
    sample_plackett_luce_ranking,
)


def test_sample_plackett_luce_ranking_covers_all_horses() -> None:
    import random

    rng = random.Random(0)
    weights = {1: 0.5, 2: 0.3, 3: 0.2}
    ranking = sample_plackett_luce_ranking(rng, weights)
    assert sorted(ranking) == [1, 2, 3]


def test_estimate_pl_trio_probability_deterministic_seed() -> None:
    weights = {1: 0.4, 2: 0.3, 3: 0.2, 4: 0.1}
    p1 = estimate_pl_trio_probability(weights, (1, 2, 3), n_samples=2000, seed=42)
    p2 = estimate_pl_trio_probability(weights, (1, 2, 3), n_samples=2000, seed=42)
    assert p1 == p2
    assert 0.0 < p1 < 1.0


def test_estimate_pl_trifecta_leq_trio() -> None:
    weights = {1: 0.6, 2: 0.25, 3: 0.15}
    trio = estimate_pl_trio_probability(weights, (1, 2, 3), n_samples=3000, seed=7)
    trifecta = estimate_pl_trifecta_probability(weights, (1, 2, 3), n_samples=3000, seed=7)
    assert trifecta <= trio + 1e-9


def test_plackett_luce_mc_cache_matches_estimate_functions() -> None:
    weights = {1: 0.4, 2: 0.3, 3: 0.2, 4: 0.1}
    cache = PlackettLuceMcCache(weights, n_samples=2000, seed=42)
    trio_direct = estimate_pl_trio_probability(weights, (1, 2, 3), n_samples=2000, seed=42)
    trifecta_direct = estimate_pl_trifecta_probability(weights, (1, 2, 3), n_samples=2000, seed=42)
    assert cache.trio_probability((1, 2, 3)) == trio_direct
    assert cache.trifecta_probability((1, 2, 3)) == trifecta_direct
