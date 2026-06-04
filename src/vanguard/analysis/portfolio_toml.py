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


def resolve_runtime_path(path: Path) -> Path:
    """runtime 用相対パスを cwd 基準で絶対化する (Docker /app 想定)."""
    if path.is_absolute():
        return path.resolve()
    return (Path.cwd() / path).resolve()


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
    """PRO 設定 commit 先 TOML を読む (tomli_w 出力または従来の JSON 値行形式)."""
    resolved = resolve_runtime_path(override_path)
    if not resolved.is_file():
        return {}
    try:
        with resolved.open("rb") as handle:
            parsed = tomllib.load(handle)
        if isinstance(parsed, dict):
            return dict(parsed)
    except tomllib.TOMLDecodeError:
        pass
    raw: dict[str, Any] = {}
    for line in resolved.read_text(encoding="utf-8").splitlines():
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
    resolved_override = resolve_runtime_path(override_path)
    overrides = load_runtime_override_dict(resolved_override)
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


RUNTIME_OVERRIDE_EXTRA_KEYS: frozenset[str] = frozenset(
    {
        "temporary_bet_size_scale",
        "temporary_guardrail_until",
    }
)


def runtime_override_delta_from_effective(
    effective: dict[str, Any],
    *,
    budget_base: dict[str, Any],
) -> dict[str, Any]:
    """予算正本との差分のみを runtime override として永続化する dict を返す."""
    persist_keys = set(BUDGET_PROFILE_TOML_KEYS) | RUNTIME_OVERRIDE_EXTRA_KEYS
    delta: dict[str, Any] = {}
    for key in persist_keys:
        if key not in effective:
            continue
        if effective.get(key) != budget_base.get(key):
            delta[key] = effective[key]
    return delta


def load_budget_profile_base_dict() -> dict[str, Any]:
    """runtime override を含まない予算正本 dict を返す."""
    bpath = budget_profile_toml_path()
    if not bpath.is_file():
        return {}
    return _load_toml_file(bpath)


def budget_profile_base_max_bet_per_race() -> int:
    """予算正本の max_bet_per_race (override なし). 無いとき 5000."""
    base = load_budget_profile_base_dict()
    return int(base.get("max_bet_per_race", 5000))


def budget_profile_base_max_bet_per_day() -> int:
    """予算正本の max_bet_per_day (override なし). 無いとき 180_000."""
    base = load_budget_profile_base_dict()
    return int(base.get("max_bet_per_day", 180_000))


def scale_budget_profile_cap(
    *,
    cap: int,
    base_total: int,
    effective_total: int,
) -> int:
    """正本 cap を有効予算 (PRO 設定) への変更比率でスケールする."""
    if cap <= 0:
        return cap
    if base_total <= 0:
        return cap
    scaled = max(100, round(cap * effective_total / base_total))
    if effective_total > 0:
        return min(scaled, effective_total)
    return scaled


def overlay_effective_budget_on_params(
    params: Any,
    *,
    override_path: Path | None = None,
) -> Any:
    """PortfolioParams に runtime override (active_overrides.toml) を必ず上書き適用する."""
    from vanguard.analysis.portfolio_simulator import PortfolioParams

    if override_path is None:
        from vanguard.config import settings_api

        override_path = settings_api.portfolio_runtime_override_path

    effective = load_effective_budget_dict(override_path=override_path)
    if not effective:
        return params

    updates: dict[str, Any] = {}
    for key in BUDGET_PROFILE_TOML_KEYS:
        if key in effective:
            updates[key] = effective[key]
    if not updates:
        return params
    merged = {**params.model_dump(), **updates}
    return PortfolioParams.model_validate(merged)
