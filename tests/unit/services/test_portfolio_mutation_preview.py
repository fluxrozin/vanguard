"""ポートフォリオ mutation preview / commit の単体テスト (P17 Stage 1)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from vanguard.app_db.users import AdminUserRow
from vanguard.config import settings_api
from vanguard.main import app
from vanguard.models.portfolio_mutation import (
    PortfolioMutationCommitRequest,
    PortfolioMutationPreviewRequest,
    WeeklyKellySyncInfo,
)
from vanguard.services.portfolio_mutation_service import (
    _build_adoption_gate_relation,
    commit_portfolio_mutation,
    preview_portfolio_mutation,
    purge_expired_preview_files,
)


def _admin_user_row(
    *,
    user_id: str = "11111111-1111-4111-8111-111111111111",
    kelly_bankroll_jpy: int = 100_000,
    max_bet_per_race_jpy: int = 3000,
    max_bet_per_day_jpy: int = 120_000,
) -> AdminUserRow:
    """テスト用 per-user 予算行を組み立てる."""
    return AdminUserRow(
        user_id=user_id,
        email="user@example.com",
        display_name="user",
        role="member",
        status="active",
        kelly_bankroll_jpy=kelly_bankroll_jpy,
        max_bet_per_race_jpy=max_bet_per_race_jpy,
        max_bet_per_day_jpy=max_bet_per_day_jpy,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        last_login_at=None,
    )


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def portfolio_mutation_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """テストごとに var 相当パスを tmp へ向ける."""
    monkeypatch.setattr(
        settings_api,
        "portfolio_runtime_override_path",
        tmp_path / "portfolio_runtime" / "active_overrides.toml",
    )
    monkeypatch.setattr(
        settings_api,
        "portfolio_mutation_preview_dir",
        tmp_path / "portfolio_mutation_previews",
    )


def test_preview_includes_required_three_disclosure_fields(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """プレビュー応答に必須 3 項目がすべて含まれること."""
    monkeypatch.chdir(tmp_path)
    response = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=6000,
        )
    )
    assert response.preview_hash
    assert response.max_bet_per_race_delta_jpy == 1000
    assert response.max_bet_per_race_delta_pct == pytest.approx(20.0)
    assert response.past_4_week_avg_stake_before_jpy is None or response.past_4_week_avg_stake_before_jpy >= 0
    assert response.adoption_gate.roi_proxy_corrected_min == 1.0
    assert response.adoption_gate.max_drawdown_min == -0.20
    assert response.adoption_gate.n_bets_min == 150


def test_commit_without_preview_hash_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """プレビューなし commit が拒否されること."""
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="preview_hash"):
        commit_portfolio_mutation(
            PortfolioMutationCommitRequest(
                preview_hash="deadbeef" * 4,
                mutation_kind="parameter_change",
            )
        )


def test_commit_rejects_invalid_preview_hash_format(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """不正形式 preview_hash が拒否されること."""
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="preview_hash が不正"):
        commit_portfolio_mutation(
            PortfolioMutationCommitRequest(
                preview_hash="invalid_hash_not_found",
                mutation_kind="parameter_change",
            )
        )


def test_commit_requires_matching_preview_hash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """有効 preview_hash のみ commit できること."""
    monkeypatch.chdir(tmp_path)
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=5500,
        )
    )
    committed = commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="parameter_change",
        )
    )
    assert committed.preview_hash == preview.preview_hash
    assert Path(committed.runtime_override_path).is_file()


def test_double_commit_with_same_preview_hash_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """同一 preview_hash の二重 commit が拒否され、予算が二重加算されないこと."""
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\nkelly_bankroll = 100000\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: budget_path,
    )

    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            bankroll_delta_jpy=10_000,
        )
    )
    commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="bankroll_adjustment",
        )
    )

    with pytest.raises(ValueError, match="期限切れ"):
        commit_portfolio_mutation(
            PortfolioMutationCommitRequest(
                preview_hash=preview.preview_hash,
                mutation_kind="bankroll_adjustment",
            )
        )

    from vanguard.analysis.portfolio_toml import load_runtime_override_dict

    overrides = load_runtime_override_dict(settings_api.portfolio_runtime_override_path)
    assert overrides.get("kelly_bankroll") == 110_000


def test_expired_preview_purged_on_load_and_commit_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """期限切れ preview は読込時に削除され commit できないこと (OS-m3 / PR-P2-6)."""
    monkeypatch.chdir(tmp_path)
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=5500,
        )
    )
    preview_path = tmp_path / "portfolio_mutation_previews" / f"{preview.preview_hash}.json"
    record = json.loads(preview_path.read_text(encoding="utf-8"))
    record["stored_at"] = (datetime.now(tz=UTC) - timedelta(hours=2)).isoformat()
    preview_path.write_text(json.dumps(record), encoding="utf-8")

    with pytest.raises(ValueError, match="期限切れ"):
        commit_portfolio_mutation(
            PortfolioMutationCommitRequest(
                preview_hash=preview.preview_hash,
                mutation_kind="parameter_change",
            )
        )
    assert not preview_path.is_file()


def test_purge_expired_preview_files_removes_stale_entries(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """purge_expired_preview_files が期限切れ JSON を削除すること."""
    monkeypatch.chdir(tmp_path)
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=5500,
        )
    )
    preview_path = tmp_path / "portfolio_mutation_previews" / f"{preview.preview_hash}.json"
    record = json.loads(preview_path.read_text(encoding="utf-8"))
    record["stored_at"] = (datetime.now(tz=UTC) - timedelta(hours=2)).isoformat()
    preview_path.write_text(json.dumps(record), encoding="utf-8")

    removed = purge_expired_preview_files()
    assert removed == 1
    assert not preview_path.is_file()


def test_commit_writes_runtime_override_delta_only(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """commit は予算正本との差分のみ active_overrides に書き込むこと。"""
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\nkelly_bankroll = 100000\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: budget_path,
    )

    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=5500,
        )
    )
    committed = commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="parameter_change",
        )
    )
    override_text = Path(committed.runtime_override_path).read_text(encoding="utf-8")
    assert "max_bet_per_race" in override_text
    assert "max_bet_per_day" not in override_text
    assert "kelly_bankroll" not in override_text


def test_commit_then_prediction_loads_updated_max_bet_per_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PRO commit 後の予測ロードで max_bet_per_race が反映されること。"""
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\n",
        encoding="utf-8",
    )
    experiment_path = tmp_path / "best.toml"
    experiment_path.write_text("w_win = 0.5\nw_show = 0.5\n", encoding="utf-8")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VANGUARD_PORTFOLIO_CONFIG_PATH", str(experiment_path))
    monkeypatch.setattr(
        "vanguard.analysis.portfolio_toml.budget_profile_toml_path",
        lambda: budget_path,
    )

    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=7200,
        )
    )
    commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="parameter_change",
        )
    )

    from vanguard.services import prediction_service

    prediction_service.invalidate_portfolio_params_cache()
    params = prediction_service._load_portfolio_params()
    assert params.max_bet_per_race == 7200


def test_temporary_guardrail_requires_until_date() -> None:
    """一時調整は期限なしを拒否すること."""
    with pytest.raises(ValueError, match="temporary_until"):
        PortfolioMutationPreviewRequest(
            mutation_kind="temporary_guardrail",
            bet_size_scale=0.5,
        )


def test_mutation_preview_api_returns_422_on_invalid_commit(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """API が preview 省略 commit を 422 で拒否すること."""
    monkeypatch.chdir(tmp_path)
    response = client.post(
        "/api/portfolio/mutation/commit",
        json={"preview_hash": "deadbeef" * 4, "mutation_kind": "parameter_change"},
    )
    assert response.status_code == 422


def test_mutation_preview_api_roundtrip(client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """preview → commit API ラウンドトリップが成功すること."""
    monkeypatch.chdir(tmp_path)
    preview_resp = client.post(
        "/api/portfolio/mutation/preview",
        json={"mutation_kind": "parameter_change", "max_bet_per_race": 5200},
    )
    assert preview_resp.status_code == 200
    body = preview_resp.json()
    assert "preview_hash" in body
    assert "max_bet_per_race_delta_jpy" in body
    assert "adoption_gate" in body

    commit_resp = client.post(
        "/api/portfolio/mutation/commit",
        json={"preview_hash": body["preview_hash"], "mutation_kind": "parameter_change"},
    )
    assert commit_resp.status_code == 200


def test_mutation_api_rejects_double_commit(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """同一 preview_hash の二重 commit が API で 422 になること (R-idemp-001)."""
    monkeypatch.chdir(tmp_path)
    preview_resp = client.post(
        "/api/portfolio/mutation/preview",
        json={"mutation_kind": "bankroll_adjustment", "bankroll_delta_jpy": 5000},
    )
    assert preview_resp.status_code == 200
    preview_hash = preview_resp.json()["preview_hash"]

    first_commit = client.post(
        "/api/portfolio/mutation/commit",
        json={"preview_hash": preview_hash, "mutation_kind": "bankroll_adjustment"},
    )
    assert first_commit.status_code == 200

    second_commit = client.post(
        "/api/portfolio/mutation/commit",
        json={"preview_hash": preview_hash, "mutation_kind": "bankroll_adjustment"},
    )
    assert second_commit.status_code == 422


def test_temporary_guardrail_preview_with_expiry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """一時調整プレビューが期限付きで受理されること."""
    monkeypatch.chdir(tmp_path)
    until = date.today() + timedelta(days=7)
    response = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="temporary_guardrail",
            bet_size_scale=0.5,
            temporary_until=until,
        )
    )
    assert response.mutation_kind == "temporary_guardrail"
    assert response.max_bet_per_race_after_jpy == 2500


def test_get_portfolio_budget_api_returns_defaults(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/portfolio/budget がデフォルト予算を返すこと."""
    monkeypatch.chdir(tmp_path)
    missing_profile = tmp_path / "missing_budget_profile.toml"
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: missing_profile,
    )
    response = client.get("/api/portfolio/budget")
    assert response.status_code == 200
    body = response.json()
    assert body["kelly_bankroll_jpy"] == 100_000
    assert body["max_bet_per_race_jpy"] == 5000
    assert body["max_bet_per_day_jpy"] == 180_000
    assert body["has_runtime_override"] is False
    assert body["q4_sealed_pro_race_tactics"] == []


def test_get_portfolio_budget_includes_sealed_tactics(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/portfolio/budget が封印戦術一覧を返すこと."""
    monkeypatch.chdir(tmp_path)
    missing_profile = tmp_path / "missing_budget_profile.toml"
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: missing_profile,
    )
    monkeypatch.setattr(
        "vanguard.services.tactic_profile.Q4_SEALED_TACTICS",
        frozenset({"diversify", "gamble"}),
    )
    response = client.get("/api/portfolio/budget")
    assert response.status_code == 200
    assert response.json()["q4_sealed_pro_race_tactics"] == ["diversify", "focus"]


def test_preview_uses_runtime_override_as_base(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """runtime override 適用後の有効値を before としてプレビューすること."""
    monkeypatch.chdir(tmp_path)
    override_path = settings_api.portfolio_runtime_override_path
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text("max_bet_per_race = 6000\n", encoding="utf-8")

    response = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=7000,
        )
    )
    assert response.max_bet_per_race_before_jpy == 6000
    assert response.max_bet_per_race_after_jpy == 7000
    assert response.max_bet_per_race_delta_jpy == 1000


def test_get_portfolio_budget_reflects_runtime_override(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/portfolio/budget が override をマージして返すこと."""
    monkeypatch.chdir(tmp_path)
    missing_profile = tmp_path / "missing_budget_profile.toml"
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: missing_profile,
    )
    override_path = settings_api.portfolio_runtime_override_path
    override_path.parent.mkdir(parents=True, exist_ok=True)
    override_path.write_text(
        "kelly_bankroll = 900000\nmax_bet_per_race = 6000\n",
        encoding="utf-8",
    )
    response = client.get("/api/portfolio/budget")
    assert response.status_code == 200
    body = response.json()
    assert body["kelly_bankroll_jpy"] == 900_000
    assert body["max_bet_per_race_jpy"] == 6000
    assert body["max_bet_per_day_jpy"] == 180_000
    assert body["has_runtime_override"] is True
    assert body["runtime_override_path"] is not None


def test_preview_uses_per_user_budget_as_base(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
) -> None:
    """user_id 指定時は per-user 予算を before としてプレビューすること."""
    monkeypatch.chdir(tmp_path)
    mocker.patch(
        "vanguard.services.portfolio_mutation_service.get_admin_user_by_id",
        return_value=_admin_user_row(max_bet_per_race_jpy=3000),
    )
    response = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=4000,
            max_bet_per_day=120_000,
        ),
        user_id="11111111-1111-4111-8111-111111111111",
    )
    assert response.max_bet_per_race_before_jpy == 3000
    assert response.max_bet_per_race_after_jpy == 4000
    assert response.max_bet_per_race_delta_jpy == 1000


def test_commit_updates_per_user_budget(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
) -> None:
    """user_id 指定 commit が users 予算を更新し override ファイルを書かないこと."""
    monkeypatch.chdir(tmp_path)
    user_id = "11111111-1111-4111-8111-111111111111"
    mocker.patch(
        "vanguard.services.portfolio_mutation_service.get_admin_user_by_id",
        return_value=_admin_user_row(max_bet_per_race_jpy=3000, max_bet_per_day_jpy=120_000),
    )
    update_mock = mocker.patch(
        "vanguard.services.portfolio_mutation_service.update_user_budget",
        return_value=_admin_user_row(max_bet_per_race_jpy=4000, max_bet_per_day_jpy=130_000),
    )
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="parameter_change",
            max_bet_per_race=4000,
            max_bet_per_day=130_000,
        ),
        user_id=user_id,
    )
    committed = commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="parameter_change",
        ),
        user_id=user_id,
    )
    assert committed.runtime_override_path == f"users:{user_id}"
    update_mock.assert_called_once_with(
        user_id=user_id,
        kelly_bankroll_jpy=100_000,
        max_bet_per_race_jpy=4000,
        max_bet_per_day_jpy=130_000,
    )
    override_path = settings_api.portfolio_runtime_override_path
    assert not override_path.is_file()


def test_commit_bankroll_adjustment_updates_per_user_kelly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
) -> None:
    """総資金調整 commit が per-user の kelly_bankroll のみ更新すること."""
    monkeypatch.chdir(tmp_path)
    user_id = "11111111-1111-4111-8111-111111111111"
    mocker.patch(
        "vanguard.services.portfolio_mutation_service.get_admin_user_by_id",
        return_value=_admin_user_row(
            kelly_bankroll_jpy=100_000,
            max_bet_per_race_jpy=3000,
            max_bet_per_day_jpy=120_000,
        ),
    )
    update_mock = mocker.patch(
        "vanguard.services.portfolio_mutation_service.update_user_budget",
        return_value=_admin_user_row(),
    )
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            kelly_bankroll=200_000,
        ),
        user_id=user_id,
    )
    commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="bankroll_adjustment",
        ),
        user_id=user_id,
    )
    update_mock.assert_called_once_with(
        user_id=user_id,
        kelly_bankroll_jpy=200_000,
        max_bet_per_race_jpy=3000,
        max_bet_per_day_jpy=120_000,
    )


def test_get_portfolio_budget_snapshot_reflects_per_user(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
) -> None:
    """スナップショットが per-user 予算と戦術上限を反映すること."""
    monkeypatch.chdir(tmp_path)
    mocker.patch(
        "vanguard.services.portfolio_mutation_service.get_admin_user_by_id",
        return_value=_admin_user_row(
            kelly_bankroll_jpy=90_000,
            max_bet_per_race_jpy=3000,
            max_bet_per_day_jpy=120_000,
        ),
    )
    from vanguard.services.portfolio_mutation_service import get_portfolio_budget_snapshot

    snapshot = get_portfolio_budget_snapshot(user_id="11111111-1111-4111-8111-111111111111")
    assert snapshot.kelly_bankroll_jpy == 90_000
    assert snapshot.max_bet_per_race_jpy == 3000
    assert snapshot.max_bet_per_day_jpy == 120_000
    assert snapshot.pro_race_tactic_budget_caps["standard"] == 3000
    assert snapshot.has_runtime_override is False


def test_adoption_gate_relation_within_composite_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """週次 JSON が複合 DD ゲート内のとき within_adoption_gate と headroom を返すこと."""
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w10.json").write_text(
        json.dumps(
            {
                "roi_proxy_corrected": 1.05,
                "max_drawdown": -0.25,
                "n_bets": 200,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    relation = _build_adoption_gate_relation(max_bet_delta_jpy=1000)

    assert relation.within_adoption_gate is True
    assert relation.current_max_drawdown == pytest.approx(-0.25)
    assert relation.max_drawdown_composite_min == pytest.approx(-0.30)
    assert relation.dd_headroom_jpy == pytest.approx(4000.0)


def test_adoption_gate_relation_outside_composite_gate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """週次 JSON が複合 DD ゲート外のとき within_adoption_gate=False であること."""
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w10.json").write_text(
        json.dumps(
            {
                "roi_proxy_corrected": 1.05,
                "max_drawdown": -0.35,
                "n_bets": 200,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    relation = _build_adoption_gate_relation(max_bet_delta_jpy=0)

    assert relation.within_adoption_gate is False
    assert relation.current_max_drawdown == pytest.approx(-0.35)
    assert relation.dd_headroom_jpy == pytest.approx(-5000.0)


def test_preview_apply_latest_weekly_kelly_from_mvp_weekly(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """apply_latest_weekly_kelly が直近週次 JSON の推奨値を after に反映すること."""
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\nkelly_bankroll = 100000\n",
        encoding="utf-8",
    )
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w12.json").write_text(
        json.dumps(
            {
                "kelly_bankroll_recommendation": {
                    "available": True,
                    "reason": "ok",
                    "current_kelly_bankroll_jpy": 100_000,
                    "recommended_kelly_bankroll_jpy": 115_000,
                    "realized_profit_week_jpy": 15_000,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: budget_path,
    )
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    response = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            apply_latest_weekly_kelly=True,
        )
    )
    assert response.kelly_bankroll_before_jpy == 100_000
    assert response.kelly_bankroll_after_jpy == 115_000
    assert response.weekly_kelly_sync is not None
    assert response.weekly_kelly_sync.available is True
    assert response.weekly_kelly_sync.week_label == "2026w12"
    assert response.weekly_kelly_sync.recommended_kelly_bankroll_jpy == 115_000


def test_preview_apply_latest_weekly_kelly_rejects_unavailable_recommendation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """週次推奨が unavailable のときプレビューが拒否されること."""
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w12.json").write_text(
        json.dumps({"kelly_bankroll_recommendation": {"available": False, "reason": "no_pnl"}}),
        encoding="utf-8",
    )
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text("kelly_bankroll = 100000\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: budget_path,
    )
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    with pytest.raises(ValueError, match="週次 kelly 推奨が利用できない"):
        preview_portfolio_mutation(
            PortfolioMutationPreviewRequest(
                mutation_kind="bankroll_adjustment",
                apply_latest_weekly_kelly=True,
            )
        )


def test_commit_apply_latest_weekly_kelly_writes_global_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """週次 Kelly 同期 commit が runtime override に kelly_bankroll 差分を書くこと."""
    budget_dir = tmp_path / "configs" / "portfolio"
    budget_dir.mkdir(parents=True)
    budget_path = budget_dir / "budget_profile_5000_180000.toml"
    budget_path.write_text(
        "max_bet_per_race = 5000\nmax_bet_per_day = 180000\nkelly_bankroll = 100000\n",
        encoding="utf-8",
    )
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w12.json").write_text(
        json.dumps(
            {
                "kelly_bankroll_recommendation": {
                    "available": True,
                    "reason": "ok",
                    "current_kelly_bankroll_jpy": 100_000,
                    "recommended_kelly_bankroll_jpy": 112_000,
                    "realized_profit_week_jpy": 12_000,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "vanguard.services.portfolio_mutation_service.budget_profile_toml_path",
        lambda: budget_path,
    )
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            apply_latest_weekly_kelly=True,
        )
    )
    committed = commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="bankroll_adjustment",
        )
    )
    override_path = Path(committed.runtime_override_path)
    assert override_path.is_file()
    from vanguard.analysis.portfolio_toml import load_runtime_override_dict

    overrides = load_runtime_override_dict(override_path)
    assert overrides.get("kelly_bankroll") == 112_000


def test_commit_apply_latest_weekly_kelly_updates_per_user(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mocker: MockerFixture,
) -> None:
    """週次 Kelly 同期が per-user の kelly_bankroll を更新すること."""
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    (weekly_dir / "2026w12.json").write_text(
        json.dumps(
            {
                "kelly_bankroll_recommendation": {
                    "available": True,
                    "reason": "ok",
                    "recommended_kelly_bankroll_jpy": 108_000,
                    "realized_profit_week_jpy": 8_000,
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)
    user_id = "11111111-1111-4111-8111-111111111111"
    mocker.patch(
        "vanguard.services.portfolio_mutation_service.get_admin_user_by_id",
        return_value=_admin_user_row(kelly_bankroll_jpy=100_000),
    )
    update_mock = mocker.patch(
        "vanguard.services.portfolio_mutation_service.update_user_budget",
        return_value=_admin_user_row(),
    )
    preview = preview_portfolio_mutation(
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            apply_latest_weekly_kelly=True,
        ),
        user_id=user_id,
    )
    commit_portfolio_mutation(
        PortfolioMutationCommitRequest(
            preview_hash=preview.preview_hash,
            mutation_kind="bankroll_adjustment",
        ),
        user_id=user_id,
    )
    update_mock.assert_called_once_with(
        user_id=user_id,
        kelly_bankroll_jpy=108_000,
        max_bet_per_race_jpy=3000,
        max_bet_per_day_jpy=120_000,
    )


def test_apply_latest_weekly_kelly_rejects_conflicting_fields() -> None:
    """apply_latest_weekly_kelly と手動 kelly 指定の併用を拒否すること."""
    with pytest.raises(ValueError, match="bankroll_delta_jpy"):
        PortfolioMutationPreviewRequest(
            mutation_kind="bankroll_adjustment",
            apply_latest_weekly_kelly=True,
            kelly_bankroll=200_000,
        )


def test_adoption_gate_relation_without_weekly_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """週次 JSON が無いときは動的評価をスキップすること."""
    weekly_dir = tmp_path / "mvp_weekly"
    weekly_dir.mkdir()
    monkeypatch.setattr("vanguard.services.portfolio_mutation_service.MVP_WEEKLY_DIR", weekly_dir)

    relation = _build_adoption_gate_relation(max_bet_delta_jpy=500)

    assert relation.within_adoption_gate is None
    assert relation.current_max_drawdown is None
    assert relation.dd_headroom_jpy is None


def test_get_discretionary_budget_api(
    client: TestClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /api/portfolio/discretionary-budget/{week} が週次上限を返すこと."""
    disc_root = tmp_path / "discretionary"
    monkeypatch.setattr(
        "vanguard.analysis.discretionary_budget.settings_api.discretionary_budget_dir",
        disc_root,
    )
    monkeypatch.setattr(
        "vanguard.services.discretionary_budget_service.get_latest_weekly_kelly_sync",
        lambda: WeeklyKellySyncInfo(
            available=True,
            reason="test",
            week_label="2026w23",
            recommended_kelly_bankroll_jpy=100_000,
            current_kelly_bankroll_jpy=100_000,
        ),
    )
    response = client.get("/api/portfolio/discretionary-budget/2026w23")
    assert response.status_code == 200
    body = response.json()
    assert body["cap_jpy"] == 1000
    assert body["isolated_vessel"] is True
