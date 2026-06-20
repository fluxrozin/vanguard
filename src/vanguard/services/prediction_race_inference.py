"""レース推論キャッシュの構築・per-user 執行 — prediction_service から分離."""

from __future__ import annotations

from pathlib import Path

import structlog

from vanguard.app_db.inference_cache import get_race_inference_cache, upsert_race_inference_cache
from vanguard.app_db.user_daily_spend import get_user_daily_spent_jpy
from vanguard.exceptions import DbConnectionError
from vanguard.models.prediction import (
    NoBetReasonCode,
    PredictionResultPayload,
    PredictionSource,
    PredictionTicket,
    PredictRaceRequest,
    ProRaceTactic,
    RealtimeMlDiagnostics,
    SingleRacePresetKey,
    StrategyMode,
    get_no_bet_next_action,
    get_no_bet_reason_label,
    is_realtime_ml_inference_success,
    normalize_realtime_ml_diagnostics,
)
from vanguard.models.race import RaceDetail
from vanguard.models.race_inference_cache import RaceInferenceCache
from vanguard.services import prediction_service as ps
from vanguard.services.feature_quality import compute_race_feature_missing_rate
from vanguard.services.odds_observation import odds_observations_equal
from vanguard.services.tactic_profile import is_pro_tactic_profile_key
from vanguard.services.user_budget_service import UserBudgetProfile, overlay_user_budget_on_params

logger = structlog.get_logger()


def _feature_missing_rate_for_ml_diagnostics(
    race_id: str,
    realtime_ml_diagnostics: RealtimeMlDiagnostics,
) -> float | None:
    """ML 成功時のみリアルタイム特徴量欠損率を再計算する."""
    if realtime_ml_diagnostics.attempted and is_realtime_ml_inference_success(realtime_ml_diagnostics):
        return compute_race_feature_missing_rate(race_id)
    return None


def _refresh_cache_base_params(cache: RaceInferenceCache) -> RaceInferenceCache:
    """DB 推論キャッシュの base_params を現行 TOML に同期する.

    候補生成時点の params が DB に残り、TOML 更新後も skip_maiden 等のゲートフラグが
    古いまま執行層に渡る問題を防ぐ。
    """
    return cache.model_copy(update={"base_params": ps._load_portfolio_params()})


def build_race_inference_cache(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    allow_fallback: bool,
) -> RaceInferenceCache:
    """ML/候補生成までを実行し推論キャッシュを返す (執行・Kelly は含めない)."""
    detail, computed_minutes_before, applied_minutes_before, odds_observations = ps._apply_runtime_snapshot_odds(detail)
    entry_snapshot = ps.capture_entry_snapshot(detail)
    params = ps._load_portfolio_params()
    fallback_used = False
    show_wide_enabled = ps._is_show_wide_enabled_for_race(race_id=detail.race_id)
    grade_special_target = ps._is_grade_special_target_for_race(detail=detail, params=params)
    limited_release_mode = ps._is_limited_release_mode()
    ui_prediction_mode = ps._resolve_ui_prediction_mode()
    runtime_correction_profile = ps._runtime_minute_correction_profile()
    runtime_odds_factor, runtime_slippage_rate, runtime_minute_bucket = ps._resolve_runtime_adjustments(
        applied_minutes_before=applied_minutes_before,
        base_slippage_rate=params.odds_slippage_rate,
        profile=runtime_correction_profile,
    )
    ev_thresholds = ps._ev_threshold_eri(params)

    if limited_release_mode:
        max_tickets_override: dict | None = ps._limited_release_max_tickets_by_type()
        budget_override: int | None = min(ps._limited_release_total_budget(), ps._limited_release_per_race_budget())
    else:
        max_tickets_override = None
        budget_override = None

    candidate_tickets, source_path, bet_rating_win_probs, fallback_used, realtime_ml_diagnostics = (
        ps._resolve_primary_candidate_tickets_for_payload(
            detail=detail,
            ui_prediction_mode=ui_prediction_mode,
            params=params,
            runtime_odds_factor=runtime_odds_factor,
            runtime_slippage_rate=runtime_slippage_rate,
            runtime_minute_bucket=runtime_minute_bucket,
            runtime_correction_profile=runtime_correction_profile,
            fallback_used=fallback_used,
            odds_observations=odds_observations,
        )
    )
    candidate_tickets = ps._apply_liquidity_hard_cap(candidates=candidate_tickets, params=params)
    circuit_open, fallback_telemetry = ps._register_fallback_event(fallback_used=fallback_used)
    feature_missing_rate = _feature_missing_rate_for_ml_diagnostics(
        detail.race_id,
        realtime_ml_diagnostics,
    )
    realtime_ml_diagnostics = normalize_realtime_ml_diagnostics(realtime_ml_diagnostics)

    return RaceInferenceCache(
        race_id=detail.race_id,
        race_date=detail.race_date,
        data_version=data_version,
        snapshot_at=snapshot_at,
        detail=detail,
        entry_snapshot=entry_snapshot,
        odds_observations=odds_observations,
        candidate_tickets=candidate_tickets,
        source_path=str(source_path) if source_path is not None else None,
        bet_rating_win_probs=bet_rating_win_probs,
        feature_missing_rate=feature_missing_rate,
        fallback_used=fallback_used,
        realtime_ml_diagnostics=realtime_ml_diagnostics,
        computed_minutes_before=computed_minutes_before,
        applied_minutes_before=applied_minutes_before,
        base_params=params,
        show_wide_enabled=show_wide_enabled,
        grade_special_target=grade_special_target,
        limited_release_mode=limited_release_mode,
        ev_thresholds=ev_thresholds,
        runtime_odds_factor=runtime_odds_factor,
        runtime_slippage_rate=runtime_slippage_rate,
        runtime_minute_bucket=runtime_minute_bucket,
        runtime_correction_profile=runtime_correction_profile,
        budget_override=budget_override,
        max_tickets_override=max_tickets_override,
        circuit_open=circuit_open,
        circuit_no_bet_reason_code="FALLBACK_CIRCUIT_OPEN" if circuit_open else None,
        circuit_no_bet_reason=(
            (
                "フォールバック異常が閾値を超過したため自動停止"
                f"(window={fallback_telemetry['window']},"
                f"fallbacks={fallback_telemetry['recent_fallback_count']},"
                f"consecutive={fallback_telemetry['consecutive_fallback_count']})"
            )
            if circuit_open
            else None
        ),
        allow_fallback_at_build=allow_fallback,
    )


def _rehydrate_inference_cache_for_run(
    cache: RaceInferenceCache,
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
) -> RaceInferenceCache:
    """ML 候補は再利用し、発走前分数・オッズ・run メタは今回の予測実行時点で更新する."""
    (
        updated_detail,
        computed_minutes_before,
        applied_minutes_before,
        odds_observations,
    ) = ps._apply_runtime_snapshot_odds(detail)
    runtime_correction_profile = ps._runtime_minute_correction_profile()
    runtime_odds_factor, runtime_slippage_rate, runtime_minute_bucket = ps._resolve_runtime_adjustments(
        applied_minutes_before=applied_minutes_before,
        base_slippage_rate=cache.base_params.odds_slippage_rate,
        profile=runtime_correction_profile,
    )
    updates: dict[str, object] = {
        "detail": updated_detail,
        "entry_snapshot": ps.capture_entry_snapshot(updated_detail),
        "odds_observations": odds_observations,
        "computed_minutes_before": computed_minutes_before,
        "applied_minutes_before": applied_minutes_before,
        "data_version": data_version,
        "snapshot_at": snapshot_at,
        "runtime_odds_factor": runtime_odds_factor,
        "runtime_slippage_rate": runtime_slippage_rate,
        "runtime_minute_bucket": runtime_minute_bucket,
        "runtime_correction_profile": runtime_correction_profile,
    }
    if not odds_observations_equal(cache.odds_observations, odds_observations):
        ui_prediction_mode = ps._resolve_ui_prediction_mode()
        candidate_tickets, source_path, bet_rating_win_probs, fallback_used, realtime_ml_diagnostics = (
            ps._resolve_primary_candidate_tickets_for_payload(
                detail=updated_detail,
                ui_prediction_mode=ui_prediction_mode,
                params=cache.base_params,
                runtime_odds_factor=runtime_odds_factor,
                runtime_slippage_rate=runtime_slippage_rate,
                runtime_minute_bucket=runtime_minute_bucket,
                runtime_correction_profile=runtime_correction_profile,
                fallback_used=cache.fallback_used,
                odds_observations=odds_observations,
            )
        )
        candidate_tickets = ps._apply_liquidity_hard_cap(candidates=candidate_tickets, params=cache.base_params)
        updates.update(
            {
                "candidate_tickets": candidate_tickets,
                "source_path": str(source_path) if source_path is not None else None,
                "bet_rating_win_probs": bet_rating_win_probs,
                "fallback_used": fallback_used,
                "realtime_ml_diagnostics": realtime_ml_diagnostics,
            }
        )
        logger.info(
            "推論キャッシュ再水和: 観測オッズ変更のため候補チケットを再生成",
            race_id=cache.race_id,
            n_candidates=len(candidate_tickets),
        )

    merged_diag = updates.get("realtime_ml_diagnostics", cache.realtime_ml_diagnostics)
    if isinstance(merged_diag, RealtimeMlDiagnostics):
        refreshed_rate = _feature_missing_rate_for_ml_diagnostics(cache.race_id, merged_diag)
        if refreshed_rate is not None:
            updates["feature_missing_rate"] = refreshed_rate
        elif not (merged_diag.attempted and is_realtime_ml_inference_success(merged_diag)):
            updates["feature_missing_rate"] = None

    return cache.model_copy(update=updates)


def ensure_race_inference_cache(
    *,
    detail: RaceDetail,
    data_version: str,
    snapshot_at: str,
    allow_fallback: bool,
) -> RaceInferenceCache:
    """DB キャッシュを参照し、なければ構築して永続化する."""
    if detail.race_date is not None:
        cached = get_race_inference_cache(race_id=detail.race_id, race_date=detail.race_date)
        if cached is not None:
            logger.info(
                "推論キャッシュ hit",
                race_id=detail.race_id,
                race_date=str(detail.race_date),
            )
            return _rehydrate_inference_cache_for_run(
                _refresh_cache_base_params(cached),
                detail=detail,
                data_version=data_version,
                snapshot_at=snapshot_at,
            )

    built = build_race_inference_cache(
        detail=detail,
        data_version=data_version,
        snapshot_at=snapshot_at,
        allow_fallback=allow_fallback,
    )
    if detail.race_date is not None:
        try:
            upsert_race_inference_cache(cache=built, data_version=data_version)
        except DbConnectionError:
            logger.warning(
                "推論キャッシュの永続化をスキップ (app-db 未接続)",
                race_id=detail.race_id,
                race_date=str(detail.race_date),
            )
    return built


def _apply_user_daily_budget_limit(
    *,
    race_date,
    tickets: list[PredictionTicket],
    max_bet_per_day_jpy: int,
    daily_spent_jpy: int,
) -> list[PredictionTicket]:
    """残日次予算内に収まるようチケットを切り詰める."""
    if race_date is None:
        return tickets
    remaining = max(max_bet_per_day_jpy - daily_spent_jpy, 0)
    if remaining <= 0:
        return []
    accepted: list[PredictionTicket] = []
    spending = 0
    for ticket in tickets:
        if spending + ticket.recommended_bet_unit > remaining:
            continue
        accepted.append(ticket)
        spending += ticket.recommended_bet_unit
    return accepted


def apply_execution_for_user(
    *,
    cache: RaceInferenceCache,
    user_budget: UserBudgetProfile,
    daily_spent_jpy: int,
    allow_fallback: bool,
    strategy_mode: StrategyMode = "long_horizon",
    single_race_overrides: PredictRaceRequest.SingleRaceOverrides | None = None,
    single_race_preset: SingleRacePresetKey | None = None,
    session_mode: str = "pro",
    play_session_id: str | None = None,
    pro_race_tactic: ProRaceTactic | None = None,
    prediction_source: PredictionSource = "manual",
) -> PredictionResultPayload:
    """推論キャッシュと per-user 予算から執行結果を組み立てる."""
    del session_mode, play_session_id
    from vanguard.services.preset_trial_runtime import is_trial_preset_key

    if is_pro_tactic_profile_key(pro_race_tactic) or is_trial_preset_key(pro_race_tactic):
        strategy_mode = "single_race_opt"
        if single_race_preset is None and pro_race_tactic is not None:
            single_race_preset = pro_race_tactic
    detail = cache.detail
    single_race_preset_for_response: SingleRacePresetKey | None = (
        single_race_preset if strategy_mode == "single_race_opt" else None
    )
    params = overlay_user_budget_on_params(params=ps._load_portfolio_params(), budget=user_budget)
    if strategy_mode == "single_race_opt" and ps._uses_v2_simple_budget():
        from vanguard.services.preset_trial_runtime import is_trial_preset_key, resolve_trial_preset_portfolio_params

        if is_trial_preset_key(pro_race_tactic) and pro_race_tactic is not None:
            params = resolve_trial_preset_portfolio_params(params, pro_race_tactic)
        elif pro_race_tactic is None:
            from vanguard.services.tactic_profile import resolve_standard_pro_race_params

            params = resolve_standard_pro_race_params(params)
        else:
            params = ps._apply_pro_race_tactic_preset(params=params, pro_race_tactic=pro_race_tactic)
    if strategy_mode == "single_race_opt":
        params = ps._apply_single_race_overrides(params=params, overrides=single_race_overrides)
    single_race_applied_options = (
        ps._single_race_applied_options_from_params(params=params) if strategy_mode == "single_race_opt" else None
    )
    objective_name = ps._resolve_objective_name(strategy_mode=strategy_mode)
    grade_special_target = cache.grade_special_target
    if ps._uses_v2_simple_budget():
        grade_special_target = False

    budget_per_race, budget_per_day = ps._effective_budget_limits(
        params=params,
        limited_release_mode=cache.limited_release_mode,
    )
    remaining_daily = max(user_budget.max_bet_per_day_jpy - daily_spent_jpy, 0)
    budget_per_day = min(budget_per_day, remaining_daily) if remaining_daily >= 0 else budget_per_day

    pro_race_ceiling = (
        max(params.max_bet_per_race, 0) if ps._uses_v2_simple_budget() and pro_race_tactic is not None else None
    )
    budget_per_race = ps._resolve_live_race_budget_cap(
        params=params,
        strategy_mode=strategy_mode,
        grade_special_target=grade_special_target,
        budget_override=cache.budget_override,
        single_race_budget_override=None,
        pro_race_ceiling=pro_race_ceiling,
    )

    def _finalize(payload: PredictionResultPayload) -> PredictionResultPayload:
        with_snapshot = payload.model_copy(update={"entry_snapshot": cache.entry_snapshot})
        with_source = with_snapshot.model_copy(update={"prediction_source": prediction_source})
        return ps._attach_session_metadata(
            with_source,
            pro_race_tactic=pro_race_tactic,
        )

    if cache.circuit_open:
        reason_code = cast_no_bet_code(cache.circuit_no_bet_reason_code)
        return _finalize(
            ps._build_no_bet_payload(
                detail=detail,
                data_version=cache.data_version,
                snapshot_at=cache.snapshot_at,
                fallback_used=cache.fallback_used,
                realtime_ml_diagnostics=cache.realtime_ml_diagnostics,
                computed_minutes_before=cache.computed_minutes_before,
                applied_minutes_before=cache.applied_minutes_before,
                reason_code=reason_code,
                reason=cache.circuit_no_bet_reason or "フォールバック異常により見送り",
                budget_per_race=budget_per_race,
                budget_per_day=budget_per_day,
                strategy_mode=strategy_mode,
                single_race_preset=single_race_preset_for_response,
                single_race_applied_options=single_race_applied_options,
            )
        )

    source_path = Path(cache.source_path) if cache.source_path else None

    if cache.candidate_tickets:
        payload = ps._build_prediction_payload_from_resolved_candidates(
            detail=detail,
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            fallback_used=cache.fallback_used,
            realtime_ml_diagnostics=cache.realtime_ml_diagnostics,
            computed_minutes_before=cache.computed_minutes_before,
            applied_minutes_before=cache.applied_minutes_before,
            candidate_tickets=cache.candidate_tickets,
            source_path=source_path,
            bet_rating_win_probs=cache.bet_rating_win_probs,
            params=params,
            strategy_mode=strategy_mode,
            single_race_preset_for_response=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
            objective_name=objective_name,
            show_wide_enabled=cache.show_wide_enabled,
            grade_special_target=grade_special_target,
            ev_thresholds=cache.ev_thresholds,
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            budget_override=cache.budget_override,
            max_tickets_override=cache.max_tickets_override,
            runtime_odds_factor=cache.runtime_odds_factor,
            runtime_slippage_rate=cache.runtime_slippage_rate,
            runtime_minute_bucket=cache.runtime_minute_bucket,
            runtime_correction_profile=cache.runtime_correction_profile,
            pro_race_tactic=pro_race_tactic,
            feature_missing_rate=cache.feature_missing_rate,
        )
    else:
        payload = ps._build_prediction_payload_odds_approximation_fallback(
            detail=detail,
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            allow_fallback=allow_fallback,
            fallback_used=cache.fallback_used,
            realtime_ml_diagnostics=cache.realtime_ml_diagnostics,
            computed_minutes_before=cache.computed_minutes_before,
            applied_minutes_before=cache.applied_minutes_before,
            params=params,
            strategy_mode=strategy_mode,
            single_race_preset_for_response=single_race_preset_for_response,
            single_race_applied_options=single_race_applied_options,
            objective_name=objective_name,
            show_wide_enabled=cache.show_wide_enabled,
            grade_special_target=grade_special_target,
            limited_release_mode=cache.limited_release_mode,
            ev_thresholds=cache.ev_thresholds,
            budget_per_race=budget_per_race,
            budget_per_day=budget_per_day,
            budget_override=cache.budget_override,
            max_tickets_override=cache.max_tickets_override,
            runtime_odds_factor=cache.runtime_odds_factor,
            runtime_slippage_rate=cache.runtime_slippage_rate,
            runtime_minute_bucket=cache.runtime_minute_bucket,
            runtime_correction_profile=cache.runtime_correction_profile,
            pro_race_tactic=pro_race_tactic,
        )

    if payload.decision == "BET" and payload.tickets:
        trimmed = _apply_user_daily_budget_limit(
            race_date=detail.race_date,
            tickets=payload.tickets,
            max_bet_per_day_jpy=user_budget.max_bet_per_day_jpy,
            daily_spent_jpy=daily_spent_jpy,
        )
        if not trimmed:
            payload = payload.model_copy(
                update={
                    "decision": "NO_BET",
                    "tickets": [],
                    "no_bet_reason_code": "DAILY_BUDGET_LIMIT",
                    "no_bet_reason_label": get_no_bet_reason_label("DAILY_BUDGET_LIMIT"),
                    "no_bet_next_action": get_no_bet_next_action("DAILY_BUDGET_LIMIT"),
                    "strategy_summary": payload.strategy_summary.model_copy(
                        update={"n_tickets": 0, "total_recommended_bet": 0},
                    ),
                },
            )
        elif trimmed != payload.tickets:
            total_bet = sum(t.recommended_bet_unit for t in trimmed)
            payload = payload.model_copy(
                update={
                    "tickets": trimmed,
                    "strategy_summary": payload.strategy_summary.model_copy(
                        update={"n_tickets": len(trimmed), "total_recommended_bet": total_bet},
                    ),
                },
            )

    return _finalize(payload)


def cast_no_bet_code(code: str | None) -> NoBetReasonCode:
    """キャッシュ上の NO_BET コードを検証する."""
    if code == "FALLBACK_CIRCUIT_OPEN":
        return "FALLBACK_CIRCUIT_OPEN"
    return "EV_BELOW_THRESHOLD"


def resolve_daily_spent_jpy(*, user_id: str, race_date) -> int:
    """ユーザー日次消費を取得する (race_date なしは 0)."""
    if race_date is None:
        return 0
    return get_user_daily_spent_jpy(user_id=user_id, race_date=race_date)
