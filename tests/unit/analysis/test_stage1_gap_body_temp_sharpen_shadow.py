"""stage1_gap_body_temp_sharpen_shadow のユニットテスト."""

from __future__ import annotations

from vanguard.analysis.stage1_gap_body_temp_sharpen_shadow import sharpen_win_probs_temperature


def test_temperature_below_one_increases_top_gap() -> None:
    probs = {1: 0.40, 2: 0.35, 3: 0.25}
    flat = sharpen_win_probs_temperature(probs, temperature=1.0)
    sharp = sharpen_win_probs_temperature(probs, temperature=0.5)
    flat_gap = sorted(flat.values(), reverse=True)[0] - sorted(flat.values(), reverse=True)[1]
    sharp_gap = sorted(sharp.values(), reverse=True)[0] - sorted(sharp.values(), reverse=True)[1]
    assert sharp_gap > flat_gap
    assert abs(sum(sharp.values()) - 1.0) < 1e-6


def test_temperature_one_is_identity_on_normalized() -> None:
    probs = {1: 0.55, 2: 0.30, 3: 0.15}
    out = sharpen_win_probs_temperature(probs, temperature=1.0)
    assert abs(out[1] - 0.55) < 1e-9
    assert abs(out[2] - 0.30) < 1e-9
