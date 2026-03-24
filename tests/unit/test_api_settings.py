"""API 設定(ApiSettings)のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.config import ApiSettings


@pytest.fixture
def clear_cors_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VANGUARD_CORS_EXTRA_ORIGINS", raising=False)


@pytest.mark.usefixtures("clear_cors_env")
def test_cors_allow_origins_extra_default() -> None:
    s = ApiSettings()  # type: ignore[call-arg]
    assert s.cors_allow_origins_extra() == []


def test_cors_allow_origins_extra_parsed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "VANGUARD_CORS_EXTRA_ORIGINS",
        "https://keiba-lab.com, https://example.com ",
    )
    s = ApiSettings()  # type: ignore[call-arg]
    assert s.cors_allow_origins_extra() == [
        "https://keiba-lab.com",
        "https://example.com",
    ]
