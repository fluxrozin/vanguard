"""L4 Phase 2 PG-L4-2: 利益最大 MILP 再設計の採用ゴールとスコアリング."""

from __future__ import annotations

from typing import Literal, TypedDict, cast

from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    G_BAND_BONUS,
    G_BAND_PENALTY_SCALE,
    MIN_OVERALL_RACES_FOR_TRUSTED_ROI,
    ApplyMode,
    PresetGateConfig,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    FPA009_BASELINE_PURCHASE_RATE,
    PRESET_PR_REFERENCE_BANDS,
)
from vanguard.analysis.stage1_deploy_standard_redesign_goals import HARD_BAND_FAIL_SCORE

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"

L4_FOCUS_MILP_LANE_ID = "PG-L4-2"
L4_FOCUS_MILP_SEARCH_SPACE_VERSION = "l4_focus_milp_v3"

G_ROI_MIN_PCT = 100.0
G_YEAR_MIN_PCT = 100.0
G_Q3_MIN_PCT = 80.0
FPA009_FOCUS_YEAR_2025_BASELINE_PCT = 86.0
FPA009_FOCUS_Q3_2025_BASELINE_PCT = 55.4
FPA009_FOCUS_BASELINE_PURCHASE_RATE = FPA009_BASELINE_PURCHASE_RATE["focus"]
FPA009_IMPROVEMENT_TARGET_PT = 3.0

MIN_FOCUS_PR_RATIO_VS_FPA009 = 0.10
FOCUS_PR_RATIO_PENALTY_SCALE = 15.0
MIN_FOCUS_Q3_BETS_RAW = 40
MIN_FOCUS_Q3_BETS_GATED = 10
Q3_BONUS_MAX_IMPROVEMENT_PT = 25.0
Q3_BONUS_SCALE = 0.12
FOCUS_PR_BAND = PRESET_PR_REFERENCE_BANDS["focus"]

L4_FOCUS_GATE_APPLY_MODES: tuple[ApplyMode, ...] = (
    "global",
    "year_2025_only",
    "year_2025_q3_only",
)


class L4FocusMilpScoreDetail(TypedDict):
    """L4 利益最大 MILP trial のスコア内訳."""

    score: float
    focus_purchase_rate: float
    focus_n_races: int
    focus_q3_n_bets_raw: int
    focus_q3_n_bets_gated: int
    focus_roi_pct_overall: float
    focus_roi_pct_year_2025: float
    focus_roi_pct_year_2025_q3_raw: float
    focus_roi_pct_year_2025_q3_gated: float
    g_roi_met: bool
    g_year_met: bool
    g_q3_met: bool
    g_q3_sample_trusted: bool
    fpa009_non_inferior_met: bool
    fpa009_improvement_pt: float
    q3_improvement_pt: float
    scoring_mode: ScoringMode
    roi_below_penalty: float
    g_year_penalty: float
    g_q3_penalty: float
    pr_band_penalty: float
    pr_band_bonus: float
    pr_ratio_penalty: float
    race_shortfall_penalty: float
    pr_component: float
    year_bonus: float
    q3_bonus: float


def g_year_met(year_2025_roi_pct: float, *, min_pct: float = G_YEAR_MIN_PCT) -> bool:
    """2025 通年回収が G-YEAR 下限を満たすか."""
    return year_2025_roi_pct >= min_pct


def g_q3_met(
    q3_roi_raw_pct: float,
    *,
    q3_n_bets_raw: int,
    q3_roi_gated_pct: float = 0.0,
    q3_n_bets_gated: int = 0,
    min_pct: float = G_Q3_MIN_PCT,
    min_bets_raw: int = MIN_FOCUS_Q3_BETS_RAW,
    min_bets_gated: int = MIN_FOCUS_Q3_BETS_GATED,
) -> bool:
    """MILP 生 Q3 とゲート後 Q3 の両方を満たすか."""
    if q3_n_bets_raw < min_bets_raw:
        return False
    if q3_roi_raw_pct < min_pct:
        return False
    return not (q3_n_bets_gated >= min_bets_gated and q3_roi_gated_pct < min_pct)


def focus_q3_only_gate_destructive(gate: PresetGateConfig) -> bool:
    """year_2025_q3_only で Q3 月を全 halt し Q3 買い目をゼロにする設定か."""
    if gate.apply_mode != "year_2025_q3_only":
        return False
    return gate.halt_month_07 and gate.halt_month_08 and gate.halt_month_09


def repair_focus_gate_for_q3_exploration(gate: PresetGateConfig) -> PresetGateConfig:
    """Q3 探索不能な focus ゲートを緩和する."""
    if not focus_q3_only_gate_destructive(gate):
        return gate
    return PresetGateConfig(
        exclude_odds_under_3=gate.exclude_odds_under_3,
        exclude_odds_3_5=gate.exclude_odds_3_5,
        exclude_odds_5_10=gate.exclude_odds_5_10,
        exclude_odds_10_20=gate.exclude_odds_10_20,
        exclude_odds_20_plus=gate.exclude_odds_20_plus,
        halt_month_07=gate.halt_month_07,
        halt_month_08=gate.halt_month_08,
        halt_month_09=False,
        halt_month_10=gate.halt_month_10,
        stake_scale_month_07=gate.stake_scale_month_07,
        stake_scale_month_08=gate.stake_scale_month_08,
        stake_scale_month_09=gate.stake_scale_month_09,
        stake_scale_month_10=gate.stake_scale_month_10,
        apply_mode=gate.apply_mode,
    )


def suggest_l4_focus_gate_config(trial: object) -> PresetGateConfig:
    """PG-L4-2 用 focus ゲート探索 (apply_mode 制限 · Q3 全 halt 禁止)."""
    import optuna

    from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
        SEARCH_SPACE_MONTHS,
        STAKE_SCALE_CHOICES,
    )

    t = cast(optuna.Trial, trial)
    halt: dict[int, bool] = {}
    stake: dict[int, float] = {}
    for month in SEARCH_SPACE_MONTHS:
        halt[month] = bool(t.suggest_categorical(f"focus_halt_month_{month:02d}", [False, True]))
        stake[month] = float(t.suggest_categorical(f"focus_stake_scale_month_{month:02d}", list(STAKE_SCALE_CHOICES)))
    gate = PresetGateConfig(
        exclude_odds_under_3=bool(t.suggest_categorical("focus_exclude_odds_under_3", [False, True])),
        exclude_odds_3_5=bool(t.suggest_categorical("focus_exclude_odds_3_5", [False, True])),
        exclude_odds_5_10=bool(t.suggest_categorical("focus_exclude_odds_5_10", [False, True])),
        exclude_odds_10_20=bool(t.suggest_categorical("focus_exclude_odds_10_20", [False, True])),
        exclude_odds_20_plus=bool(t.suggest_categorical("focus_exclude_odds_20_plus", [False, True])),
        halt_month_07=halt[7],
        halt_month_08=halt[8],
        halt_month_09=halt[9],
        halt_month_10=halt[10],
        stake_scale_month_07=stake[7],
        stake_scale_month_08=stake[8],
        stake_scale_month_09=stake[9],
        stake_scale_month_10=stake[10],
        apply_mode=cast(ApplyMode, t.suggest_categorical("focus_apply_mode", list(L4_FOCUS_GATE_APPLY_MODES))),
    )
    return repair_focus_gate_for_q3_exploration(gate)


def focus_pr_band_penalty(purchase_rate: float) -> tuple[float, float]:
    """利益最大参照帯 (20–32%) からの (penalty, bonus) を返す."""
    low, high = FOCUS_PR_BAND
    if low <= purchase_rate <= high:
        return 0.0, G_BAND_BONUS
    if purchase_rate < low:
        return (low - purchase_rate) * G_BAND_PENALTY_SCALE, 0.0
    return (purchase_rate - high) * G_BAND_PENALTY_SCALE, 0.0


def focus_pr_ratio_penalty(purchase_rate: float) -> float:
    """FPA009 比購入率が下限未満のとき減点する."""
    baseline_pr = FPA009_FOCUS_BASELINE_PURCHASE_RATE
    if baseline_pr <= 0.0:
        return 0.0
    pr_ratio = purchase_rate / baseline_pr
    if pr_ratio >= MIN_FOCUS_PR_RATIO_VS_FPA009:
        return 0.0
    return (MIN_FOCUS_PR_RATIO_VS_FPA009 - pr_ratio) * FOCUS_PR_RATIO_PENALTY_SCALE


def focus_race_shortfall_penalty(focus_n_races: int) -> float:
    """全窓購入レース数が信頼下限未満のとき減点する."""
    if focus_n_races <= 0 or focus_n_races >= MIN_OVERALL_RACES_FOR_TRUSTED_ROI:
        return 0.0
    shortfall = MIN_OVERALL_RACES_FOR_TRUSTED_ROI - focus_n_races
    return shortfall * 0.15


def score_l4_focus_milp_full_window(
    *,
    focus_purchase_rate: float,
    focus_roi_pct_overall: float,
    focus_roi_pct_year_2025: float,
    focus_roi_pct_year_2025_q3_raw: float,
    focus_roi_pct_year_2025_q3_gated: float = 0.0,
    focus_n_races: int = 0,
    focus_q3_n_bets_raw: int = 0,
    focus_q3_n_bets_gated: int = 0,
    fpa009_baseline_2025_pct: float = FPA009_FOCUS_YEAR_2025_BASELINE_PCT,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> L4FocusMilpScoreDetail:
    """参戦率最大化を主目的とし、G-ROI · G-YEAR · Q3 hard + 参戦率減点を適用する."""
    roi_below = max(0.0, G_ROI_MIN_PCT - focus_roi_pct_overall)
    g_year_gap = max(0.0, G_YEAR_MIN_PCT - focus_roi_pct_year_2025)
    g_q3_gap = max(0.0, G_Q3_MIN_PCT - focus_roi_pct_year_2025_q3_raw)
    if focus_q3_n_bets_gated >= MIN_FOCUS_Q3_BETS_GATED:
        g_q3_gap = max(g_q3_gap, G_Q3_MIN_PCT - focus_roi_pct_year_2025_q3_gated)

    roi_below_penalty = roi_below * 4.0
    g_year_penalty = g_year_gap * 6.0
    g_q3_penalty = g_q3_gap * 8.0
    hard_fail_penalty = roi_below_penalty + g_year_penalty + g_q3_penalty

    roi_met = focus_roi_pct_overall >= G_ROI_MIN_PCT
    year_met = g_year_met(focus_roi_pct_year_2025)
    q3_sample_trusted = focus_q3_n_bets_raw >= MIN_FOCUS_Q3_BETS_RAW
    q3_met = g_q3_met(
        focus_roi_pct_year_2025_q3_raw,
        q3_n_bets_raw=focus_q3_n_bets_raw,
        q3_roi_gated_pct=focus_roi_pct_year_2025_q3_gated,
        q3_n_bets_gated=focus_q3_n_bets_gated,
    )
    fpa009_improvement_pt = focus_roi_pct_year_2025 - fpa009_baseline_2025_pct
    q3_improvement_pt = focus_roi_pct_year_2025_q3_raw - FPA009_FOCUS_Q3_2025_BASELINE_PCT
    fpa009_non_inferior = focus_roi_pct_year_2025 >= fpa009_baseline_2025_pct

    hard_pass = roi_met and year_met and q3_met

    pr_component = focus_purchase_rate * 100.0
    year_bonus = max(0.0, fpa009_improvement_pt - FPA009_IMPROVEMENT_TARGET_PT) * 0.5
    q3_improvement_capped = min(max(0.0, q3_improvement_pt), Q3_BONUS_MAX_IMPROVEMENT_PT)
    q3_trust = min(1.0, focus_q3_n_bets_raw / MIN_FOCUS_Q3_BETS_RAW) if focus_q3_n_bets_raw > 0 else 0.0
    q3_bonus = q3_improvement_capped * Q3_BONUS_SCALE * q3_trust

    pr_band_penalty, pr_band_bonus = focus_pr_band_penalty(focus_purchase_rate)
    pr_ratio_penalty = focus_pr_ratio_penalty(focus_purchase_rate)
    race_shortfall_penalty = focus_race_shortfall_penalty(focus_n_races)
    participation_penalty = pr_band_penalty + pr_ratio_penalty + race_shortfall_penalty

    if scoring_mode == "hard" and not hard_pass:
        score = HARD_BAND_FAIL_SCORE - hard_fail_penalty
    elif scoring_mode == "soft":
        score = pr_component + year_bonus + q3_bonus + pr_band_bonus - participation_penalty - hard_fail_penalty
    else:
        score = pr_component + year_bonus + q3_bonus + pr_band_bonus - participation_penalty

    return L4FocusMilpScoreDetail(
        score=score,
        focus_purchase_rate=focus_purchase_rate,
        focus_n_races=focus_n_races,
        focus_q3_n_bets_raw=focus_q3_n_bets_raw,
        focus_q3_n_bets_gated=focus_q3_n_bets_gated,
        focus_roi_pct_overall=focus_roi_pct_overall,
        focus_roi_pct_year_2025=focus_roi_pct_year_2025,
        focus_roi_pct_year_2025_q3_raw=focus_roi_pct_year_2025_q3_raw,
        focus_roi_pct_year_2025_q3_gated=focus_roi_pct_year_2025_q3_gated,
        g_roi_met=roi_met,
        g_year_met=year_met,
        g_q3_met=q3_met,
        g_q3_sample_trusted=q3_sample_trusted,
        fpa009_non_inferior_met=fpa009_non_inferior,
        fpa009_improvement_pt=fpa009_improvement_pt,
        q3_improvement_pt=q3_improvement_pt,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        g_year_penalty=g_year_penalty,
        g_q3_penalty=g_q3_penalty,
        pr_band_penalty=pr_band_penalty,
        pr_band_bonus=pr_band_bonus,
        pr_ratio_penalty=pr_ratio_penalty,
        race_shortfall_penalty=race_shortfall_penalty,
        pr_component=pr_component,
        year_bonus=year_bonus,
        q3_bonus=q3_bonus,
    )


def describe_l4_focus_milp_lane() -> dict[str, object]:
    """計画書 · Optuna JSON 用 lane メタデータ."""
    return {
        "lane_id": L4_FOCUS_MILP_LANE_ID,
        "search_space_version": L4_FOCUS_MILP_SEARCH_SPACE_VERSION,
        "parent_lane": "L4 Phase 2",
        "warm_start_reference": "joint focus gate trial #24 + PG-8 focus throttle",
        "objective": "maximize_focus_pr_with_raw_q3_hard_and_gate_constraints",
        "g_roi_min_pct": G_ROI_MIN_PCT,
        "g_year_min_pct": G_YEAR_MIN_PCT,
        "g_q3_min_pct": G_Q3_MIN_PCT,
        "min_focus_q3_bets_raw": MIN_FOCUS_Q3_BETS_RAW,
        "min_focus_q3_bets_gated": MIN_FOCUS_Q3_BETS_GATED,
        "focus_gate_apply_modes": list(L4_FOCUS_GATE_APPLY_MODES),
        "min_focus_pr_ratio_vs_fpa009": MIN_FOCUS_PR_RATIO_VS_FPA009,
        "focus_pr_reference_band": list(FOCUS_PR_BAND),
        "fpa009_baseline_year_2025_pct": FPA009_FOCUS_YEAR_2025_BASELINE_PCT,
        "fpa009_baseline_q3_2025_pct": FPA009_FOCUS_Q3_2025_BASELINE_PCT,
        "fpa009_baseline_purchase_rate": FPA009_FOCUS_BASELINE_PURCHASE_RATE,
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "note": ("v3: G-Q3 は MILP 生 Q3 + ゲート後 Q3 · year_2025_q3_only 全 halt 禁止 · 本番 TOML 自動反映禁止"),
    }
