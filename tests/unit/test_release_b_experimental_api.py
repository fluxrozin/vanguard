"""Release B experimental API のユニットテスト."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.api.routes import release_b_experimental as release_b_routes
from vanguard.auth.context import UserContext
from vanguard.auth.deps import get_current_user
from vanguard.config import settings_api
from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state


@pytest.fixture(autouse=True)
def _release_b_isolated_runtime(tmp_path: Path, mocker: MockerFixture) -> None:
    """並列実行でも runtime 状態を共有しない."""
    state_path = tmp_path / "runtime_state.json"
    log_path = tmp_path / "events.jsonl"
    save_runtime_state(ReleaseBRuntimeState(), path=state_path)
    mocker.patch.object(settings_api, "release_b_runtime_state_path", state_path)
    mocker.patch.object(settings_api, "release_b_event_log_path", log_path)


def _admin_user() -> UserContext:
    return UserContext(user_id="admin-1", email="admin@test", role="admin", status="active")


def _member_user() -> UserContext:
    return UserContext(user_id="member-1", email="member@test", role="member", status="active")


@pytest.fixture
def release_b_client(mocker: MockerFixture) -> TestClient:
    mocker.patch.object(settings_api, "release_b_experimental_enabled", True)
    mocker.patch.object(settings_api, "release_b_live_micro_activation_path", Path("/tmp/unused-live-micro.json"))
    app = FastAPI()
    app.include_router(release_b_routes.router, prefix="/api")
    app.dependency_overrides[get_current_user] = _admin_user
    return TestClient(app)


@pytest.fixture
def release_b_member_client(mocker: MockerFixture) -> TestClient:
    mocker.patch.object(settings_api, "release_b_experimental_enabled", True)
    app = FastAPI()
    app.include_router(release_b_routes.router, prefix="/api")
    app.dependency_overrides[get_current_user] = _member_user
    return TestClient(app)


@pytest.fixture
def release_b_disabled_client(mocker: MockerFixture) -> TestClient:
    mocker.patch.object(settings_api, "release_b_experimental_enabled", False)
    app = FastAPI()
    app.include_router(release_b_routes.router, prefix="/api")
    app.dependency_overrides[get_current_user] = _admin_user
    return TestClient(app)


def _evaluate_payload(*, dry_run: bool = True) -> dict[str, object]:
    return {
        "race_id": "r0001",
        "race_date": "2023-08-01",
        "dry_run": dry_run,
        "horses": [
            {
                "horse_number": i,
                "detection_score_raw": 0.9 if i == 1 else 0.2,
                "calibrated_score": 0.2,
                "pre_race_odds_t6": 5.0,
                "pre_race_popularity_t6": i,
            }
            for i in range(1, 6)
        ],
    }


def test_status_admin_ok(release_b_client: TestClient) -> None:
    """admin は status を取得できること."""
    res = release_b_client.get("/api/release-b/experimental/status")
    assert res.status_code == 200
    body = res.json()
    assert body["candidate_id"]
    assert body["production_activation"] is False


def test_status_member_forbidden(release_b_member_client: TestClient) -> None:
    """非 admin は 403 になること."""
    res = release_b_member_client.get("/api/release-b/experimental/status")
    assert res.status_code == 403


def test_status_disabled_404(release_b_disabled_client: TestClient) -> None:
    """feature 無効時は 404 になること."""
    res = release_b_disabled_client.get("/api/release-b/experimental/status")
    assert res.status_code == 404


def test_evaluate_dry_run_default(release_b_client: TestClient) -> None:
    """evaluate が dry-run で候補を返すこと."""
    res = release_b_client.post("/api/release-b/experimental/evaluate", json=_evaluate_payload())
    assert res.status_code == 200
    body = res.json()
    assert body["dry_run"] is True
    assert len(body["horses"]) >= 1
    assert any(h["action"] == "purchase_allowed" for h in body["horses"])


def test_evaluate_real_betting_forbidden(release_b_client: TestClient) -> None:
    """dry_run=false は 403 になること."""
    res = release_b_client.post(
        "/api/release-b/experimental/evaluate",
        json=_evaluate_payload(dry_run=False),
    )
    assert res.status_code == 403


def test_evaluate_budget_no_bet(release_b_client: TestClient, tmp_path: Path, mocker: MockerFixture) -> None:
    """予算超過時は no-bet になること."""
    from vanguard.release_b.contract import DEFAULT_CONTRACT
    from vanguard.release_b.runtime_state import ReleaseBRuntimeState, save_runtime_state

    state_path = tmp_path / "state.json"
    state = ReleaseBRuntimeState()
    state.daily_stake_jpy["2023-08-01"] = DEFAULT_CONTRACT.max_stake_per_day_jpy
    save_runtime_state(state, path=state_path)
    mocker.patch.object(settings_api, "release_b_runtime_state_path", state_path)

    res = release_b_client.post("/api/release-b/experimental/evaluate", json=_evaluate_payload())
    assert res.status_code == 200
    assert res.json()["race_action"] == "no_bet"


def test_rollback_halts_evaluate(release_b_client: TestClient) -> None:
    """rollback 後は evaluate が停止すること."""
    rollback = release_b_client.post("/api/release-b/experimental/rollback", json={"active": True})
    assert rollback.status_code == 200
    res = release_b_client.post("/api/release-b/experimental/evaluate", json=_evaluate_payload())
    assert res.status_code == 200
    body = res.json()
    assert body["halted"] is True
    assert body["race_action"] == "no_bet"
    release_b_client.post("/api/release-b/experimental/rollback", json={"active": False})


def test_activate_live_micro(release_b_client: TestClient, tmp_path: Path, mocker: MockerFixture) -> None:
    """live micro activation が成功すること."""
    activation_path = tmp_path / "live_micro.json"
    mocker.patch.object(settings_api, "release_b_live_micro_activation_path", activation_path)
    res = release_b_client.post("/api/release-b/experimental/activate-live-micro")
    assert res.status_code == 200
    body = res.json()
    assert body["active"] is True
    assert body["activation_mode"] == "live_micro"
    assert body["manual_purchase_logging"] is True
    assert body["real_betting"] is False


def test_manual_purchase_requires_live_micro(
    release_b_client: TestClient,
    tmp_path: Path,
    mocker: MockerFixture,
) -> None:
    """live micro 未有効化では manual-purchase が 403 になること."""
    activation_path = tmp_path / "live_micro.json"
    mocker.patch.object(settings_api, "release_b_live_micro_activation_path", activation_path)
    payload = {
        "race_id": "202606081101",
        "race_date": "2026-06-08",
        "horse_number": 1,
        "bet_amount_jpy": 100,
        "detection_score_raw": 0.9,
        "calibrated_score": 0.2,
        "pre_race_odds_t6": 5.0,
        "phase": "submitted",
    }
    res = release_b_client.post("/api/release-b/experimental/manual-purchase", json=payload)
    assert res.status_code == 403


def test_manual_purchase_submitted(release_b_client: TestClient, tmp_path: Path, mocker: MockerFixture) -> None:
    """live micro 有効化後に manual-purchase が記録されること."""
    activation_path = tmp_path / "live_micro.json"
    mocker.patch.object(settings_api, "release_b_live_micro_activation_path", activation_path)
    release_b_client.post("/api/release-b/experimental/activate-live-micro")
    payload = {
        "race_id": "202606081101",
        "race_date": "2026-06-08",
        "horse_number": 1,
        "bet_amount_jpy": 100,
        "detection_score_raw": 0.9,
        "calibrated_score": 0.2,
        "pre_race_odds_t6": 5.0,
        "phase": "submitted",
    }
    res = release_b_client.post("/api/release-b/experimental/manual-purchase", json=payload)
    assert res.status_code == 200
    assert res.json()["phase"] == "submitted"
    assert res.json()["daily_stake_after_jpy"] == 100
