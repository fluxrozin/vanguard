"""Dev API のユニットテスト."""

from __future__ import annotations

from pathlib import Path

from pytest_mock import MockerFixture
from starlette.requests import Request

from vanguard.analysis.portfolio_simulator import NoBetConfig, PortfolioParams
from vanguard.models.dev_inspection import (
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
    RaceDevInspectionResponse,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.services.dev_debug_service import DEV_DEBUG_HEADER
from vanguard.services.dev_inspection_service import (
    build_gate_waterfall,
    build_inference_path,
    candidate_tickets_for_gate_preview,
    preview_batch_sim_gates,
)


def _request_with_dev_header() -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/dev/races/x/inspection",
            "headers": [(DEV_DEBUG_HEADER.encode(), b"1")],
        }
    )


def test_build_gate_waterfall_bet_decision() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    from vanguard.analysis.portfolio_simulator import PortfolioParams

    items = build_gate_waterfall(latest, PortfolioParams())
    assert any(i.gate_id == "decision_bet" and i.status == "pass" for i in items)


def test_preview_batch_sim_gates_feature_missing(mocker: MockerFixture) -> None:
    from datetime import date

    from vanguard.analysis.portfolio_simulator import PortfolioParams
    from vanguard.models.race import RaceDetail, RaceEntry

    mocker.patch(
        "vanguard.services.race_service.get_race_detail",
        return_value=RaceDetail(
            race_id="202601010101",
            race_date=date(2026, 1, 1),
            race_name="テスト",
            race_number=1,
            course_name="東京",
            track_type="芝",
            distance=1600,
            track_condition="良",
            weather="晴",
            starter_count=2,
            entries=[
                RaceEntry(
                    bracket_number=1,
                    horse_number=1,
                    horse_name="A",
                    sex="牡",
                    age=4,
                    jockey_name="J",
                    trainer_name="T",
                    impost_weight=57.0,
                    odds=3.0,
                    popularity=1,
                ),
                RaceEntry(
                    bracket_number=2,
                    horse_number=2,
                    horse_name="B",
                    sex="牡",
                    age=4,
                    jockey_name="K",
                    trainer_name="T",
                    impost_weight=57.0,
                    odds=5.0,
                    popularity=2,
                ),
            ],
        ),
    )
    params = PortfolioParams()
    items = preview_batch_sim_gates(
        "202601010101",
        params=params,
        win_probs={1: 0.6, 2: 0.4},
        feature_missing_rate=0.5,
    )
    missing_gate = next(i for i in items if i.gate_id == "skip_if_feature_missing_rate_gt")
    assert missing_gate.status == "fail"


def test_build_gate_waterfall_uses_feature_missing_rate_override(mocker: MockerFixture) -> None:
    """feature_missing_rate 引数でライブ欠損率ゲートを評価すること."""
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="FEATURE_MISSING_SKIP",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    compute_mock = mocker.patch(
        "vanguard.services.dev_inspection_service.compute_race_feature_missing_rate",
        return_value=0.99,
    )
    params = PortfolioParams(no_bet=NoBetConfig(skip_if_feature_missing_rate_gt=0.30))
    items = build_gate_waterfall(latest, params, feature_missing_rate=0.10)
    missing_gate = next(i for i in items if i.gate_id == "skip_if_feature_missing_rate_gt")
    assert missing_gate.status == "pass"
    assert "10.0%" in (missing_gate.detail or "")
    compute_mock.assert_not_called()


def test_preview_batch_sim_gates_min_race_ev_with_candidates(mocker: MockerFixture) -> None:
    """候補チケットがあるとき空候補による min_race_ev 誤 fail を出さないこと."""
    from datetime import date

    from vanguard.models.race import RaceDetail, RaceEntry

    mocker.patch(
        "vanguard.services.race_service.get_race_detail",
        return_value=RaceDetail(
            race_id="202601010101",
            race_date=date(2026, 1, 1),
            race_name="テスト",
            race_number=1,
            course_name="東京",
            track_type="芝",
            distance=1600,
            track_condition="良",
            weather="晴",
            starter_count=2,
            entries=[
                RaceEntry(
                    bracket_number=1,
                    horse_number=1,
                    horse_name="A",
                    sex="牡",
                    age=4,
                    jockey_name="J",
                    trainer_name="T",
                    impost_weight=57.0,
                    odds=3.0,
                    popularity=1,
                ),
                RaceEntry(
                    bracket_number=2,
                    horse_number=2,
                    horse_name="B",
                    sex="牡",
                    age=4,
                    jockey_name="K",
                    trainer_name="T",
                    impost_weight=57.0,
                    odds=5.0,
                    popularity=2,
                ),
            ],
        ),
    )
    params = PortfolioParams(no_bet=NoBetConfig(min_race_ev=0.05))
    ticket = PredictionTicket(
        race_id="202601010101",
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.20,
        recommended_bet_unit=1000,
        reason="test",
    )
    items = preview_batch_sim_gates(
        "202601010101",
        params=params,
        win_probs={1: 0.6, 2: 0.4},
        feature_missing_rate=0.10,
        candidate_tickets=[ticket],
    )
    ev_gate = next(i for i in items if i.gate_id == "min_race_ev")
    assert ev_gate.status == "pass"


def test_candidate_tickets_for_gate_preview_prefers_reference() -> None:
    """採用券が空のとき参考券をゲートプレビューに使うこと."""
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    ref = PredictionTicket(
        race_id="202601010101",
        horse_number=1,
        horse_name="A",
        bet_type="win",
        confidence=0.2,
        expected_return_index=1.10,
        recommended_bet_unit=100,
        reason="ref",
    )
    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        reference_tickets=[ref],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    assert candidate_tickets_for_gate_preview(latest) == [ref]


def test_build_gate_waterfall_prepends_staking_halt() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="STAKING_HALT",
        no_bet_reason_label="週次の安全装置により購入停止中のため",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    params = PortfolioParams(staking_mode="halt", guardrail_multiplier=0.0)
    items = build_gate_waterfall(latest, params)
    assert items[0].gate_id == "staking_halt"
    assert items[0].status == "fail"


def test_build_gate_waterfall_relabels_ev_when_staking_halted() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="EV_BELOW_THRESHOLD",
        no_bet_reason_label="現時点では優位性が低いため",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    params = PortfolioParams(staking_mode="halt", guardrail_multiplier=0.0)
    items = build_gate_waterfall(latest, params)
    decision_gate = next(i for i in items if i.gate_id == "STAKING_HALT")
    assert decision_gate.status == "fail"


def test_build_inference_path_staking_halt() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="STAKING_HALT",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    params = PortfolioParams(staking_mode="halt", guardrail_multiplier=0.0)
    steps = build_inference_path(latest, params=params)
    assert any(s.step_id == "realtime" and s.status == "ok" for s in steps)
    assert any(s.step_id == "staking_halt" and s.status == "failed" for s in steps)


def test_build_inference_path_staking_halt_empty_ticket_artifact() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="EV_BELOW_THRESHOLD",
        no_bet_reason_label="期待値が閾値を下回ったため",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(
            attempted=True,
            success=False,
            failure_code="empty_ticket_candidates",
            failure_message="候補0",
        ),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_fallback",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    params = PortfolioParams(staking_mode="halt", guardrail_multiplier=0.0)
    steps = build_inference_path(latest, params=params)
    realtime = next(s for s in steps if s.step_id == "realtime")
    adopted = next(s for s in steps if s.step_id == "adopted")
    decision = next(s for s in steps if s.step_id == "decision")
    assert realtime.status == "ok"
    assert adopted.status == "ok"
    assert "リアルタイム予測" in adopted.label
    assert decision.detail == "週次の安全装置により購入停止中のため"


def test_build_inference_path_empty_ticket_inference_ok() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="NO_CANDIDATE",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(
            attempted=True,
            success=False,
            failure_code="empty_ticket_candidates",
            failure_message="買い候補0件",
        ),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    steps = build_inference_path(latest)
    realtime = next(s for s in steps if s.step_id == "realtime")
    tickets_step = next(s for s in steps if s.step_id == "realtime_tickets")
    assert realtime.status == "ok"
    assert tickets_step.status == "failed"


def test_build_inference_path_fallback() -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=True,
        decision="BET",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(
            attempted=True,
            success=False,
            failure_code="empty_features",
        ),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_pipeline",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    steps = build_inference_path(latest)
    assert any(s.status == "fallback" for s in steps)


def test_assemble_race_inspection_reuses_dev_debug_without_recompute(mocker: MockerFixture) -> None:
    from vanguard.models.dev_debug import PredictionDevDebug
    from vanguard.models.dev_inspection import PredictionDataQualityDebug, PredictionModelHealthDebug
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )
    from vanguard.services.dev_inspection_service import _assemble_race_inspection

    data_quality = PredictionDataQualityDebug(feature_missing_rate=0.05, audit_status="ok")
    model_health = PredictionModelHealthDebug(
        models_dir="artifacts/models",
        ui_prediction_mode="realtime_first",
        stage1_model_available=True,
        meta_model_live_available=False,
        pipeline_predictions_available=False,
        pipeline_race_row_available=False,
        ranking_aux_enabled=False,
    )
    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
        dev_debug=PredictionDevDebug(
            decision_score_threshold=0.0,
            data_quality=data_quality,
            model_health=model_health,
        ),
    )
    compute_mock = mocker.patch("vanguard.services.dev_inspection_service.compute_data_quality")

    inspection, enriched = _assemble_race_inspection(
        race_id="202601010101",
        latest=latest,
        params=PortfolioParams(),
        include_source_divergence=False,
        shared_model_health=model_health,
        day_report_mode=True,
    )

    compute_mock.assert_not_called()
    assert inspection.data_quality.feature_missing_rate == 0.05
    assert enriched is latest


def test_attach_prediction_dev_debug_uses_precomputed_parts(mocker: MockerFixture) -> None:
    from vanguard.models.dev_inspection import PredictionDataQualityDebug, PredictionModelHealthDebug
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )
    from vanguard.services.dev_debug_service import PrecomputedPredictionDevDebugParts, attach_prediction_dev_debug

    compute_mock = mocker.patch("vanguard.services.dev_inspection_service.compute_data_quality")
    model_health_mock = mocker.patch("vanguard.services.dev_inspection_service.compute_model_health")
    mocker.patch(
        "vanguard.services.prediction_service._load_portfolio_params",
        return_value=PortfolioParams(),
    )
    mocker.patch(
        "vanguard.analysis.portfolio_toml.budget_profile_toml_path",
        return_value=Path("/tmp/none.toml"),
    )
    mocker.patch(
        "vanguard.analysis.portfolio_toml.resolve_runtime_path",
        return_value=Path("/tmp/none.toml"),
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=True, success=True),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    precomputed = PrecomputedPredictionDevDebugParts(
        data_quality=PredictionDataQualityDebug(feature_missing_rate=0.02, audit_status="ok"),
        model_health=PredictionModelHealthDebug(
            models_dir="artifacts/models",
            ui_prediction_mode="realtime_first",
            stage1_model_available=True,
            meta_model_live_available=False,
            pipeline_predictions_available=False,
            pipeline_race_row_available=False,
            ranking_aux_enabled=False,
        ),
        gate_waterfall=[],
        batch_sim_gates=[],
        inference_path=[],
        bet_rating_decomposition=None,
    )

    enriched = attach_prediction_dev_debug(latest, precomputed=precomputed)

    compute_mock.assert_not_called()
    model_health_mock.assert_not_called()
    assert enriched.dev_debug is not None
    assert enriched.dev_debug.data_quality is not None
    assert enriched.dev_debug.data_quality.feature_missing_rate == 0.02


def test_build_day_investigation_report_uses_parallel_rows(mocker: MockerFixture) -> None:
    from vanguard.models.race import RaceSummary
    from vanguard.services.dev_inspection_service import build_day_investigation_report

    races = [
        RaceSummary(
            race_id="202606130201",
            race_name="1R",
            race_number=1,
            course_cd="02",
            course_name="函館",
            start_time="10:00",
            track_type="芝",
            distance=1200,
            track_condition="良",
            weather="晴",
            starter_count=12,
        ),
        RaceSummary(
            race_id="202606130202",
            race_name="2R",
            race_number=2,
            course_cd="02",
            course_name="函館",
            start_time="10:30",
            track_type="芝",
            distance=1200,
            track_condition="良",
            weather="晴",
            starter_count=12,
        ),
    ]
    mocker.patch("vanguard.services.race_service.get_races_by_date", return_value=races)
    mocker.patch(
        "vanguard.services.prediction_service._load_portfolio_params",
        return_value=PortfolioParams(),
    )
    model_health = mocker.patch(
        "vanguard.services.dev_inspection_service.compute_model_health",
        return_value=PredictionModelHealthDebug(
            models_dir="artifacts/models",
            ui_prediction_mode="realtime_first",
            stage1_model_available=True,
            meta_model_live_available=False,
            pipeline_predictions_available=False,
            pipeline_race_row_available=False,
            ranking_aux_enabled=False,
        ),
    )
    row_mock = mocker.patch(
        "vanguard.services.dev_inspection_service._build_day_investigation_row",
        side_effect=lambda **kwargs: (
            kwargs["race"].race_id,
            kwargs["race"],
            [],
            None,
            RaceDevInspectionResponse(
                race_id=kwargs["race"].race_id,
                data_quality=PredictionDataQualityDebug(),
                model_health=model_health.return_value,
            ),
            None,
        ),
    )

    result = build_day_investigation_report(user_id="u1", race_date="2026-06-13")

    assert result.race_count == 2
    assert row_mock.call_count == 2
    assert "日次デバッグレポート" in result.investigation_markdown
