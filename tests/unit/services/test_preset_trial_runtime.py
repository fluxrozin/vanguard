"""preset_trial_runtime のユニットテスト."""

from __future__ import annotations

import pytest

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.services.preset_trial_runtime import (
    TrialPresetNotEnabledError,
    assert_trial_preset_allowed,
    is_trial_preset_key,
    resolve_trial_preset_portfolio_params,
)


def test_is_trial_preset_key() -> None:
    assert is_trial_preset_key("steady") is True
    assert is_trial_preset_key("l4_participation") is True
    assert is_trial_preset_key("focus") is False
    assert is_trial_preset_key(None) is False


def test_assert_trial_preset_allowed_rejects_when_api_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.preset_trial_runtime.is_trial_preset_api_enabled",
        lambda: False,
    )
    with pytest.raises(TrialPresetNotEnabledError):
        assert_trial_preset_allowed("steady")


def test_resolve_steady_params_differs_from_base(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.preset_trial_runtime.is_trial_preset_api_enabled",
        lambda: True,
    )
    base = load_params_from_toml(DEFAULT_PARAMS_TOML)
    resolved = resolve_trial_preset_portfolio_params(base, "steady")
    assert resolved is not base
    assert resolved.single_race_selector_mode in {"greedy", "milp"}


def test_resolve_l4_participation_uses_milp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "vanguard.services.preset_trial_runtime.is_trial_preset_api_enabled",
        lambda: True,
    )
    base = load_params_from_toml(DEFAULT_PARAMS_TOML)
    resolved = resolve_trial_preset_portfolio_params(base, "l4_participation")
    assert resolved.single_race_selector_mode == "milp"
