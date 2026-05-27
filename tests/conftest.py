"""pytest 共通フィクスチャ."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.services import prediction_service


@pytest.fixture(autouse=True)
def _reset_prediction_portfolio_params_cache() -> Iterator[None]:
    """テスト間で prediction_service のポートフォリオ params キャッシュを共有しない."""
    prediction_service.invalidate_portfolio_params_cache()
    yield
    prediction_service.invalidate_portfolio_params_cache()


def patch_portfolio_params(monkeypatch: pytest.MonkeyPatch, params: PortfolioParams) -> None:
    """_load_portfolio_params が TOML 再読込せず注入値を返すよう固定する."""
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache", params)
    monkeypatch.setattr(prediction_service, "_portfolio_params_cache_key", None)
