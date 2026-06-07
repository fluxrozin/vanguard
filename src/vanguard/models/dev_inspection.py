"""Dev UI 向けレース監査・dry-run レスポンスモデル."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

GateWaterfallStatus = Literal["pass", "fail", "skip", "not_evaluated"]
GateWaterfallSource = Literal["live", "batch_sim"]


class GateWaterfallItem(BaseModel):
    """NO_BET / 品質ゲートの 1 行."""

    gate_id: str
    label: str
    status: GateWaterfallStatus
    detail: str | None = None
    source: GateWaterfallSource = "live"


class InferencePathStep(BaseModel):
    """推論経路の 1 ステップ."""

    step_id: str
    label: str
    status: Literal["ok", "failed", "skipped", "fallback"]
    detail: str | None = None


class PredictionDataQualityDebug(BaseModel):
    """リアルタイム特徴量のデータ品質監査."""

    feature_missing_rate: float | None = Field(
        default=None,
        description="学習時 feature_columns に対する NaN 率 (0〜1)",
    )
    feature_columns_total: int = 0
    feature_columns_present: int = 0
    feature_columns_missing: list[str] = Field(default_factory=list)
    feature_columns_imputed_defaults: list[str] = Field(default_factory=list)
    optional_join_entry_stats_rate: float | None = None
    optional_join_previous_races_rate: float | None = None
    optional_join_discourse_rate: float | None = None
    audit_status: Literal["ok", "warn", "critical"] = "ok"
    audit_message: str | None = None


class PredictionModelHealthDebug(BaseModel):
    """推論成果物の配置状況."""

    models_dir: str
    ui_prediction_mode: str
    stage1_model_available: bool
    meta_model_live_available: bool
    pipeline_predictions_available: bool
    pipeline_predictions_path: str | None = None
    pipeline_race_row_available: bool = False
    ranking_aux_enabled: bool = False


class BetRecommendationDecomposition(BaseModel):
    """bet_recommendation_score の内訳."""

    ev_total_jpy: float | None = None
    std_total_jpy: float | None = None
    p_any_hit: float | None = None
    total_stake_jpy: float | None = None
    composite_0_1: float | None = None
    raw_scale_1_5: float | None = None
    fallback_penalty_applied: bool = False
    plackett_luce_used: bool = False
    score: int | None = None
    stars: int | None = None


class SourceDivergenceDebug(BaseModel):
    """リアルタイム ML とパイプライン CSV の勝率ベクトル乖離."""

    pipeline_available: bool
    realtime_attempted: bool
    realtime_success: bool
    l1_win_prob: float | None = None
    top_horse_match: bool | None = None
    pipeline_top_horse: int | None = None
    realtime_top_horse: int | None = None
    pipeline_win_probs: dict[int, float] = Field(default_factory=dict)
    realtime_win_probs: dict[int, float] = Field(default_factory=dict)


class RaceDevInspectionResponse(BaseModel):
    """GET /api/dev/races/{race_id}/inspection のレスポンス."""

    race_id: str
    data_quality: PredictionDataQualityDebug
    model_health: PredictionModelHealthDebug
    gate_waterfall: list[GateWaterfallItem] = Field(default_factory=list)
    batch_sim_gates: list[GateWaterfallItem] = Field(default_factory=list)
    inference_path: list[InferencePathStep] = Field(default_factory=list)
    bet_rating_decomposition: BetRecommendationDecomposition | None = None
    source_divergence: SourceDivergenceDebug | None = None
    investigation_bundle: dict[str, object] = Field(default_factory=dict)
    investigation_markdown: str = Field(
        default="",
        description="Cursor 向けデバッグ Markdown (予測+監査の単一ファイル)",
    )


class DevRaceSummaryItem(BaseModel):
    """Dev レース一覧フィルタ用の予測サマリー."""

    race_id: str
    has_prediction: bool
    decision: str | None = None
    fallback_used: bool | None = None
    strategy_name: str | None = None
    no_bet_reason_code: str | None = None
    prediction_source: str | None = None
    computed_minutes_before: int | None = None
    realtime_ml_failure_code: str | None = None


class DevRaceSummaryResponse(BaseModel):
    """GET /api/dev/races/summary."""

    race_date: str
    items: list[DevRaceSummaryItem] = Field(default_factory=list)


class DayDevInvestigationReportResponse(BaseModel):
    """GET /api/dev/races/investigation-report の日次まとめレポート."""

    race_date: str
    race_count: int
    investigation_markdown: str = Field(
        default="",
        description="指定日の全レースをコンパクト形式でまとめたデバッグ Markdown",
    )


class WeeklyNoBetRaceItem(BaseModel):
    """週次 NO_BET ドリルダウン 1 行."""

    race_id: str
    race_date: str
    decision: str
    no_bet_reason: str
    grade_cd: str | None = None


class WeeklyNoBetDrilldownResponse(BaseModel):
    """GET /api/dev/monitoring/weekly-no-bet-races."""

    week_label: str
    race_decision_path: str | None = None
    items: list[WeeklyNoBetRaceItem] = Field(default_factory=list)


class DevPredictDryRunRequest(BaseModel):
    """POST /api/dev/races/{race_id}/predict-dry-run."""

    ui_prediction_mode: Literal["realtime_first", "pipeline_first"] | None = None
    pro_race_tactic: str | None = None
    allow_fallback: bool = True
