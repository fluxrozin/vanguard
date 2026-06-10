"""Release B テスト用: 本番 portfolio TOML の SHA256 補助."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

PRODUCTION_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
DRY_RUN_ACTIVATION_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")


def production_toml_sha256() -> str:
    """現行 best_portfolio_config.toml の SHA256 を返す."""
    if not PRODUCTION_TOML.is_file():
        pytest.skip(f"missing {PRODUCTION_TOML}")
    return hashlib.sha256(PRODUCTION_TOML.read_bytes()).hexdigest()


def dry_run_activation_json_with_current_toml() -> dict[str, Any]:
    """activation evidence を読み、本番 TOML SHA256 を現行値に合わせる."""
    if not DRY_RUN_ACTIVATION_JSON.is_file():
        pytest.skip(f"missing {DRY_RUN_ACTIVATION_JSON}")
    data: dict[str, Any] = json.loads(DRY_RUN_ACTIVATION_JSON.read_text(encoding="utf-8"))
    unchanged = data.get("production_unchanged")
    if isinstance(unchanged, dict):
        unchanged["production_toml_sha256"] = production_toml_sha256()
    else:
        data["production_unchanged"] = {"production_toml_sha256": production_toml_sha256()}
    return data
