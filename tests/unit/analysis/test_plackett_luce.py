"""Plackett-Luce サンプリングの単体テスト."""

from __future__ import annotations

import random

from vanguard.analysis.plackett_luce import sample_plackett_luce_ranking


def test_sample_plackett_luce_ranking_is_permutation() -> None:
    rng = random.Random(42)
    weights = {1: 3.0, 2: 1.0, 3: 2.0, 4: 0.5}
    ranking = sample_plackett_luce_ranking(rng, weights)
    assert sorted(ranking) == sorted(weights.keys())


def test_sample_plackett_luce_ranking_heavier_horse_wins_more_often() -> None:
    rng = random.Random(0)
    weights = {1: 100.0, 2: 0.01}
    wins = 0
    for _ in range(200):
        rank = sample_plackett_luce_ranking(rng, weights)
        if rank and rank[0] == 1:
            wins += 1
    assert wins >= 150


def test_sample_plackett_luce_ranking_empty_weights() -> None:
    rng = random.Random(1)
    assert sample_plackett_luce_ranking(rng, {}) == []
    assert sample_plackett_luce_ranking(rng, {1: 0.0}) == []
