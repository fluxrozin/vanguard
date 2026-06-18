"""L4 Tier S 採点共通化の単体テスト."""

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGatedMetrics,
    assign_adoption_tier,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_l4_tier_s_goals import (
    assess_tier_goals,
    g_corr_all_pairs_met,
    g_corr_pair_row_met,
    g_year_preset_met,
    roi_meets_target,
)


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


def test_g_year_preset_requires_both_slices() -> None:
    """2025 のみ 100% 超えでは G-YEAR 未達とする."""
    met = _metrics("defensive", overall=101.0, y2025=101.0, y2026=99.0, pr=0.08)
    assert roi_meets_target(met.recovery_pct("overall"))
    assert not g_year_preset_met(met)


def test_g_corr_pair_rejects_high_overlap() -> None:
    """overlap_pct_of_a が 40% 以上なら G-CORR 未達とする."""
    row = {"return_correlation": 0.1, "overlap_pct_of_a": 0.65}
    assert not g_corr_pair_row_met(row)
    assert not g_corr_all_pairs_met([row])


def test_assess_tier_goals_matches_assign_adoption_tier() -> None:
    """assess_tier_goals の Tier は assign_adoption_tier と一致する."""
    metrics: dict[PresetKey, PresetGatedMetrics] = {
        "standard": _metrics("standard", overall=103.0, y2025=106.0, y2026=97.0, pr=0.14),
        "focus": _metrics("focus", overall=100.0, y2025=99.0, y2026=102.0, pr=0.34),
        "defensive": _metrics("defensive", overall=100.0, y2025=99.0, y2026=102.0, pr=0.075),
    }
    pairwise = [
        {"return_correlation": 0.02, "overlap_pct_of_a": 0.02},
        {"return_correlation": None, "overlap_pct_of_a": 0.65},
        {"return_correlation": None, "overlap_pct_of_a": 0.001},
    ]
    goals = assess_tier_goals(metrics, pairwise)
    assert goals["adoption_tier"] == assign_adoption_tier(metrics, pairwise)
    assert goals["g_roi"] is True
    assert goals["g_year"] is False
    assert goals["g_corr"] is False
