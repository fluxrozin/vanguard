"""smoke_multi_user_cutover の単体テスト."""

from __future__ import annotations

from pytest_mock import MockerFixture
from scripts.smoke_multi_user_cutover import run_smoke


def test_run_smoke_all_pass(mocker: MockerFixture) -> None:
    """health 200 / API 401 / internal 401 / frontend login redirect / frontend API 401."""
    mocker.patch(
        "scripts.smoke_multi_user_cutover._fetch_status",
        side_effect=[
            (200, ""),
            (401, ""),
            (401, ""),
            (307, "/login?callbackUrl=%2Fpro"),
            (401, ""),
        ],
    )
    results = run_smoke(api_base="http://api.test", frontend_base="http://front.test")
    assert all(item.passed for item in results)
    assert len(results) == 5


def test_run_smoke_api_only(mocker: MockerFixture) -> None:
    """--api-only 相当ではフロントチェックを省略."""
    mocker.patch(
        "scripts.smoke_multi_user_cutover._fetch_status",
        side_effect=[(200, ""), (401, ""), (401, "")],
    )
    results = run_smoke(api_base="http://api.test", frontend_base=None)
    assert len(results) == 3
    assert all(item.passed for item in results)
