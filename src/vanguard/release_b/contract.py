"""Release B experimental 契約 (activation design 正本から固定)."""

from __future__ import annotations

from dataclasses import dataclass

CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
FEATURE_SET_ID = "FT-T-PURE-EXT-A"
POLICY_ID = "top2_per_race"
DETECTION_SCORE_COL = "detection_score_raw"
CALIBRATED_SCORE_COL = "calibrated_score"
RELEASE_SCOPE = "Release_B_admin_only_experimental"


@dataclass(frozen=True)
class ReleaseBContract:
    """Release B 運用契約 (本番 portfolio TOML とは独立)."""

    candidate_id: str = CANDIDATE_ID
    feature_set_id: str = FEATURE_SET_ID
    policy_id: str = POLICY_ID
    detection_score_col: str = DETECTION_SCORE_COL
    calibrated_score_col: str = CALIBRATED_SCORE_COL
    release_scope: str = RELEASE_SCOPE
    stake_per_ticket_jpy: int = 100
    max_stake_per_race_jpy: int = 1_000
    max_stake_per_day_jpy: int = 3_400
    max_stake_per_week_jpy: int = 17_000
    max_stake_per_month_jpy: int = 60_000
    initial_bankroll_jpy: int = 100_000
    bankroll_floor_jpy: int = 100
    runtime_max_drawdown_halt: float = -0.10
    consecutive_loss_races_halt: int = 5
    calibrated_score_floor: float = 0.12
    min_odds: float = 2.0
    top_k_per_race: int = 2
    production_activation: bool = False


DEFAULT_CONTRACT = ReleaseBContract()

RELEASE_B_UI_LABELS: dict[str, object] = {
    "title": "Release B Experimental",
    "subtitle": "管理者限定・研究運用中",
    "disclaimer": "正式本番モデルではありません",
    "budget_note": "予算上限内でのみ表示・記録されます",
    "signal_labels_allowed": [
        "experimental candidate",
        "research signal",
        "admin-only signal",
    ],
    "signal_labels_forbidden": [
        "自信あり",
        "本番推奨",
        "正式採用モデル",
        "production candidate",
        "勝てる",
    ],
}
