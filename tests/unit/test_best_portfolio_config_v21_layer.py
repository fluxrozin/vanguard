"""本番 `best_portfolio_config.toml` の v2.1 層和(0.7:0.3)整合."""

from __future__ import annotations

from pathlib import Path

import pytest

from vanguard.analysis.portfolio_simulator import load_params_from_toml

_PRIMARY_FOUR: tuple[str, str, str, str] = ("exacta", "show", "trio", "wide")
_NON_FOUR: tuple[str, str, str, str] = ("win", "quinella", "frame_quinella", "trifecta")


def test_best_portfolio_toml_v21_layer_raw_sums_7_3() -> None:
    """TOML 上の生 w: 主軸4和:非主軸4和 = 0.7:0.3 であること (future-work-track §4.4.3)."""
    path = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not path.is_file():
        pytest.skip("best_portfolio_config.toml が無い")
    p = load_params_from_toml(path, use_default_budget_profile=True)
    s_primary = sum(getattr(p, f"w_{b}") for b in _PRIMARY_FOUR)
    s_non = sum(getattr(p, f"w_{b}") for b in _NON_FOUR)
    assert s_primary + s_non == pytest.approx(1.0, rel=0.0, abs=1e-6)
    assert s_primary == pytest.approx(0.7, rel=0.0, abs=1e-5)
    assert s_non == pytest.approx(0.3, rel=0.0, abs=1e-5)
