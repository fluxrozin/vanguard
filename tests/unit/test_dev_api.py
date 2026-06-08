"""Dev API ルートのユニットテスト."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import dev as dev_routes
from vanguard.auth.deps import get_current_user
from vanguard.models.dev_inspection import (
    DayDevInvestigationReportResponse,
    PredictionDataQualityDebug,
    PredictionModelHealthDebug,
    RaceDevInspectionResponse,
)
from vanguard.services.dev_debug_service import DEV_DEBUG_HEADER


@pytest.fixture
def dev_client(mocker: MockerFixture) -> TestClient:
    mocker.patch.object(dev_routes.settings_api, "dev_ui_enabled", True)
    app = FastAPI()
    app.include_router(dev_routes.router, prefix="/api")
    app.dependency_overrides[get_current_user] = lambda: type("U", (), {"user_id": "u1"})()
    return TestClient(app)


def test_dev_inspection_requires_header(dev_client: TestClient) -> None:
    res = dev_client.get("/api/dev/races/202601010101/inspection")
    assert res.status_code == 403


def test_dev_inspection_with_header(dev_client: TestClient, mocker: MockerFixture) -> None:
    latest_mock = mocker.patch(
        "vanguard.api.routes.dev.get_latest_prediction",
        return_value=None,
    )
    mocker.patch(
        "vanguard.api.routes.dev.build_race_inspection",
        return_value=RaceDevInspectionResponse(
            race_id="202601010101",
            data_quality=PredictionDataQualityDebug(),
            model_health=PredictionModelHealthDebug(
                models_dir="artifacts/models",
                ui_prediction_mode="realtime_first",
                stage1_model_available=True,
                meta_model_live_available=False,
                pipeline_predictions_available=False,
                pipeline_race_row_available=False,
                ranking_aux_enabled=False,
            ),
        ),
    )

    res = dev_client.get(
        "/api/dev/races/202601010101/inspection",
        headers={DEV_DEBUG_HEADER: "1"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["race_id"] == "202601010101"
    assert "investigation_markdown" in body
    latest_mock.assert_called_once()


def test_dev_inspection_with_prediction_version(dev_client: TestClient, mocker: MockerFixture) -> None:
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest_mock = mocker.patch(
        "vanguard.api.routes.dev.get_latest_prediction",
        return_value=None,
    )
    by_version_mock = mocker.patch(
        "vanguard.api.routes.dev.get_prediction_by_version",
        return_value=LatestPredictionResponse(
            race_id="202601010101",
            prediction_version="pred_hist01",
            generated_at="2026-06-02T00:00:00+00:00",
            data_version="v1",
            snapshot_at="2026-06-02T00:00:00+00:00",
            fallback_used=False,
            decision="NO_BET",
            tickets=[],
            realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=False, success=False),
            strategy_summary=PredictionStrategySummary(
                strategy_name="portfolio_opt_realtime",
                n_tickets=0,
                total_recommended_bet=0,
                budget_per_race=5000,
                budget_per_day=180000,
                caution_message="",
            ),
        ),
    )
    build_mock = mocker.patch(
        "vanguard.api.routes.dev.build_race_inspection",
        return_value=RaceDevInspectionResponse(
            race_id="202601010101",
            data_quality=PredictionDataQualityDebug(),
            model_health=PredictionModelHealthDebug(
                models_dir="artifacts/models",
                ui_prediction_mode="realtime_first",
                stage1_model_available=True,
                meta_model_live_available=False,
                pipeline_predictions_available=False,
                pipeline_race_row_available=False,
                ranking_aux_enabled=False,
            ),
        ),
    )

    res = dev_client.get(
        "/api/dev/races/202601010101/inspection?prediction_version=pred_hist01",
        headers={DEV_DEBUG_HEADER: "1"},
    )
    assert res.status_code == 200
    by_version_mock.assert_called_once_with(
        user_id="u1",
        race_id="202601010101",
        prediction_version="pred_hist01",
    )
    latest_mock.assert_not_called()
    build_mock.assert_called_once()
    assert build_mock.call_args.kwargs["latest"].prediction_version == "pred_hist01"


def test_day_investigation_report_with_header(dev_client: TestClient, mocker: MockerFixture) -> None:
    mocker.patch(
        "vanguard.api.routes.dev.build_day_investigation_report",
        return_value=DayDevInvestigationReportResponse(
            race_date="2026-01-01",
            race_count=2,
            investigation_markdown="# Vanguard 日次デバッグレポート\n",
        ),
    )

    res = dev_client.get(
        "/api/dev/races/investigation-report?date=2026-01-01",
        headers={DEV_DEBUG_HEADER: "1"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["race_date"] == "2026-01-01"
    assert body["race_count"] == 2
    assert body["investigation_markdown"].startswith("# Vanguard")


def test_dev_predict_dry_run_returns_inspection(dev_client: TestClient, mocker: MockerFixture) -> None:
    """dry-run 予測が監査結果を同梱すること (DB 未保存版)."""
    from vanguard.models.dev_api_contract import DevPredictDryRunResponse
    from vanguard.models.prediction import (
        LatestPredictionResponse,
        PredictionStrategySummary,
        RealtimeMlDiagnostics,
    )

    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_dry01",
        generated_at="2026-06-02T00:00:00+00:00",
        data_version="v1",
        snapshot_at="2026-06-02T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        tickets=[],
        realtime_ml_diagnostics=RealtimeMlDiagnostics(attempted=False, success=False),
        strategy_summary=PredictionStrategySummary(
            strategy_name="portfolio_opt_realtime",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    inspection = RaceDevInspectionResponse(
        race_id="202601010101",
        data_quality=PredictionDataQualityDebug(),
        model_health=PredictionModelHealthDebug(
            models_dir="artifacts/models",
            ui_prediction_mode="realtime_first",
            stage1_model_available=True,
            meta_model_live_available=False,
            pipeline_predictions_available=False,
            pipeline_race_row_available=False,
            ranking_aux_enabled=False,
        ),
    )
    mocker.patch(
        "vanguard.api.routes.dev.run_dev_dry_run_prediction",
        return_value=DevPredictDryRunResponse(prediction=latest, inspection=inspection),
    )

    res = dev_client.post(
        "/api/dev/races/202601010101/predict-dry-run",
        headers={DEV_DEBUG_HEADER: "1"},
        json={"ui_prediction_mode": "realtime_first", "allow_fallback": True},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["dry_run"] is True
    assert body["prediction"]["prediction_version"] == "pred_dry01"
    assert body["inspection"]["race_id"] == "202601010101"
