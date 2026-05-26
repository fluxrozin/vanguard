"""PortfolioParams 用 TOML の解決・予算正本のマージ."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path
from typing import Any

# `configs/portfolio/budget_profile_5000_180000.toml` 由来とみなし、
# 実験 TOML に同一キーが含まれても本側が優先されるトップレベルキー。
# (fixed / kelly / staking は最適化実験用に実験側へ逃がす場合、ここに含めない。)
BUDGET_PROFILE_TOML_KEYS: frozenset[str] = frozenset(
    {
        "max_bet_per_race",
        "max_bet_per_day",
        "max_tickets_per_race_per_type",
        "fixed_bet_amount",
        "staking_mode",
        "kelly_fraction",
        "kelly_bankroll",
        "kelly_max_bet_per_ticket",
        "grade_special",
    }
)


def budget_profile_toml_path() -> Path:
    """予算正本 TOML の解決 (カレントが REPO ルート想定. 無い場合 __file__ 相対)."""
    cwd = Path.cwd() / "configs" / "portfolio" / "budget_profile_5000_180000.toml"
    if cwd.is_file():
        return cwd.resolve()
    # src/vanguard/analysis/portfolio_toml.py -> REPO: parent x4
    here = Path(__file__).resolve().parent.parent.parent.parent
    p = here / "configs" / "portfolio" / "budget_profile_5000_180000.toml"
    return p.resolve()


def _load_toml_file(path: Path) -> dict[str, Any]:
    with path.open("rb") as f:
        return tomllib.load(f)


def merge_toml_experiment_with_budget(
    toml_from_budget: dict[str, Any],
    toml_from_experiment: dict[str, Any],
) -> dict[str, Any]:
    """予算正本 (budget) 優先で、実験 (experiment) から BUDGET_PROFILE_TOML_KEYS 以外を重ね合わせる."""
    exp_nob = {k: v for k, v in toml_from_experiment.items() if k not in BUDGET_PROFILE_TOML_KEYS}
    budget_slice = {k: toml_from_budget[k] for k in BUDGET_PROFILE_TOML_KEYS if k in toml_from_budget}
    return {**exp_nob, **budget_slice}


def load_toml_merged(
    experiment_path: Path,
    budget_path: Path,
) -> dict[str, Any]:
    """2 TOML を正本付きで結合 (同一キーは予算正本)."""
    return merge_toml_experiment_with_budget(_load_toml_file(budget_path), _load_toml_file(experiment_path))


def load_runtime_override_dict(override_path: Path) -> dict[str, Any]:
    """PRO 設定 commit 先 TOML (JSON 値行形式) を読む."""
    if not override_path.is_file():
        return {}
    raw: dict[str, Any] = {}
    for line in override_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        try:
            raw[key] = json.loads(value)
        except json.JSONDecodeError:
            raw[key] = value
    return raw


def load_effective_budget_dict(
    *,
    budget_path: Path | None = None,
    override_path: Path | None = None,
) -> dict[str, Any]:
    """予算正本 TOML に runtime override をシャローマージした dict を返す."""
    bpath = budget_path or budget_profile_toml_path()
    profile: dict[str, Any] = _load_toml_file(bpath) if bpath.is_file() else {}
    if override_path is None:
        return profile
    overrides = load_runtime_override_dict(override_path)
    if not overrides:
        return profile
    return {**profile, **overrides}


def merge_experiment_with_effective_budget(
    experiment: dict[str, Any],
    *,
    budget_path: Path | None = None,
    override_path: Path | None = None,
) -> dict[str, Any]:
    """実験 TOML dict に有効予算 (正本 + runtime override) をマージする."""
    effective = load_effective_budget_dict(budget_path=budget_path, override_path=override_path)
    return merge_toml_experiment_with_budget(effective, experiment)
