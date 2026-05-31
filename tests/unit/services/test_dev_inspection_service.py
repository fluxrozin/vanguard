"""Dev API のユニットテスト."""

from __future__ import annotations

from pytest_mock import MockerFixture
from starlette.requests import Request

from vanguard.services.dev_debug_service import DEV_DEBUG_HEADER
from vanguard.services.dev_inspection_service import (
    build_gate_waterfall,
    build_inference_path,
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
