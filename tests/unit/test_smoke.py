"""最低限のテスト検出用スモークテスト."""

import vanguard


def test_smoke() -> None:
    """pytest の収集が 0 件にならないことと vanguard パッケージが import できることを保証する."""
    assert vanguard.hello() == "Hello from vanguard!"
