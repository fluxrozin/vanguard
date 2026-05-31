"""pytest 共通フィクスチャ."""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.auth.context import DevBypassUser
from vanguard.config import AppAuthSettings
from vanguard.services import prediction_service
from vanguard.services.meta_inference_engine import invalidate_cache as invalidate_meta_inference_cache

TEST_USER_ID = DevBypassUser().user_id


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
def _reset_prediction_portfolio_params_cache() -> Iterator[None]:
    """テスト間で prediction_service のポートフォリオ params キャッシュを共有しない."""
    prediction_service.invalidate_portfolio_params_cache()
    yield
    prediction_service.invalidate_portfolio_params_cache()


@pytest.fixture(autouse=True)
def _reset_prediction_memory_cache() -> Iterator[None]:
    """テスト間で prediction_service の PRO 予測メモリキャッシュを共有しない."""
    prediction_service.clear_prediction_cache()
    yield
    prediction_service.clear_prediction_cache()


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
