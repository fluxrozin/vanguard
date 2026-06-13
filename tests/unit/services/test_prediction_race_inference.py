"""推論キャッシュ分割・per-user 執行の単体テスト."""

from __future__ import annotations

import datetime

from pytest_mock import MockerFixture

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.odds_observation import OddsObservation
from vanguard.models.prediction import (
    PredictionResultPayload,
    PredictionStrategySummary,
    PredictionTicket,
    RealtimeMlDiagnostics,
)
from vanguard.models.race import RaceDetail, RaceEntry
from vanguard.models.race_inference_cache import RaceInferenceCache
from vanguard.services.prediction_race_inference import (
    _rehydrate_inference_cache_for_run,
    apply_execution_for_user,
    build_race_inference_cache,
    ensure_race_inference_cache,
)
from vanguard.services.user_budget_service import UserBudgetProfile, overlay_user_budget_on_params


def _minimal_race_detail(*, race_id: str = "202605290101") -> RaceDetail:
    return RaceDetail(
        race_id=race_id,
        race_name="テスト",
        race_number=1,
        race_date=datetime.date(2026, 5, 29),
        course_name="東京",
        track_type="芝",
        distance=1600,
        track_condition="良",
        weather="晴",
        starter_count=1,
        entries=[
            RaceEntry(
                bracket_number=1,
                horse_number=1,
                horse_name="馬A",
                sex="牡",
                age=4,
                jockey_name="騎手A",
                trainer_name="調教師A",
                impost_weight=57.0,
                odds=3.5,
                popularity=1,
            ),
        ],
    )


def _sample_cache(*, detail: RaceDetail | None = None) -> RaceInferenceCache:
    detail = detail or _minimal_race_detail()
    params = PortfolioParams(kelly_bankroll=100_000, max_bet_per_race=5000, max_bet_per_day=180_000)
    ticket = PredictionTicket(
        race_id=detail.race_id,
        horse_number=1,
        horse_name="馬A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.05,
        recommended_bet_unit=1000,
        reason="test",
    )
    return RaceInferenceCache(
        race_id=detail.race_id,
        race_date=detail.race_date,
        data_version="dv1",
        snapshot_at="2026-05-29T00:00:00Z",
        detail=detail,
        entry_snapshot=[],
        candidate_tickets=[ticket],
        base_params=params,
        ev_thresholds={"win": 1.0},
    )


def test_overlay_user_budget_changes_kelly() -> None:
    """per-user 予算 overlay が kelly_bankroll を上書きすること."""
    params = PortfolioParams(kelly_bankroll=100_000)
    budget = UserBudgetProfile(
        kelly_bankroll_jpy=500_000,
        max_bet_per_race_jpy=10_000,
        max_bet_per_day_jpy=200_000,
    )
    merged = overlay_user_budget_on_params(params=params, budget=budget)
    assert merged.kelly_bankroll == 500_000
    assert merged.max_bet_per_race == 10_000
    assert merged.max_bet_per_day == 200_000


def test_apply_execution_for_user_uses_user_budget(mocker: MockerFixture) -> None:
    """同一キャッシュでも user 予算が exec 引数に反映されること."""
    cache = _sample_cache()
    captured: dict[str, PortfolioParams] = {}

    def _fake_from_candidates(*, params: PortfolioParams, **kwargs: object) -> PredictionResultPayload:
        captured["params"] = params
        return PredictionResultPayload(
            race_id=cache.race_id,
            prediction_version="pred_test01",
            generated_at="2026-05-29T00:00:00Z",
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            fallback_used=False,
            decision="BET",
            tickets=cache.candidate_tickets,
            strategy_summary=PredictionStrategySummary(
                strategy_name="test",
                n_tickets=1,
                total_recommended_bet=1000,
                budget_per_race=5000,
                budget_per_day=180_000,
                caution_message="test",
            ),
        )

    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._build_prediction_payload_from_resolved_candidates",
        side_effect=_fake_from_candidates,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._attach_session_metadata",
        side_effect=lambda payload, **kwargs: payload,
    )

    budget_low = UserBudgetProfile(100_000, 5000, 180_000)
    budget_high = UserBudgetProfile(900_000, 5000, 180_000)

    apply_execution_for_user(
        cache=cache,
        user_budget=budget_low,
        daily_spent_jpy=0,
        allow_fallback=True,
    )
    low_kelly = captured["params"].kelly_bankroll

    apply_execution_for_user(
        cache=cache,
        user_budget=budget_high,
        daily_spent_jpy=0,
        allow_fallback=True,
    )
    high_kelly = captured["params"].kelly_bankroll

    assert low_kelly == 100_000
    assert high_kelly == 900_000


def test_apply_execution_for_user_recomputes_tactic_budget_per_user(mocker: MockerFixture) -> None:
    """同一戦術・異なる max_bet_per_race で B_disp が per-user に再計算されること."""
    cache = _sample_cache()
    captured: list[PortfolioParams] = []

    def _fake_from_candidates(*, params: PortfolioParams, **kwargs: object) -> PredictionResultPayload:
        captured.append(params)
        return PredictionResultPayload(
            race_id=cache.race_id,
            prediction_version="pred_test01",
            generated_at="2026-05-29T00:00:00Z",
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            fallback_used=False,
            decision="BET",
            tickets=cache.candidate_tickets,
            strategy_summary=PredictionStrategySummary(
                strategy_name="test",
                n_tickets=1,
                total_recommended_bet=1000,
                budget_per_race=params.single_race_max_bet_per_race,
                budget_per_day=180_000,
                caution_message="test",
            ),
        )

    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._build_prediction_payload_from_resolved_candidates",
        side_effect=_fake_from_candidates,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._attach_session_metadata",
        side_effect=lambda payload, **kwargs: payload,
    )

    apply_execution_for_user(
        cache=cache,
        user_budget=UserBudgetProfile(100_000, 2400, 180_000),
        daily_spent_jpy=0,
        allow_fallback=True,
        strategy_mode="single_race_opt",
        session_mode="pro",
        pro_race_tactic="diversify",
    )
    apply_execution_for_user(
        cache=cache,
        user_budget=UserBudgetProfile(100_000, 5000, 180_000),
        daily_spent_jpy=0,
        allow_fallback=True,
        strategy_mode="single_race_opt",
        session_mode="pro",
        pro_race_tactic="diversify",
    )
    assert captured[0].single_race_max_bet_per_race == 2400
    assert captured[1].single_race_max_bet_per_race == 5000


def test_apply_execution_for_user_coerces_single_race_opt_for_pro_tactic(mocker: MockerFixture) -> None:
    """pro_race_tactic 指定時は strategy_mode=single_race_opt に矯正されること."""
    cache = _sample_cache()
    captured: dict[str, str] = {}

    def _fake_from_candidates(*, strategy_mode: str, **kwargs: object) -> PredictionResultPayload:
        captured["strategy_mode"] = strategy_mode
        return PredictionResultPayload(
            race_id=cache.race_id,
            prediction_version="pred_test01",
            generated_at="2026-05-29T00:00:00Z",
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            fallback_used=False,
            decision="NO_BET",
            tickets=[],
            strategy_summary=PredictionStrategySummary(
                strategy_name="test",
                n_tickets=0,
                total_recommended_bet=0,
                budget_per_race=5000,
                budget_per_day=180_000,
                caution_message="test",
            ),
        )

    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._build_prediction_payload_from_resolved_candidates",
        side_effect=_fake_from_candidates,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._attach_session_metadata",
        side_effect=lambda payload, **kwargs: payload,
    )

    apply_execution_for_user(
        cache=cache,
        user_budget=UserBudgetProfile(100_000, 5000, 180_000),
        daily_spent_jpy=0,
        allow_fallback=True,
        strategy_mode="long_horizon",
        session_mode="pro",
        pro_race_tactic="gamble",
    )
    assert captured["strategy_mode"] == "single_race_opt"


def test_ensure_race_inference_cache_db_hit(mocker: MockerFixture) -> None:
    """DB にキャッシュがある場合 build をスキップし run 時点の分数を再計算すること."""
    detail = _minimal_race_detail()
    cached = _sample_cache(detail=detail)
    cached = cached.model_copy(update={"computed_minutes_before": 60, "applied_minutes_before": 60})
    build_mock = mocker.patch(
        "vanguard.services.prediction_race_inference.build_race_inference_cache",
        return_value=cached,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.get_race_inference_cache",
        return_value=cached,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._load_portfolio_params",
        return_value=cached.base_params,
    )
    rehydrated = cached.model_copy(
        update={
            "computed_minutes_before": 45,
            "applied_minutes_before": 45,
            "data_version": "dv2",
            "snapshot_at": "2026-05-29T01:00:00Z",
        }
    )
    rehydrate_mock = mocker.patch(
        "vanguard.services.prediction_race_inference._rehydrate_inference_cache_for_run",
        return_value=rehydrated,
    )

    result = ensure_race_inference_cache(
        detail=detail,
        data_version="dv2",
        snapshot_at="2026-05-29T01:00:00Z",
        allow_fallback=True,
    )

    assert result.computed_minutes_before == 45
    assert result.data_version == "dv2"
    build_mock.assert_not_called()
    rehydrate_mock.assert_called_once_with(
        cached,
        detail=detail,
        data_version="dv2",
        snapshot_at="2026-05-29T01:00:00Z",
    )


def test_rehydrate_inference_cache_for_run_rebuilds_candidates_when_observations_change(
    mocker: MockerFixture,
) -> None:
    """観測オッズが変わったとき候補チケットを再生成すること."""
    detail = _minimal_race_detail()
    cached = _sample_cache(detail=detail).model_copy(
        update={
            "odds_observations": [
                OddsObservation(
                    horse_number=1,
                    odds_value=3.0,
                    minutes_before_start=30,
                    source="history",
                ),
            ],
        },
    )
    new_observations = [
        OddsObservation(
            horse_number=1,
            odds_value=4.0,
            minutes_before_start=25,
            source="history",
        ),
    ]
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_runtime_snapshot_odds",
        return_value=(detail, 42, 25, new_observations),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps.capture_entry_snapshot",
        return_value=[detail.entries[0]],
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._runtime_minute_correction_profile",
        return_value="balanced",
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_runtime_adjustments",
        return_value=(1.0, 0.01, "t30"),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_ui_prediction_mode",
        return_value="realtime_first",
    )
    resolve_mock = mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_primary_candidate_tickets_for_payload",
        return_value=([], None, None, False, RealtimeMlDiagnostics()),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_liquidity_hard_cap",
        side_effect=lambda *, candidates, params: candidates,
    )

    result = _rehydrate_inference_cache_for_run(
        cached,
        detail=detail,
        data_version="dv_new",
        snapshot_at="2026-05-29T02:00:00Z",
    )

    resolve_mock.assert_called_once()
    assert result.odds_observations == new_observations
    assert result.applied_minutes_before == 25


def test_rehydrate_inference_cache_for_run_updates_runtime_fields(mocker: MockerFixture) -> None:
    """キャッシュ hit 時の再計算で発走前分数と run メタが今回値に更新されること."""
    detail = _minimal_race_detail()
    cached = _sample_cache(detail=detail)
    updated_detail = detail.model_copy(update={"race_name": "更新後"})
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_runtime_snapshot_odds",
        return_value=(updated_detail, 42, 40, []),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps.capture_entry_snapshot",
        return_value=[detail.entries[0]],
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._runtime_minute_correction_profile",
        return_value="balanced",
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_runtime_adjustments",
        return_value=(1.0, 0.01, "t30"),
    )

    result = _rehydrate_inference_cache_for_run(
        cached,
        detail=detail,
        data_version="dv_new",
        snapshot_at="2026-05-29T02:00:00Z",
    )

    assert result.computed_minutes_before == 42
    assert result.applied_minutes_before == 40
    assert result.data_version == "dv_new"
    assert result.snapshot_at == "2026-05-29T02:00:00Z"
    assert result.detail.race_name == "更新後"
    assert result.runtime_minute_bucket == "t30"


def test_rehydrate_inference_cache_refreshes_feature_missing_rate(mocker: MockerFixture) -> None:
    """キャッシュ hit 時も feature_missing_rate を再計算すること."""
    detail = _minimal_race_detail()
    cached = _sample_cache(detail=detail).model_copy(
        update={
            "feature_missing_rate": 0.50,
            "realtime_ml_diagnostics": RealtimeMlDiagnostics(attempted=True, success=True),
        },
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_runtime_snapshot_odds",
        return_value=(detail, 42, 40, cached.odds_observations),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps.capture_entry_snapshot",
        return_value=[detail.entries[0]],
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._runtime_minute_correction_profile",
        return_value="balanced",
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_runtime_adjustments",
        return_value=(1.0, 0.01, "t30"),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.compute_race_feature_missing_rate",
        return_value=0.136,
    )

    result = _rehydrate_inference_cache_for_run(
        cached,
        detail=detail,
        data_version="dv_new",
        snapshot_at="2026-05-29T02:00:00Z",
    )

    assert result.feature_missing_rate == 0.136


def test_ensure_race_inference_cache_build_on_miss(mocker: MockerFixture) -> None:
    """DB miss 時に build + upsert すること."""
    detail = _minimal_race_detail()
    built = _sample_cache(detail=detail)
    mocker.patch(
        "vanguard.services.prediction_race_inference.get_race_inference_cache",
        return_value=None,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.build_race_inference_cache",
        return_value=built,
    )
    upsert = mocker.patch("vanguard.services.prediction_race_inference.upsert_race_inference_cache")

    result = ensure_race_inference_cache(
        detail=detail,
        data_version="dv1",
        snapshot_at="2026-05-29T00:00:00Z",
        allow_fallback=True,
    )

    assert result is built
    upsert.assert_called_once()


def test_build_race_inference_cache_returns_cache(mocker: MockerFixture) -> None:
    """build が RaceInferenceCache を返すこと (内部依存を mock)."""
    detail = _minimal_race_detail()
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_runtime_snapshot_odds",
        return_value=(detail, 30, 30, []),
    )
    mocker.patch("vanguard.services.prediction_race_inference.ps.capture_entry_snapshot", return_value=[])
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._load_portfolio_params",
        return_value=PortfolioParams(),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._is_show_wide_enabled_for_race",
        return_value=True,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._is_grade_special_target_for_race",
        return_value=False,
    )
    mocker.patch("vanguard.services.prediction_race_inference.ps._is_limited_release_mode", return_value=False)
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_ui_prediction_mode",
        return_value="realtime_first",
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._runtime_minute_correction_profile",
        return_value={"default_odds_factor": 1.0, "default_slippage_scale": 1.0},
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_runtime_adjustments",
        return_value=(1.0, 0.0, "default"),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._ev_threshold_eri",
        return_value={"win": 1.0},
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._resolve_primary_candidate_tickets_for_payload",
        return_value=([], None, None, False, RealtimeMlDiagnostics()),
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._apply_liquidity_hard_cap",
        side_effect=lambda candidates, **kwargs: candidates,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._register_fallback_event",
        return_value=(False, {"window": 0, "recent_fallback_count": 0, "consecutive_fallback_count": 0}),
    )

    cache = build_race_inference_cache(
        detail=detail,
        data_version="dv1",
        snapshot_at="2026-05-29T00:00:00Z",
        allow_fallback=True,
    )

    assert cache.race_id == detail.race_id
    assert cache.race_date == detail.race_date
    assert cache.circuit_open is False


def test_ensure_race_inference_cache_refreshes_stale_base_params(mocker: MockerFixture) -> None:
    """DB ヒット時に base_params を現行 TOML へ同期すること."""
    detail = _minimal_race_detail()
    stale = PortfolioParams(skip_maiden_races_enabled=False)
    fresh = PortfolioParams(skip_maiden_races_enabled=True)
    cached = _sample_cache(detail=detail).model_copy(update={"base_params": stale})
    mocker.patch(
        "vanguard.services.prediction_race_inference.get_race_inference_cache",
        return_value=cached,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._load_portfolio_params",
        return_value=fresh,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.build_race_inference_cache",
    )
    rehydrate_mock = mocker.patch(
        "vanguard.services.prediction_race_inference._rehydrate_inference_cache_for_run",
        side_effect=lambda cache, **kwargs: cache,
    )

    result = ensure_race_inference_cache(
        detail=detail,
        data_version="dv2",
        snapshot_at="2026-05-29T01:00:00Z",
        allow_fallback=True,
    )

    assert result.base_params.skip_maiden_races_enabled is True
    passed_cache = rehydrate_mock.call_args.args[0]
    assert passed_cache.base_params.skip_maiden_races_enabled is True


def test_apply_execution_for_user_uses_fresh_portfolio_params_not_stale_cache(mocker: MockerFixture) -> None:
    """執行層ゲートは cache.base_params ではなく現行 TOML を正本とすること."""
    stale = PortfolioParams(skip_maiden_races_enabled=False, kelly_bankroll=1)
    fresh = PortfolioParams(skip_maiden_races_enabled=True, kelly_bankroll=2)
    cache = _sample_cache().model_copy(update={"base_params": stale})
    captured: dict[str, PortfolioParams] = {}

    def _fake_from_candidates(*, params: PortfolioParams, **kwargs: object) -> PredictionResultPayload:
        captured["params"] = params
        return PredictionResultPayload(
            race_id=cache.race_id,
            prediction_version="pred_test01",
            generated_at="2026-05-29T00:00:00Z",
            data_version=cache.data_version,
            snapshot_at=cache.snapshot_at,
            fallback_used=False,
            decision="BET",
            tickets=cache.candidate_tickets,
            strategy_summary=PredictionStrategySummary(
                strategy_name="test",
                n_tickets=1,
                total_recommended_bet=1000,
                budget_per_race=5000,
                budget_per_day=180_000,
                caution_message="test",
            ),
        )

    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._load_portfolio_params",
        return_value=fresh,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._build_prediction_payload_from_resolved_candidates",
        side_effect=_fake_from_candidates,
    )
    mocker.patch(
        "vanguard.services.prediction_race_inference.ps._attach_session_metadata",
        side_effect=lambda payload, **kwargs: payload,
    )

    apply_execution_for_user(
        cache=cache,
        user_budget=UserBudgetProfile(100_000, 5000, 180_000),
        daily_spent_jpy=0,
        allow_fallback=True,
    )

    assert captured["params"].skip_maiden_races_enabled is True
    assert captured["params"].kelly_bankroll == 100_000
