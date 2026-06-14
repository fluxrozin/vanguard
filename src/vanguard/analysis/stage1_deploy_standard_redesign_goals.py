"""標準プリセット新設計レーン (PG-9) の採用ゴールとスコアリング.

製品上の G-PR (利益最大 > 標準) は本 lane では **必須にしない**。
標準 > 利益最大の参戦率も許容する。券種はドctrine 固定ではなく探索空間で自由に選ぶ。
"""

from __future__ import annotations

from typing import Literal, TypedDict

ScoringMode = Literal["soft", "hard"]
DEFAULT_SCORING_MODE: ScoringMode = "hard"
HARD_BAND_FAIL_SCORE = -1_000_000_000.0

STANDARD_REDESIGN_LANE_ID = "PG-9"
STANDARD_REDESIGN_SEARCH_SPACE_VERSION = "standard_redesign_v1"

STANDARD_REDESIGN_ROI_MIN_PCT = 101.0
STANDARD_REDESIGN_ROI_MAX_PCT = 105.0

# 本 lane では G-PR 順位 (利益最大 > 標準) を hard 制約にしない
STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER = False

# MILP 探索時は券種重み・ドctrine 固定を外し bet_type_profile / free_bet_types を正本とする
STANDARD_REDESIGN_BET_TYPES_FREE = True


class StandardRedesignScoreDetail(TypedDict):
    """標準新設計 trial のスコア内訳."""

    score: float
    standard_purchase_rate: float
    standard_roi_pct: float
    roi_band_met: bool
    scoring_mode: ScoringMode
    roi_below_penalty: float
    roi_above_penalty: float
    g_pr_product_order_required: bool
    g_pr_product_order_met: bool | None


def standard_redesign_roi_band_met(roi_pct: float) -> bool:
    """全窓標準回収率が 101〜105% 帯内か."""
    return STANDARD_REDESIGN_ROI_MIN_PCT <= roi_pct <= STANDARD_REDESIGN_ROI_MAX_PCT


def score_standard_redesign_full_window(
    *,
    standard_purchase_rate: float,
    standard_roi_pct: float,
    pr_foc: float | None = None,
    pr_def: float | None = None,
    scoring_mode: ScoringMode = DEFAULT_SCORING_MODE,
) -> StandardRedesignScoreDetail:
    """全窓で標準参戦率を最大化し、回収率 101〜105% 帯を満たす trial を優先するスコア.

    ``scoring_mode="hard"`` のとき帯外は ``HARD_BAND_FAIL_SCORE`` 未満の大負値とし Optuna が選ばないようにする。
    ``scoring_mode="soft"`` のとき従来どおり帯外にも連続ペナルティを課す。

    G-PR は記録のみ (``STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER`` が False のとき加点・減点しない)。
    """
    roi_below = max(0.0, STANDARD_REDESIGN_ROI_MIN_PCT - standard_roi_pct)
    roi_above = max(0.0, standard_roi_pct - STANDARD_REDESIGN_ROI_MAX_PCT)
    band_met = standard_redesign_roi_band_met(standard_roi_pct)

    roi_below_penalty = roi_below * 4.0
    roi_above_penalty = roi_above * 2.0
    penalty = roi_below_penalty + roi_above_penalty
    pr_component = standard_purchase_rate * 100.0
    score = HARD_BAND_FAIL_SCORE - penalty if scoring_mode == "hard" and not band_met else pr_component - penalty

    g_pr_met: bool | None = None
    if pr_foc is not None and pr_def is not None:
        if STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER:
            g_pr_met = pr_foc > standard_purchase_rate > pr_def
        else:
            g_pr_met = standard_purchase_rate > pr_def

    return StandardRedesignScoreDetail(
        score=score,
        standard_purchase_rate=standard_purchase_rate,
        standard_roi_pct=standard_roi_pct,
        roi_band_met=band_met,
        scoring_mode=scoring_mode,
        roi_below_penalty=roi_below_penalty,
        roi_above_penalty=roi_above_penalty,
        g_pr_product_order_required=STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER,
        g_pr_product_order_met=g_pr_met,
    )


def describe_standard_redesign_lane() -> dict[str, object]:
    """計画書・Optuna JSON 用の lane メタデータ."""
    return {
        "lane_id": STANDARD_REDESIGN_LANE_ID,
        "search_space_version": STANDARD_REDESIGN_SEARCH_SPACE_VERSION,
        "objective": "maximize_standard_purchase_rate_full_window",
        "roi_band_pct": [STANDARD_REDESIGN_ROI_MIN_PCT, STANDARD_REDESIGN_ROI_MAX_PCT],
        "scoring_mode_default": DEFAULT_SCORING_MODE,
        "evaluation_window": "full_window_4961_required",
        "g_pr_product_order_required": STANDARD_REDESIGN_REQUIRE_G_PR_PRODUCT_ORDER,
        "bet_types_free": STANDARD_REDESIGN_BET_TYPES_FREE,
        "note": (
            "標準のみ再設計 · 利益最大・別券種は固定キャッシュ · "
            "G-PR 逆転 (標準>利益最大) 可 · 券種は bet_type_profile / free_bet_types"
        ),
    }
