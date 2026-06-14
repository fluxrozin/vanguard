"""Dev UI 向け API debug フィールド付与 (§9.11.8 Dev-4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.config import settings_api
from vanguard.models.dev_debug import (
    PortfolioBudgetDevDebug,
    PredictionDevDebug,
    PredictionTicketDevDebug,
)
from vanguard.models.dev_inspection import (
    BetRecommendationDecomposition,
    GateWaterfallItem,
    InferencePathStep,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
)
from vanguard.models.portfolio_mutation import PortfolioBudgetSnapshot
from vanguard.models.portfolio_no_bet_reason import PORTFOLIO_INTERNAL_TO_API
from vanguard.models.prediction import LatestPredictionResponse, PredictionTicket

if TYPE_CHECKING:
    from fastapi import Request

DEV_DEBUG_HEADER = "x-vanguard-dev-debug"

_API_TO_INTERNAL_GATE = {str(api): internal for internal, api in PORTFOLIO_INTERNAL_TO_API.items()}


@dataclass(frozen=True, slots=True)
class PrecomputedPredictionDevDebugParts:
    """build_prediction_dev_debug の重い監査結果 (二重計算防止用)."""

    data_quality: PredictionDataQualityDebug
    model_health: PredictionModelHealthDebug
    gate_waterfall: list[GateWaterfallItem]
    batch_sim_gates: list[GateWaterfallItem]
    inference_path: list[InferencePathStep]
    bet_rating_decomposition: BetRecommendationDecomposition | None


_DEV_PORTFOLIO_PARAM_KEYS: tuple[str, ...] = (
    "staking_mode",
    "kelly_fraction",
    "decision_score_threshold",
    "ev_threshold_win",
    "ev_threshold_show",
    "ev_threshold_wide",
    "ev_threshold_frame_quinella",
    "ev_threshold_quinella",
    "ev_threshold_exacta",
    "ev_threshold_trio",
    "ev_threshold_trifecta",
    "max_bet_per_race",
    "max_bet_per_day",
    "kelly_bankroll",
    "zone_filter_enabled",
    "kl_filter_enabled",
    "joint_distribution_mode",
)


def dev_debug_requested(request: Request) -> bool:
    """Dev debug フィールド付与条件: サーバー有効化 + クライアントヘッダー."""
    if not settings_api.dev_ui_enabled:
        return False
    return request.headers.get(DEV_DEBUG_HEADER) == "1"


def _bet_type_ev_threshold_raw(params: PortfolioParams) -> dict[str, float]:
    return {
        "win": params.ev_threshold_win,
        "show": params.ev_threshold_show,
        "wide": params.ev_threshold_wide,
        "frame_quinella": params.ev_threshold_frame_quinella,
        "quinella": params.ev_threshold_quinella,
        "exacta": params.ev_threshold_exacta,
        "trio": params.ev_threshold_trio,
        "trifecta": params.ev_threshold_trifecta,
    }


def _bet_type_ev_threshold_eri(params: PortfolioParams) -> dict[str, float]:
    raw = _bet_type_ev_threshold_raw(params)
    return {bet_type: value + 1.0 for bet_type, value in raw.items()}


def _ticket_dev_debug(
    ticket: PredictionTicket,
    *,
    eri_thresholds: dict[str, float],
) -> PredictionTicketDevDebug:
    bet_type = ticket.bet_type
    threshold = eri_thresholds.get(bet_type)
    eri = float(ticket.expected_return_index)
    return PredictionTicketDevDebug(
        bet_type=bet_type,
        horse_number=ticket.horse_number,
        horse_number_2=ticket.horse_number_2,
        horse_number_3=ticket.horse_number_3,
        confidence=float(ticket.confidence),
        expected_return_index=eri,
        recommended_bet_unit=int(ticket.recommended_bet_unit),
        ev_threshold_eri=threshold,
        meets_ev_threshold=(eri >= threshold) if threshold is not None else None,
    )


def _infer_gate_tokens(latest: LatestPredictionResponse) -> list[str]:
    tokens: list[str] = []
    if latest.no_bet_reason_code is not None:
        internal = _API_TO_INTERNAL_GATE.get(latest.no_bet_reason_code)
        if internal:
            tokens.append(internal)
    if latest.no_bet_reason_code_by_bet_type:
        for code in latest.no_bet_reason_code_by_bet_type.values():
            internal = _API_TO_INTERNAL_GATE.get(code)
            if internal and internal not in tokens:
                tokens.append(internal)
    return tokens


def build_prediction_dev_debug(
    latest: LatestPredictionResponse,
    *,
    params: PortfolioParams,
    portfolio_config_path: str | None,
    runtime_override_path: str | None,
    bet_size_scale_effective: float | None,
    precomputed: PrecomputedPredictionDevDebugParts | None = None,
) -> PredictionDevDebug:
    """予測レスポンス用 Dev debug を組み立てる."""
    from vanguard.services.dev_inspection_service import (
        build_gate_waterfall,
        build_inference_path,
        candidate_tickets_for_gate_preview,
        compute_bet_rating_decomposition,
        compute_data_quality,
        compute_model_health,
        preview_batch_sim_gates,
    )

    eri_thresholds = _bet_type_ev_threshold_eri(params)
    tickets = [_ticket_dev_debug(t, eri_thresholds=eri_thresholds) for t in latest.tickets]
    reference = [_ticket_dev_debug(t, eri_thresholds=eri_thresholds) for t in (latest.reference_tickets or [])]

    if precomputed is not None:
        data_quality = precomputed.data_quality
        model_health = precomputed.model_health
        gate_waterfall = precomputed.gate_waterfall
        batch_sim_gates = precomputed.batch_sim_gates
        inference_path = precomputed.inference_path
        bet_rating_decomposition = precomputed.bet_rating_decomposition
    else:
        data_quality = compute_data_quality(
            latest.race_id,
            missing_threshold=params.no_bet.skip_if_feature_missing_rate_gt,
        )
        model_health = compute_model_health(latest.race_id)
        win_probs: dict[int, float] | None = None
        if latest.entry_metrics_by_horse:
            win_probs = {
                int(hn): float(m.win_probability)
                for hn, m in latest.entry_metrics_by_horse.items()
                if m.win_probability is not None
            }
        gate_waterfall = build_gate_waterfall(
            latest,
            params,
            feature_missing_rate=data_quality.feature_missing_rate,
        )
        batch_sim_gates = preview_batch_sim_gates(
            latest.race_id,
            params=params,
            win_probs=win_probs,
            feature_missing_rate=data_quality.feature_missing_rate,
            candidate_tickets=candidate_tickets_for_gate_preview(latest),
        )
        inference_path = build_inference_path(latest, params=params)
        bet_rating_decomposition = compute_bet_rating_decomposition(latest)

    return PredictionDevDebug(
        decision_score_threshold=float(params.decision_score_threshold),
        ev_threshold_raw_by_bet_type=_bet_type_ev_threshold_raw(params),
        ev_threshold_eri_by_bet_type=eri_thresholds,
        staking_mode=params.staking_mode,
        kelly_fraction=float(params.kelly_fraction),
        bet_size_scale_effective=bet_size_scale_effective,
        gate_reason_tokens=_infer_gate_tokens(latest),
        portfolio_config_path=portfolio_config_path,
        runtime_override_path=runtime_override_path,
        ticket_debug=tickets,
        reference_ticket_debug=reference,
        entry_metrics_by_horse=dict(latest.entry_metrics_by_horse or {}),
        data_quality=data_quality,
        model_health=model_health,
        gate_waterfall=gate_waterfall,
        batch_sim_gates=batch_sim_gates,
        inference_path=inference_path,
        bet_rating_decomposition=bet_rating_decomposition,
    )


def attach_prediction_dev_debug(
    latest: LatestPredictionResponse,
    *,
    precomputed: PrecomputedPredictionDevDebugParts | None = None,
) -> LatestPredictionResponse:
    """LatestPredictionResponse に dev_debug を付与する (読取専用コピー)."""
    from vanguard.analysis.portfolio_toml import budget_profile_toml_path, resolve_runtime_path
    from vanguard.services.prediction_service import _load_portfolio_params

    params = _load_portfolio_params()
    override_path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    config_path = budget_profile_toml_path()
    bet_size_scale: float | None = None
    if override_path.is_file():
        from vanguard.analysis.portfolio_toml import load_runtime_override_dict

        override = load_runtime_override_dict(override_path)
        raw_scale = override.get("bet_size_scale")
        if isinstance(raw_scale, int | float):
            bet_size_scale = float(raw_scale)

    debug = build_prediction_dev_debug(
        latest,
        params=params,
        portfolio_config_path=str(config_path) if config_path.is_file() else None,
        runtime_override_path=str(override_path) if override_path.is_file() else None,
        bet_size_scale_effective=bet_size_scale,
        precomputed=precomputed,
    )
    return latest.model_copy(update={"dev_debug": debug})


def build_portfolio_budget_dev_debug() -> PortfolioBudgetDevDebug:
    """予算 GET 用 Dev debug を組み立てる."""
    from vanguard.analysis.portfolio_toml import (
        load_effective_budget_dict,
        load_runtime_override_dict,
        resolve_runtime_path,
    )
    from vanguard.services.prediction_service import _load_portfolio_params

    override_path = resolve_runtime_path(settings_api.portfolio_runtime_override_path)
    profile_raw = load_effective_budget_dict(override_path=override_path)
    override_raw = load_runtime_override_dict(override_path) if override_path.is_file() else {}
    params = _load_portfolio_params()
    params_dump = params.model_dump()
    snapshot = {key: params_dump[key] for key in _DEV_PORTFOLIO_PARAM_KEYS if key in params_dump}
    return PortfolioBudgetDevDebug(
        budget_profile_raw=dict(profile_raw),
        runtime_override_raw=dict(override_raw),
        portfolio_params_snapshot=snapshot,
    )


def attach_portfolio_budget_dev_debug(snapshot: PortfolioBudgetSnapshot) -> PortfolioBudgetSnapshot:
    """PortfolioBudgetSnapshot に dev_debug を付与する."""
    return snapshot.model_copy(update={"dev_debug": build_portfolio_budget_dev_debug()})
