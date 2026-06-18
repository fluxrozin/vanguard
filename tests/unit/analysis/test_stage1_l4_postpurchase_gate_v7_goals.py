"""L4 PG-L4-7d 購入後ゲート束 Tier S goals の単体テスト."""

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
