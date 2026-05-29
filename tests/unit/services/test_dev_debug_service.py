"""Dev debug API ゲートのユニットテスト."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from starlette.requests import Request

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.models.prediction import LatestPredictionResponse, PredictionStrategySummary
from vanguard.services.dev_debug_service import (
    DEV_DEBUG_HEADER,
    attach_prediction_dev_debug,
    build_prediction_dev_debug,
    dev_debug_requested,
)


def _scope_with_header(header_value: str | None) -> dict[str, object]:
    headers: list[tuple[bytes, bytes]] = []
    if header_value is not None:
        headers.append((DEV_DEBUG_HEADER.encode(), header_value.encode()))
    return {
        "type": "http",
        "method": "GET",
        "path": "/api/races/x/prediction/latest",
        "headers": headers,
    }


def test_dev_debug_requested_requires_enabled_and_header() -> None:
    request = Request(_scope_with_header("1"))
    with patch("vanguard.services.dev_debug_service.settings_api") as mock_settings:
        mock_settings.dev_ui_enabled = False
        assert dev_debug_requested(request) is False
        mock_settings.dev_ui_enabled = True
        assert dev_debug_requested(request) is True

    request_off = Request(_scope_with_header(None))
    with patch("vanguard.services.dev_debug_service.settings_api") as mock_settings:
        mock_settings.dev_ui_enabled = True
        assert dev_debug_requested(request_off) is False


def test_build_prediction_dev_debug_includes_thresholds_and_tickets() -> None:
    params = PortfolioParams(
        ev_threshold_win=0.02,
        decision_score_threshold=0.05,
        staking_mode="fractional_kelly",
        kelly_fraction=0.125,
    )
    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="2026-01-01",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="NO_BET",
        no_bet_reason_code="DECISION_SCORE_BELOW_THRESHOLD",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="test",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    debug = build_prediction_dev_debug(
        latest,
        params=params,
        portfolio_config_path="configs/portfolio/budget_profile_5000_180000.toml",
        runtime_override_path=None,
        bet_size_scale_effective=None,
    )
    assert debug.decision_score_threshold == pytest.approx(0.05)
    assert debug.ev_threshold_eri_by_bet_type["win"] == pytest.approx(1.02)
    assert "decision_score_below_threshold" in debug.gate_reason_tokens
    assert debug.entry_metrics_by_horse == {}


def test_attach_prediction_dev_debug_adds_field() -> None:
    latest = LatestPredictionResponse(
        race_id="202601010101",
        prediction_version="pred_test01",
        generated_at="2026-01-01T00:00:00+00:00",
        data_version="2026-01-01",
        snapshot_at="2026-01-01T00:00:00+00:00",
        fallback_used=False,
        decision="BET",
        tickets=[],
        strategy_summary=PredictionStrategySummary(
            strategy_name="test",
            n_tickets=0,
            total_recommended_bet=0,
            budget_per_race=5000,
            budget_per_day=180000,
            caution_message="",
        ),
    )
    with patch(
        "vanguard.services.prediction_service._load_portfolio_params",
    ) as mock_load:
        mock_load.return_value = PortfolioParams()
        enriched = attach_prediction_dev_debug(latest)
    assert enriched.dev_debug is not None
    assert enriched.dev_debug.staking_mode is not None
