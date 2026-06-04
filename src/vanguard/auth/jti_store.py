"""HMAC トークン ``jti`` のリプレイ防止ストア (プロセス内 / ファイル)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from threading import Lock
from typing import Any

from vanguard.auth.errors import AuthTokenError

_MEMORY_CACHE: dict[str, int] = {}
_MEMORY_LOCK = Lock()
_MAX_MEMORY_ENTRIES = 10_000

_FILE_LOCK = Lock()


def _prune_memory(*, now: int) -> None:
    expired = [jti for jti, exp in _MEMORY_CACHE.items() if exp < now]
    for jti in expired:
        del _MEMORY_CACHE[jti]
    while len(_MEMORY_CACHE) > _MAX_MEMORY_ENTRIES:
        oldest = next(iter(_MEMORY_CACHE))
        del _MEMORY_CACHE[oldest]


def _consume_memory(jti: str, exp: int) -> None:
    with _MEMORY_LOCK:
        _prune_memory(now=int(time.time()))
        if jti in _MEMORY_CACHE:
            msg = "トークンリプレイ"
            raise AuthTokenError(msg)
        _MEMORY_CACHE[jti] = exp


def _load_file_store(path: Path) -> dict[str, int]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    store: dict[str, int] = {}
    for key, value in raw.items():
        if isinstance(key, str) and isinstance(value, int):
            store[key] = value
    return store


def _save_file_store(path: Path, store: dict[str, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(store, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def _consume_file(jti: str, exp: int, path: Path) -> None:
    now = int(time.time())
    with _FILE_LOCK:
        store = _load_file_store(path)
        store = {k: v for k, v in store.items() if v >= now}
        if jti in store:
            msg = "トークンリプレイ"
            raise AuthTokenError(msg)
        store[jti] = exp
        _save_file_store(path, store)


def consume_jti(jti: str, exp: int, *, store_path: Path | None) -> None:
    """``jti`` を一回限り消費する。``store_path`` 指定時はファイルでワーカー間共有する."""
    if store_path is None:
        _consume_memory(jti, exp)
        return
    _consume_file(jti, exp, store_path.resolve())


def reset_jti_stores_for_tests() -> None:
    """テスト用: メモリキャッシュを空にする."""
    with _MEMORY_LOCK:
        _MEMORY_CACHE.clear()


def file_store_snapshot(path: Path) -> dict[str, Any]:
    """テスト用: ファイルストアの内容を返す."""
    return dict(_load_file_store(path.resolve()))
