"""PortfolioParams 用 TOML の解決・予算正本のマージ."""

from __future__ import annotations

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
