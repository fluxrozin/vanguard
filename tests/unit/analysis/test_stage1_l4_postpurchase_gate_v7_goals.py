"""L4 PG-L4-7d 購入後ゲート束 Tier S goals の単体テスト."""

import pytest

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGatedMetrics
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_postpurchase_gate_v7_goals import score_l4_postpurchase_gate_v7_bundle


def _metrics(
    preset: PresetKey,
    *,
    overall: float,
    y2025: float,
    y2026: float,
    pr: float,
) -> PresetGatedMetrics:
    return PresetGatedMetrics(
        preset_key=preset,
        purchase_rate=pr,
        n_bets=100,
        slices={
            "overall": {"recovery_rate_pct": overall, "n_races": 100},
            "year_2025": {"recovery_rate_pct": y2025, "n_races": 80},
            "year_2026_ytd": {"recovery_rate_pct": y2026, "n_races": 40},
        },
    )


def test_gate_v7_hard_fails_without_g_year() -> None:
    """G-YEAR 未達なら hard 大負値とする."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=103.0, y2025=106.0, y2026=97.0, pr=0.14),
        "focus": _metrics("focus", overall=100.0, y2025=99.0, y2026=102.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.0, y2025=99.0, y2026=102.0, pr=0.075),
    }
    pairwise = [
        {"return_correlation": 0.02, "overlap_pct_of_a": 0.02},
        {"return_correlation": None, "overlap_pct_of_a": 0.20},
        {"return_correlation": None, "overlap_pct_of_a": 0.001},
    ]
    detail = score_l4_postpurchase_gate_v7_bundle(metrics, pairwise, scoring_mode="hard")
    assert not detail["g_year"]
    assert not detail["tier_s_pass"]
    assert detail["score"] < HARD_BAND_FAIL_SCORE


def test_gate_v7_hard_pass_when_tier_s_met() -> None:
    """Tier S 条件を満たせば hard 正スコアとする."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=103.0, y2025=101.0, y2026=101.0, pr=0.14),
        "focus": _metrics("focus", overall=101.0, y2025=101.0, y2026=101.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.5, y2025=100.5, y2026=100.5, pr=0.075),
    }
    pairwise = [
        {"return_correlation": 0.02, "overlap_pct_of_a": 0.10},
        {"return_correlation": None, "overlap_pct_of_a": 0.20},
        {"return_correlation": None, "overlap_pct_of_a": 0.05},
    ]
    detail = score_l4_postpurchase_gate_v7_bundle(metrics, pairwise, scoring_mode="hard")
    assert detail["g_roi"]
    assert detail["g_year"]
    assert detail["g_pr"]
    assert detail["g_corr"]
    assert detail["tier_s_pass"]
    assert detail["score"] > 80.0


def test_gate_v7_participation_first_penalizes_std_roi_below_100() -> None:
    """standard ROI 未達なら参加率が高くても participation_first は大負値とする."""
    high_pr_low_roi: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=99.0, y2025=101.0, y2026=101.0, pr=0.14),
        "focus": _metrics("focus", overall=101.0, y2025=101.0, y2026=101.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.5, y2025=100.5, y2026=100.5, pr=0.075),
    }
    low_pr_high_roi: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=110.0, y2025=101.0, y2026=101.0, pr=0.09),
        "focus": _metrics("focus", overall=101.0, y2025=101.0, y2026=101.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.5, y2025=100.5, y2026=100.5, pr=0.075),
    }
    pairwise = [
        {"return_correlation": 0.02, "overlap_pct_of_a": 0.10},
        {"return_correlation": None, "overlap_pct_of_a": 0.20},
        {"return_correlation": None, "overlap_pct_of_a": 0.05},
    ]
    low = score_l4_postpurchase_gate_v7_bundle(high_pr_low_roi, pairwise, scoring_mode="participation_first")
    high = score_l4_postpurchase_gate_v7_bundle(low_pr_high_roi, pairwise, scoring_mode="participation_first")
    assert low["score"] < HARD_BAND_FAIL_SCORE
    assert high["score"] > low["score"]


def test_gate_v7_participation_first_prefers_std_pr_when_roi_ok() -> None:
    """standard ROI≥100% なら participation_first は購入率の高い方を優先する."""
    higher_pr: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=100.5, y2025=101.0, y2026=101.0, pr=0.12),
        "focus": _metrics("focus", overall=101.0, y2025=101.0, y2026=101.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.5, y2025=100.5, y2026=100.5, pr=0.075),
    }
    lower_pr: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=101.0, y2025=101.0, y2026=101.0, pr=0.11),
        "focus": _metrics("focus", overall=101.0, y2025=101.0, y2026=101.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.5, y2025=100.5, y2026=100.5, pr=0.075),
    }
    pairwise = [
        {"return_correlation": 0.02, "overlap_pct_of_a": 0.10},
        {"return_correlation": None, "overlap_pct_of_a": 0.20},
        {"return_correlation": None, "overlap_pct_of_a": 0.05},
    ]
    better = score_l4_postpurchase_gate_v7_bundle(higher_pr, pairwise, scoring_mode="participation_first")
    worse = score_l4_postpurchase_gate_v7_bundle(lower_pr, pairwise, scoring_mode="participation_first")
    assert better["score"] > worse["score"]
    assert better["standard_purchase_rate"] == pytest.approx(0.12)
