"""pytest 共通フィクスチャ."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.auth.context import DevBypassUser
from vanguard.config import AppAuthSettings
from vanguard.services import prediction_service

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


def patch_portfolio_params(monkeypatch: pytest.MonkeyPatch, params: PortfolioParams) -> None:
    """_load_portfolio_params が TOML 再読込せず注入値を返すよう固定する."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", params)
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache_key", None)
