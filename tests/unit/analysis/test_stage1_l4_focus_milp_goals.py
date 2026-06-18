"""L4 PG-L4-2 利益最大 MILP goals の単体テスト."""

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import PresetGateConfig
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE
from vanguard.analysis.stage1_l4_focus_milp_goals import (
    FPA009_FOCUS_BASELINE_PURCHASE_RATE,
    G_Q3_MIN_PCT,
    G_ROI_MIN_PCT,
    G_YEAR_MIN_PCT,
    MIN_FOCUS_Q3_BETS_GATED,
    MIN_FOCUS_Q3_BETS_RAW,
    focus_q3_only_gate_destructive,
    g_q3_met,
    repair_focus_gate_for_q3_exploration,
    score_l4_focus_milp_full_window,
)


def test_g_q3_met_requires_raw_and_gated() -> None:
    """MILP 生 Q3 とゲート後 Q3 の両方を判定すること."""
    assert g_q3_met(
        100.0,
        q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        q3_roi_gated_pct=85.0,
        q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
    )
    assert not g_q3_met(
        100.0,
        q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW - 1,
        q3_roi_gated_pct=85.0,
        q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
    )
    assert not g_q3_met(
        79.9,
        q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        q3_roi_gated_pct=85.0,
        q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
    )
    assert not g_q3_met(
        85.0,
        q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        q3_roi_gated_pct=79.9,
        q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
    )
    assert g_q3_met(
        85.0,
        q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        q3_roi_gated_pct=50.0,
        q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED - 1,
    )


def test_repair_focus_gate_unblocks_q3_only_halt() -> None:
    """year_2025_q3_only + Q3 全 halt は 9 月 halt を解除して修復すること."""
    destructive = PresetGateConfig(
        apply_mode="year_2025_q3_only",
        halt_month_07=True,
        halt_month_08=True,
        halt_month_09=True,
    )
    assert focus_q3_only_gate_destructive(destructive)
    repaired = repair_focus_gate_for_q3_exploration(destructive)
    assert not focus_q3_only_gate_destructive(repaired)
    assert repaired.halt_month_09 is False


def test_hard_mode_requires_roi_year_and_q3() -> None:
    """hard モードで Q3 未達なら大負値になること."""
    fpa009_like = score_l4_focus_milp_full_window(
        focus_purchase_rate=0.31,
        focus_roi_pct_overall=101.6,
        focus_roi_pct_year_2025=86.0,
        focus_roi_pct_year_2025_q3_raw=55.4,
        focus_n_races=500,
        focus_q3_n_bets_raw=100,
        scoring_mode="hard",
    )
    assert fpa009_like["g_roi_met"]
    assert not fpa009_like["g_year_met"]
    assert not fpa009_like["g_q3_met"]
    assert fpa009_like["score"] < HARD_BAND_FAIL_SCORE


def test_hard_mode_pass_uses_purchase_rate() -> None:
    """hard パス時は参戦率で順位付けされること."""
    common: dict[str, float | int] = {
        "focus_roi_pct_overall": G_ROI_MIN_PCT + 1.0,
        "focus_roi_pct_year_2025": G_YEAR_MIN_PCT + 1.0,
        "focus_roi_pct_year_2025_q3_raw": G_Q3_MIN_PCT + 5.0,
        "focus_roi_pct_year_2025_q3_gated": G_Q3_MIN_PCT + 5.0,
        "focus_n_races": 200,
        "focus_q3_n_bets_raw": MIN_FOCUS_Q3_BETS_RAW,
        "focus_q3_n_bets_gated": MIN_FOCUS_Q3_BETS_GATED,
    }
    high = score_l4_focus_milp_full_window(focus_purchase_rate=0.28, scoring_mode="hard", **common)
    low = score_l4_focus_milp_full_window(focus_purchase_rate=0.22, scoring_mode="hard", **common)
    assert high["g_q3_met"]
    assert high["score"] > low["score"]


def test_low_pr_high_q3_loses_to_higher_pr() -> None:
    """参戦率極小 + Q3 水増し解が、参戦率の高い解より低スコアになること."""
    micro = score_l4_focus_milp_full_window(
        focus_purchase_rate=0.003,
        focus_roi_pct_overall=184.0,
        focus_roi_pct_year_2025=187.0,
        focus_roi_pct_year_2025_q3_raw=488.0,
        focus_n_races=16,
        focus_q3_n_bets_raw=3,
        scoring_mode="hard",
    )
    moderate = score_l4_focus_milp_full_window(
        focus_purchase_rate=0.032,
        focus_roi_pct_overall=104.7,
        focus_roi_pct_year_2025=105.0,
        focus_roi_pct_year_2025_q3_raw=90.0,
        focus_roi_pct_year_2025_q3_gated=90.0,
        focus_n_races=120,
        focus_q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        focus_q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
        scoring_mode="hard",
    )
    assert not micro["g_q3_met"]
    assert moderate["g_q3_met"]
    assert moderate["score"] > micro["score"]


def test_pr_band_penalty_on_hard_pass() -> None:
    """hard パス後も参照帯より低い参戦率には減点が付くこと."""
    in_band = score_l4_focus_milp_full_window(
        focus_purchase_rate=0.25,
        focus_roi_pct_overall=102.0,
        focus_roi_pct_year_2025=102.0,
        focus_roi_pct_year_2025_q3_raw=85.0,
        focus_roi_pct_year_2025_q3_gated=85.0,
        focus_n_races=200,
        focus_q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        focus_q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
        scoring_mode="hard",
    )
    below_band = score_l4_focus_milp_full_window(
        focus_purchase_rate=0.05,
        focus_roi_pct_overall=102.0,
        focus_roi_pct_year_2025=102.0,
        focus_roi_pct_year_2025_q3_raw=85.0,
        focus_roi_pct_year_2025_q3_gated=85.0,
        focus_n_races=200,
        focus_q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        focus_q3_n_bets_gated=MIN_FOCUS_Q3_BETS_GATED,
        scoring_mode="hard",
    )
    assert in_band["pr_band_penalty"] == 0.0
    assert below_band["pr_band_penalty"] > 0.0
    assert in_band["score"] > below_band["score"]


def test_fpa009_non_inferior_flag() -> None:
    """FPA009 2025 ベースライン比較フラグが正しいこと."""
    below = score_l4_focus_milp_full_window(
        focus_purchase_rate=FPA009_FOCUS_BASELINE_PURCHASE_RATE * 0.5,
        focus_roi_pct_overall=102.0,
        focus_roi_pct_year_2025=85.0,
        focus_roi_pct_year_2025_q3_raw=85.0,
        focus_n_races=200,
        focus_q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        scoring_mode="soft",
    )
    above = score_l4_focus_milp_full_window(
        focus_purchase_rate=FPA009_FOCUS_BASELINE_PURCHASE_RATE * 0.5,
        focus_roi_pct_overall=102.0,
        focus_roi_pct_year_2025=90.0,
        focus_roi_pct_year_2025_q3_raw=85.0,
        focus_n_races=200,
        focus_q3_n_bets_raw=MIN_FOCUS_Q3_BETS_RAW,
        scoring_mode="soft",
    )
    assert not below["fpa009_non_inferior_met"]
    assert above["fpa009_non_inferior_met"]
