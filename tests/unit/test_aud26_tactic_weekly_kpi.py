"""AUD-26 戦術影 TOML 生成の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.aud26_tactic_weekly_kpi import write_tactic_shadow_toml
from vanguard.analysis.portfolio_simulator import load_params_from_toml


def test_write_tactic_shadow_toml_changes_weights(tmp_path: Path) -> None:
    base = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not base.is_file():
        return
    out = tmp_path / "focus.toml"
    write_tactic_shadow_toml(base_toml=base, tactic="focus", out_path=out)
    assert out.is_file()
    base_params = load_params_from_toml(base)
    focus_params = load_params_from_toml(out, use_default_budget_profile=False)
    assert focus_params.w_win != base_params.w_win
