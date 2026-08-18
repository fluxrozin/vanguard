"""予測実行 API のドメインモデル."""

from __future__ import annotations

from typing import Literal, Self, cast

from pydantic import BaseModel, Field, model_validator

from vanguard.models.dev_debug import EntryHorseDevMetrics, PredictionDevDebug
from vanguard.models.race import RaceEntry

BetType = Literal["win", "show", "wide", "frame_quinella", "quinella", "exacta", "trio", "trifecta"]
EntryMarkKind = Literal["honmei", "aite", "sankou"]
MarkBasis = Literal["pre_budget_ev_win", "budget_tickets"]
PredictionDecision = Literal["BET", "NO_BET", "ERROR"]
RaceEvaluationOutcome = Literal["hit", "miss"]
SettlementOutcome = Literal["settled", "full_refund", "race_cancelled", "horse_scratched"]
StrategyMode = Literal["long_horizon", "single_race_opt"]
ProRaceTactic = Literal[
    "conservative",
    "standard",
    "diversify",
    "aggressive",
    "gamble",
    "focus",
    "defensive",
    "steady",
    "l4_participation",
]
TrialPresetKey = Literal["steady", "l4_participation"]
TacticProfileVersion = Literal["v2", "v3"]
SingleRacePresetKey = ProRaceTactic
NoBetStatus = Literal["warn", "stop"]
LegacySessionMode = Literal["pro", "play"]
LegacyPurchaseStatus = Literal["pending", "committed", "passed"]
LegacyPlayRaceStance = Literal["normal", "all_in"]
NoBetReasonCode = Literal[
    "EV_BELOW_THRESHOLD",
    "ODDS_UNAVAILABLE",
    "EMPTY_ENTRIES",
    "WIN_EV_BELOW_THRESHOLD",
    "SHOW_EV_BELOW_THRESHOLD",
    "WIDE_EV_BELOW_THRESHOLD",
    "FRAME_QUINELLA_EV_BELOW_THRESHOLD",
    "QUINELLA_EV_BELOW_THRESHOLD",
    "EXACTA_EV_BELOW_THRESHOLD",
    "TRIO_EV_BELOW_THRESHOLD",
    "TRIFECTA_EV_BELOW_THRESHOLD",
    "FALLBACK_CIRCUIT_OPEN",
    "RACE_TYPE_SKIP",
    "ALLOCATION_ZERO",
    "DECISION_SCORE_BELOW_THRESHOLD",
    "MIN_CONFIDENCE_GAP",
    "DAILY_BUDGET_LIMIT",
    "NO_CANDIDATE",
    "ODDS_DROP_SKIP",
    "ODDS_VOLATILITY_SKIP",
    "FEATURE_MISSING_SKIP",
    "SINGLE_RACE_PROFIT_GATE",
    "SINGLE_RACE_TICKET_GATE",
    "SINGLE_RACE_P10_GATE",
    "SINGLE_RACE_CONCENTRATION_GATE",
    "TACTIC_MIN_DISTINCT_HORSES",
    "STAKING_HALT",
]
ALL_BET_TYPES: tuple[BetType, ...] = (
    "win",
    "show",
    "wide",
    "frame_quinella",
    "quinella",
    "exacta",
    "trio",
    "trifecta",
)


def _coerce_bet_recommendation_fields(data: dict[str, object]) -> dict[str, object]:
    """旧 JSON に bet_recommendation_score / prediction_confidence が無い場合に補完する."""
    out = dict(data)
    if "bet_recommendation_score" not in out:
        if out.get("decision") != "BET":
            out["bet_recommendation_score"] = 0
        else:
            stars = out.get("bet_recommendation_stars")
            if isinstance(stars, (int, float)) and 1 <= int(stars) <= 5:
                out["bet_recommendation_score"] = int(stars) * 20
            else:
                out["bet_recommendation_score"] = 0
    if "prediction_confidence_score" not in out:
        conf_stars = out.get("prediction_confidence_stars")
        if isinstance(conf_stars, (int, float)) and 1 <= int(conf_stars) <= 5:
            out["prediction_confidence_score"] = int(conf_stars) * 20
        else:
            out["prediction_confidence_score"] = 0
    if "prediction_confidence_stars" not in out:
        conf_score = out.get("prediction_confidence_score")
        if isinstance(conf_score, (int, float)) and int(conf_score) > 0:
            out["prediction_confidence_stars"] = min(5, max(1, (int(conf_score) + 19) // 20))
        else:
            out["prediction_confidence_stars"] = 0
    return out


NO_BET_STOP_REASON_CODES: frozenset[NoBetReasonCode] = frozenset(
    {"ODDS_UNAVAILABLE", "EMPTY_ENTRIES", "FALLBACK_CIRCUIT_OPEN", "STAKING_HALT"}
)
NO_BET_REASON_LABELS: dict[NoBetReasonCode, str] = {
    "EV_BELOW_THRESHOLD": "現時点では優位性が低いため",
    "ODDS_UNAVAILABLE": "オッズを取得できなかったため",
    "EMPTY_ENTRIES": "出馬情報がないため",
    "WIN_EV_BELOW_THRESHOLD": "優位性が低いため",
    "SHOW_EV_BELOW_THRESHOLD": "優位性が低いため",
    "WIDE_EV_BELOW_THRESHOLD": "優位性が低いため",
    "FRAME_QUINELLA_EV_BELOW_THRESHOLD": "優位性が低いため",
    "QUINELLA_EV_BELOW_THRESHOLD": "優位性が低いため",
    "EXACTA_EV_BELOW_THRESHOLD": "優位性が低いため",
    "TRIO_EV_BELOW_THRESHOLD": "優位性が低いため",
    "TRIFECTA_EV_BELOW_THRESHOLD": "優位性が低いため",
    "FALLBACK_CIRCUIT_OPEN": "フォールバック異常が継続しているため",
    "RACE_TYPE_SKIP": "対象外レースのため",
    "ALLOCATION_ZERO": "配分できないため",
    "DECISION_SCORE_BELOW_THRESHOLD": "判断スコアが不足しているため",
    "MIN_CONFIDENCE_GAP": "信頼度差が不足しているため",
    "DAILY_BUDGET_LIMIT": "日次予算上限に達したため",
    "NO_CANDIDATE": "購入候補がないため",
    "ODDS_DROP_SKIP": "オッズが急落したため",
    "ODDS_VOLATILITY_SKIP": "オッズ変動が大きいため",
    "FEATURE_MISSING_SKIP": "特徴量が欠損しているため",
    "SINGLE_RACE_PROFIT_GATE": "期待利益が不足しているため",
    "SINGLE_RACE_TICKET_GATE": "券種数条件を満たさないため",
    "SINGLE_RACE_P10_GATE": "下位利益条件を満たさないため",
    "SINGLE_RACE_CONCENTRATION_GATE": "集中度上限を超えるため",
    "TACTIC_MIN_DISTINCT_HORSES": "軸馬数が不足しているため",
    "STAKING_HALT": "週次の安全装置により購入停止中のため",
}
NO_BET_NEXT_ACTIONS: dict[NoBetReasonCode, str | None] = {
    "EV_BELOW_THRESHOLD": None,
    "ODDS_UNAVAILABLE": "最新データを取得してから再予測する",
    "EMPTY_ENTRIES": "出馬情報の更新後に再予測する",
    "WIN_EV_BELOW_THRESHOLD": None,
    "SHOW_EV_BELOW_THRESHOLD": None,
    "WIDE_EV_BELOW_THRESHOLD": None,
    "FRAME_QUINELLA_EV_BELOW_THRESHOLD": None,
    "QUINELLA_EV_BELOW_THRESHOLD": None,
    "EXACTA_EV_BELOW_THRESHOLD": None,
    "TRIO_EV_BELOW_THRESHOLD": None,
    "TRIFECTA_EV_BELOW_THRESHOLD": None,
    "FALLBACK_CIRCUIT_OPEN": "手動点検完了まで停止する",
    "RACE_TYPE_SKIP": None,
    "ALLOCATION_ZERO": "条件変更後に再評価する",
    "DECISION_SCORE_BELOW_THRESHOLD": "改善後に再評価する",
    "MIN_CONFIDENCE_GAP": None,
    "DAILY_BUDGET_LIMIT": None,
    "NO_CANDIDATE": None,
    "ODDS_DROP_SKIP": "再取得後に再評価する",
    "ODDS_VOLATILITY_SKIP": "安定後に再評価する",
    "FEATURE_MISSING_SKIP": "データ更新後に再評価する",
    "SINGLE_RACE_PROFIT_GATE": "条件変更後に再評価する",
    "SINGLE_RACE_TICKET_GATE": "設定見直し後に再評価する",
    "SINGLE_RACE_P10_GATE": None,
    "SINGLE_RACE_CONCENTRATION_GATE": "配分見直し後に再評価する",
    "TACTIC_MIN_DISTINCT_HORSES": "候補馬が増えたら再評価する",
    "STAKING_HALT": "週次監視の安全装置(ガードレール)を確認する",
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


def get_no_bet_next_action(reason_code: NoBetReasonCode) -> str | None:
    """見送り理由コードの推奨次アクションを返す。理由のみで足りる場合は None。"""
    return NO_BET_NEXT_ACTIONS[reason_code]


def build_no_bet_reason_label_by_bet_type(
    reason_code_by_bet_type: dict[BetType, NoBetReasonCode],
) -> dict[BetType, str]:
    """券種別見送り理由コードから表示ラベルを返す."""
    return {bet_type: get_no_bet_reason_label(code) for bet_type, code in reason_code_by_bet_type.items()}


def build_no_bet_next_action_by_bet_type(
    reason_code_by_bet_type: dict[BetType, NoBetReasonCode],
) -> dict[BetType, str] | None:
    """券種別見送り理由コードから次アクションを返す。理由のみで足りる券種は省略する。"""
    out: dict[BetType, str] = {}
    for bet_type, code in reason_code_by_bet_type.items():
        action = get_no_bet_next_action(code)
        if action:
            out[bet_type] = action
    return out or None


def build_ev_below_threshold_reason_code_by_bet_type() -> dict[BetType, NoBetReasonCode]:
    """レース全体 EV 未達時の券種別理由コード (券種ごとの EV 閾値ラベル)."""
    return {
        "win": "WIN_EV_BELOW_THRESHOLD",
        "show": "SHOW_EV_BELOW_THRESHOLD",
        "wide": "WIDE_EV_BELOW_THRESHOLD",
        "frame_quinella": "FRAME_QUINELLA_EV_BELOW_THRESHOLD",
        "quinella": "QUINELLA_EV_BELOW_THRESHOLD",
        "exacta": "EXACTA_EV_BELOW_THRESHOLD",
        "trio": "TRIO_EV_BELOW_THRESHOLD",
        "trifecta": "TRIFECTA_EV_BELOW_THRESHOLD",
    }


def build_no_bet_reason_maps(
    reason_code: NoBetReasonCode,
    *,
    scoped_bet_types: tuple[BetType, ...] | None = None,
) -> tuple[
    dict[BetType, NoBetReasonCode],
    dict[BetType, str],
    dict[BetType, str] | None,
    dict[BetType, NoBetStatus],
]:
    """レース見送りコードから券種別マップを構築する.

    ``EV_BELOW_THRESHOLD`` のみ券種別 EV コードを付与する。
    それ以外はレース理由を ``scoped_bet_types`` (未指定時は全券種) に揃える。
    """
    code_by_bet_type: dict[BetType, NoBetReasonCode]
    if reason_code == "EV_BELOW_THRESHOLD":
        code_by_bet_type = build_ev_below_threshold_reason_code_by_bet_type()
    else:
        bet_types = scoped_bet_types if scoped_bet_types else ALL_BET_TYPES
        code_by_bet_type = {bet_type: reason_code for bet_type in bet_types}
    return (
        code_by_bet_type,
        build_no_bet_reason_label_by_bet_type(code_by_bet_type),
        build_no_bet_next_action_by_bet_type(code_by_bet_type),
        build_no_bet_status_by_bet_type(code_by_bet_type),
    )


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
        cover_pass_enabled: bool | None = Field(
            default=None,
            description="True のとき第1段後に残予算でカバー通過(相関抑制・的中寄り)を試みる",
        )
        cover_pass_extra_budget_jpy: int | None = Field(
            default=None,
            ge=0,
            description="カバー通過 ON 時に第1段予算へ上乗せする第2段専用枠(円)。未指定時はポートフォリオ既定",
        )
        objective_or_hit_weight: float | None = Field(
            default=None,
            ge=0.0,
            description="confidence を券別的中確率の代理とした OR 的中目的の重み。正で限界貪欲(MILP 非使用)",
        )

    use_latest_data: bool = True
    allow_fallback: bool = True
    strategy_mode: StrategyMode = "long_horizon"
    pro_race_tactic: ProRaceTactic | None = Field(
        default=None,
        description="PRO 1 レース戦術 (conservative/diversify/aggressive/focus)。gamble=legacy。指定時 single_race_opt",
    )
    single_race_overrides: SingleRaceOverrides | None = None
    single_race_preset: SingleRacePresetKey | None = Field(
        default=None,
        description="単体レース最適化時に UI で選んでいたプリセット鍵 (スナップショット保存・復元用)",
    )
    idempotency_key: str | None = None

    @model_validator(mode="after")
    def _validate_pro_race_tactic(self) -> Self:
        if self.pro_race_tactic is not None:
            if self.single_race_preset is None:
                self.single_race_preset = self.pro_race_tactic
            self.strategy_mode = "single_race_opt"
        return self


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
    cover_pass_enabled: bool = Field(
        default=False,
        description="第1段選抜後に残予算でカバー通過を有効にするか",
    )
    cover_pass_extra_budget_jpy: int = Field(
        default=0,
        ge=0,
        description="カバー通過 ON 時の第2段専用の上乗せ予算(円)。第1段の max_bet_per_race に加算される",
    )
    objective_or_hit_weight: float = Field(
        default=0.0,
        ge=0.0,
        description="OR 的中(独立近似)の目的重み。0 で従来の期待利益優先のみ",
    )


class PredictionTicket(BaseModel):
    """購入候補チケット."""

    race_id: str
    horse_number: int
    horse_name: str
    horse_number_2: int | None = Field(
        default=None,
        description="組み合わせ券の2頭目(通常は馬番。`bet_type=frame_quinella` のとき枠番)",
    )
    horse_name_2: str | None = Field(default=None, description="組み合わせ券の2頭目馬名")
    horse_number_3: int | None = Field(default=None, description="三連系の3頭目馬番")
    horse_name_3: str | None = Field(default=None, description="三連系の3頭目馬名")
    bet_type: BetType = "win"
    confidence: float = Field(ge=0.0, le=1.0)
    expected_return_index: float = Field(description="相対期待値指標")
    recommended_bet_unit: int = Field(ge=100, description="推奨投資額(円)")
    reason: str = ""
    selection_weight: float | None = Field(
        default=None,
        ge=0.0,
        description="M-10 案 A: MILP/順位重み用 Meta スコア。confidence (EV 確率) とは分離",
    )


class EvaluationResultPlace(BaseModel):
    """評価 UI 向け: 確定着順 1〜3 位(参考表示)."""

    finish_position: int = Field(ge=1, le=3, description="着順")
    horse_number: int = Field(ge=1, description="馬番")
    horse_name: str = Field(default="", description="馬名")


class EvaluatedTicketResult(BaseModel):
    """評価モード: 1 枚の購入候補に対する払戻突合せ結果."""

    ticket_index: int = Field(ge=0, description="予測レスポンス tickets 配列上のインデックス")
    bet_type: BetType
    horse_number: int
    horse_number_2: int | None = None
    horse_number_3: int | None = None
    recommended_bet_unit: int = Field(ge=100, description="評価に用いた投資額(円)")
    is_hit: bool = Field(description="的中したか")
    payout_amount_per_100: int = Field(
        ge=0,
        description="100 円あたり払戻金額(JRA 形式)。不的中時は 0",
    )
    payout_popularity: int | None = Field(
        default=None,
        ge=1,
        description="的中時の払戻行人気順位 (payouts.popularity。1=1番人気)。不的中・欠損時は null",
    )
    return_jpy: int = Field(ge=0, description="払戻金合計(円・切り捨て)")
    profit_jpy: int = Field(description="損益(円)=払戻-投資")
    settlement_outcome: SettlementOutcome = Field(
        default="settled",
        description="settled=通常決済。full_refund/race_cancelled/horse_scratched=返還・取消 (profit=0)",
    )


class PredictionEvaluationResponse(BaseModel):
    """評価モード API のレスポンス."""

    race_id: str
    prediction_version: str
    total_stake_jpy: int = Field(ge=0)
    total_return_jpy: int = Field(ge=0)
    total_profit_jpy: int
    recovery_rate: float = Field(
        ge=0.0,
        description="回収率=total_return_jpy/total_stake_jpy。投資 0 のとき 0",
    )
    result_places: list[EvaluationResultPlace] = Field(
        default_factory=list,
        description="確定着順 1〜3 位(参考)。DB 未取得時は空",
    )
    tickets: list[EvaluatedTicketResult]


class EvaluatePredictionRequest(BaseModel):
    """評価モード API のリクエスト."""

    prediction_version: str | None = Field(
        default=None,
        description="評価対象の prediction_version。省略時は直近予測",
    )


class RealtimeMlDiagnostics(BaseModel):
    """リアルタイム ML 推論の試行結果. UI 向け診断."""

    attempted: bool = Field(default=False, description="リアルタイム ML 推論を実行したか")
    inference_success: bool = Field(
        default=False,
        description="ML 推論が勝率まで成功したか (チケット0件でも True になり得る)",
    )
    ticket_candidates_built: bool = Field(
        default=False,
        description="購入候補チケットが1件以上構成されたか",
    )
    success: bool = Field(
        default=False,
        description="後方互換。新規は inference_success と同値。古い JSON はヘルパーで解釈する",
    )
    failure_code: str | None = Field(
        default=None,
        description=("補足コード。推論失敗時は原因コード。推論成功かつ候補0件のときは empty_ticket_candidates"),
    )
    failure_message: str | None = Field(default=None, description="UI 表示用の日本語メッセージ")
    failure_detail_code: str | None = Field(
        default=None,
        description="failure_code 直下の補足コード (例: empty_features 時の DB 状況区分)",
    )
    failure_detail_message: str | None = Field(
        default=None,
        description="failure_message を補足する日本語の詳細説明 (UI で併記する)",
    )


def is_realtime_ml_inference_success(diagnostics: RealtimeMlDiagnostics) -> bool:
    """ML 推論 (勝率算出) が成功したか."""
    if not diagnostics.attempted:
        return False
    if diagnostics.inference_success:
        return True
    if diagnostics.failure_code == "empty_ticket_candidates":
        return True
    return diagnostics.success


def is_realtime_ml_ticket_candidates_built(diagnostics: RealtimeMlDiagnostics) -> bool:
    """購入候補チケットが1件以上できたか."""
    if not is_realtime_ml_inference_success(diagnostics):
        return False
    if diagnostics.inference_success:
        return diagnostics.ticket_candidates_built
    if diagnostics.failure_code == "empty_ticket_candidates":
        return False
    return diagnostics.success


def is_realtime_ml_inference_failure(diagnostics: RealtimeMlDiagnostics) -> bool:
    """ML 推論そのものが失敗したか (候補0件は失敗に含めない)."""
    return diagnostics.attempted and not is_realtime_ml_inference_success(diagnostics)


def normalize_realtime_ml_diagnostics(diagnostics: RealtimeMlDiagnostics) -> RealtimeMlDiagnostics:
    """API 出力前に推論/チケット成否フィールドを正規化する (旧スナップショットの矛盾を解消)."""
    if not diagnostics.attempted:
        return diagnostics
    inference_ok = is_realtime_ml_inference_success(diagnostics)
    tickets_built = is_realtime_ml_ticket_candidates_built(diagnostics)
    if (
        diagnostics.inference_success == inference_ok
        and diagnostics.ticket_candidates_built == tickets_built
        and diagnostics.success == inference_ok
    ):
        return diagnostics
    return diagnostics.model_copy(
        update={
            "inference_success": inference_ok,
            "ticket_candidates_built": tickets_built,
            "success": inference_ok,
        }
    )


_EMPTY_TICKET_CANDIDATES_MESSAGE = "買い候補0件(期待値・購入額の制約)。推論は成功しており見送り"
EMPTY_TICKET_CANDIDATES_MESSAGE = _EMPTY_TICKET_CANDIDATES_MESSAGE


def realtime_ml_diagnostics_inference_ok(
    *,
    ticket_candidates_built: bool,
    failure_code: str | None = None,
    failure_message: str | None = None,
    failure_detail_code: str | None = None,
    failure_detail_message: str | None = None,
) -> RealtimeMlDiagnostics:
    """推論成功時の diagnostics を組み立てる."""
    return RealtimeMlDiagnostics(
        attempted=True,
        inference_success=True,
        ticket_candidates_built=ticket_candidates_built,
        success=True,
        failure_code=failure_code,
        failure_message=failure_message,
        failure_detail_code=failure_detail_code,
        failure_detail_message=failure_detail_message,
    )


def realtime_ml_diagnostics_inference_failed(
    *,
    failure_code: str,
    failure_message: str | None = None,
    failure_detail_code: str | None = None,
    failure_detail_message: str | None = None,
) -> RealtimeMlDiagnostics:
    """推論失敗時の diagnostics を組み立てる."""
    return RealtimeMlDiagnostics(
        attempted=True,
        inference_success=False,
        ticket_candidates_built=False,
        success=False,
        failure_code=failure_code,
        failure_message=failure_message,
        failure_detail_code=failure_detail_code,
        failure_detail_message=failure_detail_message,
    )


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
    realtime_ml_diagnostics: RealtimeMlDiagnostics = Field(default_factory=RealtimeMlDiagnostics)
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
    bet_recommendation_score: int = Field(
        0,
        ge=0,
        le=100,
        description=(
            "レース単位のBET推奨の総合スコア(100点満点・整数)。"
            "Plackett-Luce 着順のモンテカルロに用いる勝率は、リアルタイムMLで候補を生成した場合は"
            "ML出力をレース内で正規化した周辺勝率、それ以外は出馬表オッズの逆数正規化である。"
            "同一レース内の結合構造に沿って合計損益の平均・標準偏差と"
            "少なくとも1枚的中確率を推定して正規化・重み付き合成する。"
            "単勝のみかつ馬番が互いに異なるときは的中確率を排他的和 min(1,sum p) で厳密化する。"
            "勝率が使えないときは券間独立近似にフォールバックする。"
            "表示用チケットがあれば算出する。分析できないときは0。"
            "フォールバック経由時は内部スケールを1段下げて控えめに補正する"
        ),
    )
    bet_recommendation_stars: int = Field(
        0,
        ge=0,
        le=5,
        description=(
            "bet_recommendation_score を20点幅で量子化した表示用の強さ(1〜5)。"
            "分析できないときは0。API ではスコアと整合するようサーバーが設定する"
        ),
    )
    prediction_confidence_score: int = Field(
        0,
        ge=0,
        le=100,
        description=(
            "分析信頼度(100点満点・整数)。ML 成功・pred_proba gap・特徴量欠損率から算出。"
            "購入推奨度 (bet_recommendation_*) とは独立。見送り時も 0 以外になりうる"
        ),
    )
    prediction_confidence_stars: int = Field(
        0,
        ge=0,
        le=5,
        description="prediction_confidence_score を20点幅で量子化した表示用(0〜5)",
    )
    single_race_preset: SingleRacePresetKey | None = Field(
        default=None,
        description="単体レース最適化実行時の UI プリセット。long_horizon または未送信時は null",
    )
    single_race_applied_options: SingleRaceOptionPreset | None = Field(
        default=None,
        description="単体レース最適化時に実際に適用した制約値(上書きマージ後)。long_horizon 時は null",
    )
    session_mode: LegacySessionMode = Field(default="pro", description="旧 PLAY スナップショット互換 (常に pro)")
    play_session_id: str | None = Field(default=None, description="旧 PLAY スナップショット互換")
    pro_race_tactic: ProRaceTactic | None = Field(default=None, description="PRO 1 レース戦術プリセット (v3.0)")
    tactic_profile_version: TacticProfileVersion | None = Field(
        default=None,
        description="PRO 戦術 Delta 版 (v3 新規 / 旧 snapshot aggressive は v2 または null)",
    )
    play_race_stance: LegacyPlayRaceStance | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    prediction_source: PredictionSource | None = Field(
        default=None,
        description="予測トリガ (manual=手動 / auto=自動予測)。旧スナップショットは null",
    )
    entry_marks: dict[int, EntryMarkKind] | None = Field(
        default=None,
        description="出馬表「予想」列用の馬番→印種別。honmei=◎ / aite=○ / sankou=△。― の馬はキーを持たない",
    )
    mark_basis: MarkBasis | None = Field(
        default=None,
        description=(
            "entry_marks の導出根拠。新規予測は pre_budget_ev_win。旧スナップショットは budget_tickets または null"
        ),
    )
    entry_metrics_by_horse: dict[int, EntryHorseDevMetrics] | None = Field(
        default=None,
        description="全出走馬の Dev 出馬表メトリクス (予測時点固定)。Operator UI では非表示",
    )
    entry_snapshot: list[RaceEntry] | None = Field(
        default=None,
        description=(
            "予測パイプライン確定時点の出馬表行 (オッズ分前スナップショット適用後)。"
            "履歴再現用。旧スナップショットは null"
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _legacy_bet_recommendation_score(cls, data: object) -> object:
        if isinstance(data, dict):
            return _coerce_bet_recommendation_fields(cast(dict[str, object], data))
        return data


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


AdoptedPredictionSource = Literal["auto", "manual"]
PredictionSource = Literal["manual", "auto"]


class PredictionSnapshotListItem(BaseModel):
    """ディスク保存済み予測スナップショット一覧の1行."""

    prediction_version: str
    generated_at: str
    data_version: str
    snapshot_at: str
    decision: PredictionDecision
    strategy_mode: StrategyMode
    single_race_preset: SingleRacePresetKey | None = None
    session_mode: LegacySessionMode = Field(default="pro", description="旧 PLAY スナップショット互換 (常に pro)")
    pro_race_tactic: ProRaceTactic | None = Field(default=None, description="PRO 1 レース戦術プリセット")
    tactic_profile_version: TacticProfileVersion | None = Field(
        default=None,
        description="PRO 戦術 Delta 版 (v3 新規 / 旧 snapshot aggressive は v2 または null)",
    )
    play_race_stance: LegacyPlayRaceStance | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    purchase_status: LegacyPurchaseStatus | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    total_recommended_bet: int = Field(default=0, ge=0, description="推奨投資合計 (円)")
    ticket_count: int = Field(default=0, ge=0, description="推奨馬券点数 (BET 時 tickets のみ。NO_BET 時は 0)")
    bet_recommendation_stars: int = Field(
        default=0,
        ge=0,
        le=5,
        description="勝負度の星。参考買い目から算出した場合も含む",
    )
    prediction_confidence_stars: int = Field(
        default=0,
        ge=0,
        le=5,
        description="分析信頼度の星",
    )
    prediction_source: PredictionSource | None = Field(
        default=None,
        description="予測トリガ (manual=手動 / auto=自動予測)。旧スナップショットは null",
    )
    is_adopted: bool = Field(
        default=False,
        description="PRO のみ: 当該 run がレースの採用予測である",
    )
    evaluation_outcome: RaceEvaluationOutcome | None = Field(
        default=None,
        description="購入推奨 (BET) run の評価結果 (的中/外れ)。払戻未確定時は null",
    )


class ProAdoptedPredictionResponse(BaseModel):
    """PRO レースの採用予測メタデータ."""

    race_id: str
    prediction_version: str
    adopted_at: str
    source: AdoptedPredictionSource


class PutProAdoptedPredictionRequest(BaseModel):
    """PRO 採用予測の手動指定リクエスト."""

    prediction_version: str


class ClearProAdoptedPredictionResponse(BaseModel):
    """PRO 採用予測の手動解除レスポンス."""

    cleared: bool = Field(default=True, description="採用予測を解除した")


class RaceOperationalStatusItem(BaseModel):
    """レース一覧向けの運用ステータス (1 レース 1 行)."""

    race_id: str
    has_prediction: bool = Field(default=False, description="予測スナップショットが 1 件以上ある")
    snapshot_count: int = Field(default=0, ge=0, description="予測 run 件数")
    adopted_prediction_version: str | None = Field(
        default=None,
        description="PRO: 採用予測の prediction_version",
    )
    purchase_status: LegacyPurchaseStatus | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    purchase_prediction_version: str | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    evaluation_outcome: RaceEvaluationOutcome | None = Field(
        default=None,
        description="PRO 採用版の評価結果 (的中/外れ)",
    )


class PredictionSnapshotDeleteResponse(BaseModel):
    """予測履歴削除 API のレスポンス."""

    race_id: str
    deleted_count: int = Field(ge=0)
    deleted_versions: list[str] = Field(default_factory=list)


class LatestPredictionResponse(BaseModel):
    """直近予測の取得レスポンス."""

    race_id: str
    prediction_version: str
    generated_at: str
    data_version: str
    snapshot_at: str
    fallback_used: bool
    realtime_ml_diagnostics: RealtimeMlDiagnostics = Field(default_factory=RealtimeMlDiagnostics)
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
    bet_recommendation_score: int = Field(
        0,
        ge=0,
        le=100,
        description=(
            "レース単位のBET推奨の総合スコア(100点満点・整数)。"
            "Plackett-Luce 着順のモンテカルロに用いる勝率は、リアルタイムMLで候補を生成した場合は"
            "ML出力をレース内で正規化した周辺勝率、それ以外は出馬表オッズの逆数正規化である。"
            "同一レース内の結合構造に沿って合計損益の平均・標準偏差と"
            "少なくとも1枚的中確率を推定して正規化・重み付き合成する。"
            "単勝のみかつ馬番が互いに異なるときは的中確率を排他的和 min(1,sum p) で厳密化する。"
            "勝率が使えないときは券間独立近似にフォールバックする。"
            "表示用チケットがあれば算出する。分析できないときは0。"
            "フォールバック経由時は内部スケールを1段下げて控えめに補正する"
        ),
    )
    bet_recommendation_stars: int = Field(
        0,
        ge=0,
        le=5,
        description=(
            "bet_recommendation_score を20点幅で量子化した表示用の強さ(1〜5)。"
            "分析できないときは0。API ではスコアと整合するようサーバーが設定する"
        ),
    )
    prediction_confidence_score: int = Field(
        0,
        ge=0,
        le=100,
        description=(
            "分析信頼度(100点満点・整数)。ML 成功・pred_proba gap・特徴量欠損率から算出。"
            "購入推奨度 (bet_recommendation_*) とは独立。見送り時も 0 以外になりうる"
        ),
    )
    prediction_confidence_stars: int = Field(
        0,
        ge=0,
        le=5,
        description="prediction_confidence_score を20点幅で量子化した表示用(0〜5)",
    )
    single_race_preset: SingleRacePresetKey | None = Field(
        default=None,
        description="単体レース最適化実行時の UI プリセット。long_horizon または旧データ時は null",
    )
    single_race_applied_options: SingleRaceOptionPreset | None = Field(
        default=None,
        description="単体レース最適化時に実際に適用した制約値(上書きマージ後)。long_horizon 時は null",
    )
    session_mode: LegacySessionMode = Field(default="pro", description="旧 PLAY スナップショット互換 (常に pro)")
    play_session_id: str | None = Field(default=None, description="旧 PLAY スナップショット互換")
    pro_race_tactic: ProRaceTactic | None = Field(default=None, description="PRO 1 レース戦術プリセット (v3.0)")
    tactic_profile_version: TacticProfileVersion | None = Field(
        default=None,
        description="PRO 戦術 Delta 版 (v3 新規 / 旧 snapshot aggressive は v2 または null)",
    )
    play_race_stance: LegacyPlayRaceStance | None = Field(
        default=None,
        description="旧 PLAY スナップショット互換",
    )
    prediction_source: PredictionSource | None = Field(
        default=None,
        description="予測トリガ (manual=手動 / auto=自動予測)。旧スナップショットは null",
    )
    entry_marks: dict[int, EntryMarkKind] | None = Field(
        default=None,
        description="出馬表「予想」列用の馬番→印種別。honmei=◎ / aite=○ / sankou=△。― の馬はキーを持たない",
    )
    mark_basis: MarkBasis | None = Field(
        default=None,
        description=(
            "entry_marks の導出根拠。新規予測は pre_budget_ev_win。旧スナップショットは budget_tickets または null"
        ),
    )
    entry_metrics_by_horse: dict[int, EntryHorseDevMetrics] | None = Field(
        default=None,
        description="全出走馬の Dev 出馬表メトリクス (予測時点固定)。Operator UI では非表示",
    )
    entry_snapshot: list[RaceEntry] | None = Field(
        default=None,
        description=(
            "予測パイプライン確定時点の出馬表行 (オッズ分前スナップショット適用後)。"
            "履歴再現用。旧スナップショットは null"
        ),
    )
    dev_debug: PredictionDevDebug | None = Field(
        default=None,
        description="Dev UI 有効時のみ付与する内部数値 (§9.11.8 Dev-4)。通常クライアントには null",
    )

    @model_validator(mode="before")
    @classmethod
    def _legacy_bet_recommendation_score(cls, data: object) -> object:
        if isinstance(data, dict):
            return _coerce_bet_recommendation_fields(cast(dict[str, object], data))
        return data


def refresh_no_bet_display_labels(latest: LatestPredictionResponse) -> LatestPredictionResponse:
    """見送り理由コードから表示ラベル等を再生成する (保存済みスナップショットの文言更新用)."""
    updates: dict[str, object] = {}
    if latest.no_bet_reason_code is not None:
        updates["no_bet_reason_label"] = get_no_bet_reason_label(latest.no_bet_reason_code)
        updates["no_bet_next_action"] = get_no_bet_next_action(latest.no_bet_reason_code)
    if latest.no_bet_reason_code_by_bet_type:
        updates["no_bet_reason_label_by_bet_type"] = build_no_bet_reason_label_by_bet_type(
            latest.no_bet_reason_code_by_bet_type
        )
        updates["no_bet_next_action_by_bet_type"] = build_no_bet_next_action_by_bet_type(
            latest.no_bet_reason_code_by_bet_type
        )
        updates["no_bet_status_by_bet_type"] = build_no_bet_status_by_bet_type(latest.no_bet_reason_code_by_bet_type)
    if not updates:
        return latest
    return latest.model_copy(update=updates)
