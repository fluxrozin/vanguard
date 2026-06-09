"""Phase T ローカル artifact / DB 依存テストの skip 補助."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from vanguard.exceptions import DbConnectionError


def skip_unless_oof_csv(path: Path) -> None:
    """promoted full OOF が無い環境(CI 等)ではテストを skip する."""
    if not path.is_file():
        pytest.skip(f"OOF CSV なし: {path}")


def skip_unless_preflight_ok(result: dict[str, object]) -> None:
    """preflight が ok でない環境ではテストを skip する."""
    if result.get("ok") is True:
        return
    violations = result.get("violations")
    if isinstance(violations, list) and violations:
        pytest.skip("; ".join(str(item) for item in violations))
    pytest.skip("preflight 前提未充足")


def run_with_db_skip[T](action: Callable[[], T]) -> T:
    """DB 接続が無い環境では skip する."""
    try:
        return action()
    except DbConnectionError as exc:
        pytest.skip(f"DB 接続不可: {exc}")
