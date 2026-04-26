"""DatabaseSettings の DATABASE_URL 解釈."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from vanguard.config import DatabaseSettings, _parse_database_url


def _database_settings_from_env_file(env_file: Path) -> DatabaseSettings:
    """`.env` を読み、``DatabaseSettings`` の URL マージ規則に近い形で検証する."""
    d: dict[str, Any] = {}
    url = ""
    for line in env_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("DATABASE_URL=") or s.startswith("VANGUARD_DATABASE_URL="):
            prefix = "DATABASE_URL=" if s.startswith("DATABASE_URL=") else "VANGUARD_DATABASE_URL="
            url = s[len(prefix) :].strip().strip('"').strip("'")
            continue
        if "=" in s:
            k, _, v = s.partition("=")
            d[k.strip()] = v.strip().strip('"').strip("'")
    if not url:
        msg = f"DATABASE_URL missing in {env_file}"
        raise ValueError(msg)
    d.update(_parse_database_url(url))
    return DatabaseSettings.model_validate(d)


def test_parse_database_url_basic() -> None:
    p = _parse_database_url("postgresql://user:secret@dbhost:15432/mydb")
    assert p["DB_HOST"] == "dbhost"
    assert p["DB_PORT"] == 15432
    assert p["DB_NAME"] == "mydb"
    assert p["DB_USER"] == "user"
    assert p["DB_PASSWORD"] == "secret"


def test_parse_database_url_decodes_password() -> None:
    p = _parse_database_url("postgresql://u:p%40x%3Ay@127.0.0.1:5432/db")
    assert p["DB_PASSWORD"] == "p@x:y"


def test_parse_database_url_psycopg2_scheme() -> None:
    p = _parse_database_url("postgresql+psycopg2://a:b@localhost/db")
    assert p["DB_HOST"] == "localhost"
    assert p["DB_PORT"] == 5432
    assert p["DB_NAME"] == "db"


def test_parse_database_url_rejects_non_postgres() -> None:
    with pytest.raises(ValueError, match="postgresql://"):
        _parse_database_url("mysql://localhost/db")


def _clear_db_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """CI やシェルの `DB_*` / `DATABASE_URL` が残っていると `model_validate` が上書きするため除去する."""
    for key in (
        "DATABASE_URL",
        "VANGUARD_DATABASE_URL",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
    ):
        monkeypatch.delenv(key, raising=False)


def test_database_settings_from_env_file_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    env_path = tmp_path / ".env"
    env_path.write_text(
        "DATABASE_URL=postgresql://envuser:envpass@envhost:16000/envdb\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    s = _database_settings_from_env_file(env_path)
    assert s.host == "envhost"
    assert s.port == 16000
    assert s.name == "envdb"
    assert s.user == "envuser"
    assert s.password == "envpass"
    assert "envhost" in s.dsn


def test_database_settings_url_overrides_db_host(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_db_env(monkeypatch)
    env_path = tmp_path / ".env"
    env_path.write_text(
        "DB_HOST=ignored\n"
        "DB_PORT=5432\n"
        "DB_NAME=ignoreddb\n"
        "DB_USER=u\n"
        "DB_PASSWORD=p\n"
        "DATABASE_URL=postgresql://uu:pp@realhost:5555/realdb\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    s = _database_settings_from_env_file(env_path)
    assert s.host == "realhost"
    assert s.port == 5555
    assert s.name == "realdb"
    assert s.user == "uu"
    assert s.password == "pp"
