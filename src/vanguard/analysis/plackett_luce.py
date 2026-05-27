"""Plackett-Luce 着順サンプリング (Plan §5.14 / API・Portfolio 共有)."""

from __future__ import annotations

import random


def sample_plackett_luce_ranking(
    rng: random.Random,
    horse_weights: dict[int, float],
) -> list[int]:
    """Plackett-Luce で全馬の着順 (先頭が1着) を1本サンプルする.

    Args:
        rng: 乱数生成器.
        horse_weights: 馬番 → 非負重み.

    Returns:
        1着からの馬番リスト。重みがすべて無効なときは空リスト。
    """
    remaining = [h for h, w in horse_weights.items() if w > 1e-18]
    if not remaining:
        return []
    weights = {h: max(horse_weights[h], 1e-18) for h in remaining}
    ranking: list[int] = []
    while remaining:
        total = sum(weights[h] for h in remaining)
        pick = remaining[-1]
        threshold = rng.random() * total
        cumulative = 0.0
        for horse in remaining:
            cumulative += weights[horse]
            if threshold <= cumulative:
                pick = horse
                break
        ranking.append(pick)
        remaining.remove(pick)
    return ranking
