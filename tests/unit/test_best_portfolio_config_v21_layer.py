"""本番 `best_portfolio_config.toml` の v2.1 層和(0.7:0.3)整合."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.bet_type_budget_caps import normalize_portfolio_weights
from vanguard.analysis.portfolio_simulator import load_params_from_toml

_PRIMARY_FOUR: tuple[str, str, str, str] = ("exacta", "show", "trio", "wide")
_NON_FOUR: tuple[str, str, str, str] = ("win", "quinella", "frame_quinella", "trifecta")


def test_best_portfolio_toml_normalized_weights_sum_to_one() -> None:
    """Phase T U 昇格後 best TOML を正規化すると券種重み合計が 1 であること."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not path.is_file():
        pytest.skip("best_portfolio_config.toml が無い")
    p = load_params_from_toml(path, use_default_budget_profile=True)
    normalized = normalize_portfolio_weights(p)
    assert sum(normalized.values()) == pytest.approx(1.0, rel=0.0, abs=1e-6)


def test_legacy_best_portfolio_toml_v21_layer_raw_sums_7_3() -> None:
    """昇格前 TOML (.bak) の生 w: 主軸4:非主軸4 = 0.7:0.3 (future-work-track §4.4.3)."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml.pre_phase_t_u_promotion.bak")
    if not path.is_file():
        pytest.skip("pre_phase_t_u_promotion.bak が無い")
    p = load_params_from_toml(path, use_default_budget_profile=True)
    s_primary = sum(getattr(p, f"w_{b}") for b in _PRIMARY_FOUR)
    s_non = sum(getattr(p, f"w_{b}") for b in _NON_FOUR)
    assert s_primary + s_non == pytest.approx(1.0, rel=0.0, abs=1e-6)
    assert s_primary == pytest.approx(0.7, rel=0.0, abs=1e-5)
    assert s_non == pytest.approx(0.3, rel=0.0, abs=1e-5)
