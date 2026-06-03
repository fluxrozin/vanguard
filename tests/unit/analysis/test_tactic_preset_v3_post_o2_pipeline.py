"""Post-O2 pipeline drift 調査のユニットテスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from vanguard.analysis.tactic_preset_v3_o2_drift_analysis import PresetDriftRow
from vanguard.analysis.tactic_preset_v3_post_o2_pipeline_investigation import (
    build_pipeline_root_causes,
    compare_standard_params_surface,
)


def test_compare_standard_params_surface_tracks_b0(tmp_path: Path) -> None:
    """extract_standard_surface が B_0 overlay を反映する."""
    from vanguard.analysis.portfolio_simulator import PortfolioParams

    base = PortfolioParams(max_bet_per_race=5000)
    rows = compare_standard_params_surface(base=base)
    b0_row = next(r for r in rows if r["field"] == "single_race_max_bet_per_race")
    assert b0_row["changed"] is True
    assert b0_row["standard_surface_value"] == "5000"


def test_build_pipeline_root_causes_flags_standard_drift() -> None:
    """standard -67% 級の drift で RC-01 が primary になる."""
    cross = [
        {
            "v2_key": "standard",
            "v3_key": "standard",
            "mapping_note": "",
            "v2_n_bets": 5393,
            "v3_n_bets": 1778,
            "n_bets_rel_delta_pct": -67.0,
            "v2_hit_rate": 0.0,
            "v3_hit_rate": 0.0,
            "hit_rate_abs_delta": 0.0,
            "v2_roi": 0.0,
            "v3_roi": 0.0,
            "roi_abs_delta": 0.0,
        },
    ]
    causes = build_pipeline_root_causes(
        cross_preset_drift=cast(list[PresetDriftRow], cross),
        standard_rel_delta_pct=-67.0,
        v2_meta=None,
        v3_meta=None,
    )
    assert any(c["id"] == "RC-01" and c["severity"] == "primary" for c in causes)


def test_pipeline_investigation_reads_existing_artifacts() -> None:
    """既存 monitoring artifact から調査 JSON を生成できる."""
    v3_path = Path("artifacts/monitoring/preset_backtest_milp.json")
    v2_path = Path("artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json")
    params = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
    if not (v3_path.is_file() and v2_path.is_file() and params.is_file()):
        return

    from vanguard.analysis.tactic_preset_v3_post_o2_pipeline_investigation import (
        build_tactic_preset_v3_post_o2_pipeline_investigation_artifact,
    )

    artifact = build_tactic_preset_v3_post_o2_pipeline_investigation_artifact(
        params_toml=params,
        v3_artifact_path=v3_path,
        v2_baseline_path=v2_path,
    )
    assert artifact.standard_n_bets_rel_delta_pct is not None
    assert len(artifact.root_causes) >= 2
    from dataclasses import asdict

    payload = asdict(artifact)
    assert payload["approach"] == "tactic_preset_v3_post_o2_pipeline"
