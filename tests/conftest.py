"""pytest 共通フィクスチャ."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.auth.context import DevBypassUser
from vanguard.config import AppAuthSettings, settings_api
from vanguard.services import inference_engine, prediction_service
from vanguard.services.meta_inference_engine import invalidate_cache as invalidate_meta_inference_cache

TEST_USER_ID = DevBypassUser().user_id


@pytest.fixture(autouse=True)
def _isolate_prediction_snapshots_dir(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """予測スナップショットを ``var/predictions`` へ書かないよう一時ディレクトリへ隔離する.

    API 予測テストなどが本番パスへ JSON を残すのを防ぐ。個別テストで
    ``prediction_snapshots_dir`` を差し替えた場合はそちらが優先される。
    """
    fspath = getattr(request.node, "fspath", None)
    if fspath is not None and "tests/integration" in str(fspath):
        return
    snapshots_dir = tmp_path / "prediction_snapshots"
    snapshots_dir.mkdir()
    monkeypatch.setattr(settings_api, "prediction_snapshots_dir", snapshots_dir)


@pytest.fixture(autouse=True)
def _disable_bet_type_spec_in_unit_tests(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`.env` の BetTypeSpec 本番 ON が portfolio 単体テストに漏れないよう隔離する."""
    fspath = getattr(request.node, "fspath", None)
    if fspath is not None and "tests/integration" in str(fspath):
        return
    monkeypatch.setenv("VANGUARD_BET_TYPE_SPEC", "0")
    monkeypatch.delenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", raising=False)


@pytest.fixture(autouse=True)
def _enable_api_auth_bypass_in_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """.env の認証設定に依存せず ``vanguard.main`` 経由の API テストを通す."""
    monkeypatch.setattr(
        "vanguard.middleware.auth.settings_app_auth",
        AppAuthSettings.model_validate(
            {
                "VANGUARD_INTERNAL_AUTH_SECRET": "",
                "VANGUARD_AUTH_BYPASS": True,
            },
        ),
    )


@pytest.fixture(autouse=True)
def _reset_prediction_service_module_state(
    request: pytest.FixtureRequest,
) -> Iterator[None]:
    """prediction_service / inference_engine のモジュール級状態をテスト間で共有しない."""
    fspath = getattr(request.node, "fspath", None)
    if fspath is not None and "tests/integration" in str(fspath):
        yield
        return

    prediction_service.reset_module_state_for_tests()
    inference_engine.invalidate_cache()
    yield
    prediction_service.reset_module_state_for_tests()
    inference_engine.invalidate_cache()


@pytest.fixture(autouse=True)
def _isolate_meta_live_models(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[None]:
    """開発ホストの Meta live 成果物があってもユニットテストを CI 同等にする.

    ``meta_inference_engine`` のモデルディレクトリのみ空パスへ差し替える。
    ``VANGUARD_MODELS_DIR`` 自体は触らない (Stage1 推論・integration 回帰と共有しない)。
    実 Meta live を使うテストは環境変数 ``VANGUARD_TEST_USE_DEPLOYED_META_MODELS=1`` で隔離を無効化する。
    """
    if os.environ.get("VANGUARD_TEST_USE_DEPLOYED_META_MODELS") == "1":
        yield
        invalidate_meta_inference_cache()
        return

    fspath = getattr(request.node, "fspath", None)
    if fspath is not None and "tests/integration" in str(fspath):
        yield
        invalidate_meta_inference_cache()
        return

    empty_models = tmp_path / "models_without_meta_live"
    empty_models.mkdir()
    monkeypatch.setattr(
        "vanguard.services.meta_inference_engine._resolve_models_dir",
        lambda: empty_models,
    )
    invalidate_meta_inference_cache()
    yield
    invalidate_meta_inference_cache()


def patch_portfolio_params(monkeypatch: pytest.MonkeyPatch, params: PortfolioParams) -> None:
    """_load_portfolio_params が TOML 再読込せず注入値を返すよう固定する."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", params)
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache_key", None)
