"""予測実行 API のドメインモデル."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

BetType = Literal["win", "show", "wide", "quinella", "exacta", "trio", "trifecta"]
PredictionDecision = Literal["BET", "NO_BET", "ERROR"]
StrategyMode = Literal["long_horizon", "single_race_opt"]
NoBetStatus = Literal["warn", "stop"]
NoBetReasonCode = Literal[
    "EV_BELOW_THRESHOLD",
    "ODDS_UNAVAILABLE",
    "EMPTY_ENTRIES",
    "WIN_EV_BELOW_THRESHOLD",
    "SHOW_EV_BELOW_THRESHOLD",
    "WIDE_EV_BELOW_THRESHOLD",
    "QUINELLA_EV_BELOW_THRESHOLD",
    "EXACTA_EV_BELOW_THRESHOLD",
    "TRIO_EV_BELOW_THRESHOLD",
    "TRIFECTA_EV_BELOW_THRESHOLD",
    "FALLBACK_CIRCUIT_OPEN",
]
ALL_BET_TYPES: tuple[BetType, ...] = ("win", "show", "wide", "quinella", "exacta", "trio", "trifecta")
NO_BET_STOP_REASON_CODES: frozenset[NoBetReasonCode] = frozenset(
    {"ODDS_UNAVAILABLE", "EMPTY_ENTRIES", "FALLBACK_CIRCUIT_OPEN"}
)
NO_BET_REASON_LABELS: dict[NoBetReasonCode, str] = {
    "EV_BELOW_THRESHOLD": "期待値しきい値未達",
    "ODDS_UNAVAILABLE": "オッズ未取得",
    "EMPTY_ENTRIES": "出馬情報なし",
    "WIN_EV_BELOW_THRESHOLD": "単勝の期待値しきい値未達",
    "SHOW_EV_BELOW_THRESHOLD": "複勝の期待値しきい値未達",
    "WIDE_EV_BELOW_THRESHOLD": "ワイドの期待値しきい値未達",
    "QUINELLA_EV_BELOW_THRESHOLD": "馬連の期待値しきい値未達",
    "EXACTA_EV_BELOW_THRESHOLD": "馬単の期待値しきい値未達",
    "TRIO_EV_BELOW_THRESHOLD": "三連複の期待値しきい値未達",
    "TRIFECTA_EV_BELOW_THRESHOLD": "三連単の期待値しきい値未達",
    "FALLBACK_CIRCUIT_OPEN": "フォールバック回数上限超過",
}
NO_BET_NEXT_ACTIONS: dict[NoBetReasonCode, str] = {
    "EV_BELOW_THRESHOLD": "現時点では優位性が弱いため、見送りを継続すること",
    "ODDS_UNAVAILABLE": "最新データを取得してから再予測すること",
    "EMPTY_ENTRIES": "出馬情報の更新後に再予測すること",
    "WIN_EV_BELOW_THRESHOLD": "単勝は見送り、他券種の更新後再評価を検討すること",
    "SHOW_EV_BELOW_THRESHOLD": "複勝は見送り、他券種の更新後再評価を検討すること",
    "WIDE_EV_BELOW_THRESHOLD": "ワイドは見送り、相関条件の改善後に再評価すること",
    "QUINELLA_EV_BELOW_THRESHOLD": "馬連は見送り、他券種の更新後再評価を検討すること",
    "EXACTA_EV_BELOW_THRESHOLD": "馬単は見送り、他券種の更新後再評価を検討すること",
    "TRIO_EV_BELOW_THRESHOLD": "三連複は見送り、他券種の更新後再評価を検討すること",
    "TRIFECTA_EV_BELOW_THRESHOLD": "三連単は見送り、他券種の更新後再評価を検討すること",
    "FALLBACK_CIRCUIT_OPEN": "フォールバック異常が継続しているため手動点検完了まで停止すること",
}


def get_no_bet_status_by_reason_code(reason_code: NoBetReasonCode) -> NoBetStatus:
    """見送り理由コードから運用状態を返す."""
    if reason_code in NO_BET_STOP_REASON_CODES:
        return "stop"
    return "warn"


def build_no_bet_status_by_bet_type(
    reason_code_by_bet_type: dict[BetType, NoBetReasonCode],
) -> dict[BetType, NoBetStatus]:
    """券種別見送り理由コードから券種別運用状態を返す."""
    return {bet_type: get_no_bet_status_by_reason_code(code) for bet_type, code in reason_code_by_bet_type.items()}


def get_no_bet_reason_label(reason_code: NoBetReasonCode) -> str:
    """見送り理由コードの表示ラベルを返す."""
    return NO_BET_REASON_LABELS[reason_code]


def get_no_bet_next_action(reason_code: NoBetReasonCode) -> str:
    """見送り理由コードの推奨次アクションを返す."""
    return NO_BET_NEXT_ACTIONS[reason_code]


def build_no_bet_reason_label_by_bet_type(
    reason_code_by_bet_type: dict[BetType, NoBetReasonCode],
) -> dict[BetType, str]:
    """券種別見送り理由コードから表示ラベルを返す."""
    return {bet_type: get_no_bet_reason_label(code) for bet_type, code in reason_code_by_bet_type.items()}


def build_no_bet_next_action_by_bet_type(
    reason_code_by_bet_type: dict[BetType, NoBetReasonCode],
) -> dict[BetType, str]:
    """券種別見送り理由コードから次アクションを返す."""
    return {bet_type: get_no_bet_next_action(code) for bet_type, code in reason_code_by_bet_type.items()}


class ApiErrorDetail(BaseModel):
    """統一エラー形式."""

    code: str
    message: str
    details: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class RefreshRaceResponse(BaseModel):
    """最新データ再同期レスポンス."""

    race_id: str
    refresh_status: Literal["success", "partial", "failed"]
    data_version: str
    snapshot_at: str
    updated_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class PredictRaceRequest(BaseModel):
    """予測ジョブ起動リクエスト."""

    class SingleRaceOverrides(BaseModel):
        """単体レース最適化モードの上書き設定."""

        max_bet_per_race: int | None = Field(default=None, ge=100)
        max_tickets_total: int | None = Field(default=None, ge=1)
        max_tickets_per_bet_type: int | None = Field(default=None, ge=1)
        min_expected_return_index: float | None = Field(default=None, ge=0.0)
        max_share_per_bet_type: float | None = Field(default=None, ge=0.0, le=1.0)
        min_total_expected_profit_jpy: int | None = Field(default=None, ge=0)

    use_latest_data: bool = True
    allow_fallback: bool = True
    strategy_mode: StrategyMode = "long_horizon"
    single_race_overrides: SingleRaceOverrides | None = None
    idempotency_key: str | None = None


class PredictRaceAccepted(BaseModel):
    """予測ジョブ起動レスポンス."""

    job_id: str
    status: Literal["queued", "running"]
    race_id: str
    data_version: str
    snapshot_at: str
    fallback_used: bool


class SingleRaceOptionPreset(BaseModel):
    """単体レース最適化モードのオプション値."""

    max_bet_per_race: int = Field(ge=100)
    max_tickets_total: int = Field(ge=1)
    max_tickets_per_bet_type: int = Field(ge=1)
    min_expected_return_index: float = Field(ge=0.0)
    max_share_per_bet_type: float = Field(ge=0.0, le=1.0)
    min_total_expected_profit_jpy: int = Field(ge=0)


class SingleRaceOptionPresetsResponse(BaseModel):
    """単体レース最適化モードのプリセット一覧."""

    conservative: SingleRaceOptionPreset
    standard: SingleRaceOptionPreset
    aggressive: SingleRaceOptionPreset


class PredictionTicket(BaseModel):
    """購入候補チケット."""

    race_id: str
    horse_number: int
    horse_name: str
    horse_number_2: int | None = Field(default=None, description="組み合わせ券の2頭目馬番")
    horse_name_2: str | None = Field(default=None, description="組み合わせ券の2頭目馬名")
    horse_number_3: int | None = Field(default=None, description="三連系の3頭目馬番")
    horse_name_3: str | None = Field(default=None, description="三連系の3頭目馬名")
    bet_type: BetType = "win"
    confidence: float = Field(ge=0.0, le=1.0)
    expected_return_index: float = Field(description="相対期待値指標")
    recommended_bet_unit: int = Field(ge=100, description="推奨投資額(円)")
    reason: str = ""


class PredictionStrategySummary(BaseModel):
    """予測戦略サマリー."""

    strategy_name: str
    strategy_mode: StrategyMode = "long_horizon"
    objective_name: str = "long_horizon_survivability"
    objective_score: float | None = None
    n_tickets: int
    total_recommended_bet: int
    budget_per_race: int = Field(ge=0, description="レース当たり予算上限(円)")
    budget_per_day: int = Field(ge=0, description="日次予算上限(円)")
    caution_message: str
    source_path: str | None = None
    grade_special_target: bool = False
    grade_special_applied: bool = False
    grade_special_reason: str | None = None


class PredictionResultPayload(BaseModel):
    """ジョブ成功時の予測結果."""

    race_id: str
    prediction_version: str
    generated_at: str
    data_version: str
    snapshot_at: str
    fallback_used: bool
    computed_minutes_before: int | None = None
    applied_minutes_before: int | None = None
    decision: PredictionDecision
    no_bet_reason_code: NoBetReasonCode | None = None
    no_bet_reason_label: str | None = None
    no_bet_next_action: str | None = None
    no_bet_reason_code_by_bet_type: dict[BetType, NoBetReasonCode] | None = None
    no_bet_reason_label_by_bet_type: dict[BetType, str] | None = None
    no_bet_next_action_by_bet_type: dict[BetType, str] | None = None
    no_bet_status_by_bet_type: dict[BetType, NoBetStatus] | None = None
    no_bet_reason: str | None = None
    tickets: list[PredictionTicket]
    reference_tickets: list[PredictionTicket] | None = None
    strategy_summary: PredictionStrategySummary


class JobStatusResponse(BaseModel):
    """ジョブ状態レスポンス."""

    job_id: str
    status: Literal["queued", "running", "succeeded", "failed", "canceled"]
    progress_pct: int = Field(ge=0, le=100)
    race_id: str
    started_at: str | None = None
    finished_at: str | None = None
    result: PredictionResultPayload | None = None
    error: ApiErrorDetail | None = None


class LatestPredictionResponse(BaseModel):
    """直近予測の取得レスポンス."""

    race_id: str
    prediction_version: str
    generated_at: str
    data_version: str
    snapshot_at: str
    fallback_used: bool
    computed_minutes_before: int | None = None
    applied_minutes_before: int | None = None
    decision: PredictionDecision
    no_bet_reason_code: NoBetReasonCode | None = None
    no_bet_reason_label: str | None = None
    no_bet_next_action: str | None = None
    no_bet_reason_code_by_bet_type: dict[BetType, NoBetReasonCode] | None = None
    no_bet_reason_label_by_bet_type: dict[BetType, str] | None = None
    no_bet_next_action_by_bet_type: dict[BetType, str] | None = None
    no_bet_status_by_bet_type: dict[BetType, NoBetStatus] | None = None
    no_bet_reason: str | None = None
    tickets: list[PredictionTicket]
    reference_tickets: list[PredictionTicket] | None = None
    strategy_summary: PredictionStrategySummary
