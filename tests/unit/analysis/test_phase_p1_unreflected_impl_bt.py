"""P1 AUD-6〜10 未反映実装 BT の単体テスト."""

from __future__ import annotations

from pathlib import Path

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_p1_unreflected_impl_bt import (
    P1_VARIANTS,
    _params_snapshot,
    render_phase_p1_markdown,
    resolve_variant_params,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml


def test_p1_variants_cover_aud_6_through_10() -> None:
    """AUD-6〜10 がすべて定義されていること."""
    ids = {spec.aud_id for spec in P1_VARIANTS}
    assert ids == {"AUD-6", "AUD-7", "AUD-8", "AUD-9", "AUD-10"}


def test_resolve_variant_params_kelly_quarter() -> None:
    """AUD-6 Shadow が ¼ Kelly になること."""
    spec = next(s for s in P1_VARIANTS if s.aud_id == "AUD-6")
    params = resolve_variant_params(spec)
    assert params.kelly_fraction == 0.25


def test_resolve_variant_params_zone_filter() -> None:
    """AUD-7 Shadow が zone_filter 有効になること."""
    spec = next(s for s in P1_VARIANTS if s.aud_id == "AUD-7")
    params = resolve_variant_params(spec)
    assert params.zone_filter_enabled is True


def test_resolve_variant_params_firm_bounded() -> None:
    """AUD-8 firm_bounded TOML に doctrine_alpha=0.1 が記録されていること."""
    import tomllib

    spec = next(s for s in P1_VARIANTS if s.aud_id == "AUD-8")
    assert spec.params_toml.is_file()
    with spec.params_toml.open("rb") as handle:
        payload = tomllib.load(handle)
    assert payload.get("doctrine_alpha") == 0.1


def test_baseline_prod_kelly_eighth() -> None:
    """本番相当 baseline が ⅛ Kelly であること."""
    params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    assert params.kelly_fraction == 0.125


def test_render_phase_p1_markdown_includes_variants() -> None:
    """Markdown に variant 表が含まれること."""
    md = render_phase_p1_markdown(
        {
            "generated_at": "2026-06-08",
            "bt_status": "COMPLETE",
            "baseline": {"standard_combined_roi_pct": 121.3, "output_path": "x.json"},
            "variants": [
                {
                    "aud_id": "AUD-6",
                    "feature": "quarter_kelly",
                    "prod_state": "a",
                    "variant_state": "b",
                    "verdict": "BT_COMPLETE",
                    "bt": {"standard_combined_roi_pct": 130.0},
                    "delta_vs_baseline_std_roi_pp": 8.7,
                }
            ],
            "notes": ["note"],
        }
    )
    assert "AUD-6" in md
    assert "BT_COMPLETE" in md


def test_zone_filter_shadow_toml_exists() -> None:
    """zone_filter Shadow TOML が存在すること."""
    path = Path("configs/portfolio/budget_profile_5000_180000_shadow_zone_filter.toml")
    assert path.is_file()


def test_params_snapshot_keys() -> None:
    """params_snapshot が主要キーを返すこと."""
    params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    snap = _params_snapshot(params)
    assert "kelly_fraction" in snap
    assert snap["zone_filter_enabled"] is False
