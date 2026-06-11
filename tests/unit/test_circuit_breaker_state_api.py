"""サーキットブレーカー monitor_only API テスト."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import dashboard_v2
from vanguard.auth.context import UserContext
from vanguard.models.circuit_breaker_state import BreakerStateResponse
from vanguard.services import circuit_breaker_runtime


def _build_app() -> FastAPI:
    app = FastAPI()
    app.include_router(dashboard_v2.router, prefix="/api")

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = UserContext(
            user_id="11111111-1111-4111-8111-111111111111",
            email="user@example.com",
            role="member",
            status="active",
        )
        return await call_next(request)

    return app


def test_get_breaker_state_returns_monitor_only_fields(mocker: MockerFixture) -> None:
    """GET /api/v2/dashboard/breaker-state が必須フィールドを返す."""
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.load_standard_monitoring_bets",
        return_value=circuit_breaker_runtime.load_standard_monitoring_bets(),
    )
    mocker.patch(
        "vanguard.services.circuit_breaker_state_service.emit_breaker_audit_events",
    )
    client = TestClient(_build_app())
    res = client.get("/api/v2/dashboard/breaker-state")
    assert res.status_code == 200
    data = res.json()
    assert data["auto_switch_enabled"] is False
    assert data["recommended_implementation_mode"] == "monitor_only"
    assert data["registered_threshold_version"] == "u4_cb_thresholds_v2"
    assert "active_preset" not in data
    assert "psi_proxy" not in res.text
    assert data["breaker_state"]["auto_switch_enabled"] is False
    assert "trigger_distance_gauges" in data
    assert "recovery_checklist" in data
    for item in data["recovery_checklist"]:
        assert "measured_on" in item
        assert "eligible" in item
        assert "status" in item
    for gauge in data["trigger_distance_gauges"]:
        assert "status" in gauge
    assert "candidates" in data["shadow_comparison_summary"]
    assert "post_recovery_cooldown" in data
    assert data["post_recovery_cooldown"]["enabled"] is True


def test_breaker_state_response_model_validates() -> None:
    """BreakerStateResponse が monitor_only 制約を満たす."""
    from vanguard.services.circuit_breaker_state_service import get_breaker_state_response

    response = get_breaker_state_response()
    assert isinstance(response, BreakerStateResponse)
    assert response.auto_switch_enabled is False
    assert response.breaker_state.registered_threshold_version == "u4_cb_thresholds_v2"
    assert response.original_requested_preset == response.effective_preset


def test_all_triggers_gate_in_recovery_checklist() -> None:
    """復帰チェックリストに all_triggers_below_fire_threshold が含まれる."""
    from vanguard.services.circuit_breaker_state_service import get_breaker_state_response

    response = get_breaker_state_response()
    ids = [item.id for item in response.recovery_checklist]
    assert "all_triggers_below_fire_threshold" in ids


def test_trigger_gauges_include_v2_triggers() -> None:
    """距離ゲージに v2 トリガーが含まれる."""
    from vanguard.services.circuit_breaker_state_service import get_breaker_state_response

    response = get_breaker_state_response()
    trigger_ids = {g.trigger_id for g in response.trigger_distance_gauges}
    assert "hit_z_drift_proxy" in trigger_ids
    assert "rolling_50_hit_z" in trigger_ids
    assert "psi_proxy" not in trigger_ids
