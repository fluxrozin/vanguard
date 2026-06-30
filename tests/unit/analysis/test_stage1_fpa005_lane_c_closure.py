"""stage1_fpa005_lane_c_closure のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.stage1_fpa005_lane_c_closure import (
    build_lane_c_resolutions,
    export_lane_c_closure,
    lane_c_resolution_to_dict,
)
from vanguard.analysis.u4_plus_trial_presets_performance_audit import _collect_u4_plus_trial_slot_frames
from vanguard.analysis.u4_production_lineup_audit import U4_PRODUCTION_LINEUP_SLOTS


def test_lane_c_resolution_to_dict_roundtrip() -> None:
    """LaneCResolution の dict 変換に必須キーが含まれること."""
    resolutions = build_lane_c_resolutions()
    first = lane_c_resolution_to_dict(resolutions[0])
    assert first["preset_key"] == "standard"
    assert first["status"] in {"closed", "escalated"}
    assert "resolution_summary" in first


def test_build_lane_c_resolutions_has_five_presets() -> None:
    """レーン C は 5 系すべての完走記録を返すこと."""
    resolutions = build_lane_c_resolutions()
    keys = {item.preset_key for item in resolutions}
    assert keys == {"standard", "steady", "l4_participation", "focus", "defensive"}


def test_defensive_lane_c_is_escalated_for_roi() -> None:
    """別券種は購入率は解消・ROI は PATB-4 へエスカレーションであること."""
    resolutions = build_lane_c_resolutions()
    defensive = next(r for r in resolutions if r.preset_key == "defensive")
    assert defensive.status == "escalated"
    assert defensive.resolved_metrics.get("purchase_rate_lane_c") == "closed"
    assert defensive.resolved_metrics.get("roi_lane_c") == "escalated"


def test_export_lane_c_closure_writes_json(tmp_path: Path, mocker: MockerFixture) -> None:
    """export が JSON を書き出し lane_c_verdict を含むこと."""
    out = tmp_path / "lane_c.json"
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_c_closure.build_lane_c_closure_artifact",
        return_value={
            "lane_c_verdict": "closed_with_escalation",
            "resolutions": [{"preset_key": "standard"}] * 5,
        },
    )
    path = export_lane_c_closure(output_json=out)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["lane_c_verdict"] == "closed_with_escalation"
    assert len(payload["resolutions"]) == 5


def test_u4_plus_trial_standard_routes_to_steady(mocker: MockerFixture) -> None:
    """u4_plus_trial の標準スロットが堅実収集へ委譲されること."""
    steady_frame = pd.DataFrame({"race_id": ["1"]})
    mock_steady = mocker.patch(
        "vanguard.analysis.u4_plus_trial_presets_performance_audit._collect_steady_slot_frames",
        return_value=(steady_frame, pd.DataFrame(), {}, MagicMock()),
    )
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")
    _collect_u4_plus_trial_slot_frames(
        standard_slot,
        window_to_path={},
        base_params=MagicMock(),
        settlement_supplements=None,
        cfg=MagicMock(),
        remediation=None,
        params_toml=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
    )
    mock_steady.assert_called_once()


def test_u4_plus_trial_l4_uses_manifest_hybrid(mocker: MockerFixture) -> None:
    """機会最大スロットが manifest hybrid を参照すること."""
    hybrid = Path("artifacts/monitoring/test_hybrid.json")
    mocker.patch(
        "vanguard.services.preset_trial_runtime.resolve_l4_participation_hybrid_json",
        return_value=hybrid,
    )
    mock_collect = mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation._collect_l4_hybrid_gated_standard",
        return_value=pd.DataFrame(),
    )
    from vanguard.analysis.u4_plus_trial_presets_performance_audit import U4_PLUS_TRIAL_SLOTS

    l4_slot = next(s for s in U4_PLUS_TRIAL_SLOTS if s.key == "l4_participation")
    _collect_u4_plus_trial_slot_frames(
        l4_slot,
        window_to_path={},
        base_params=MagicMock(),
        settlement_supplements=None,
        cfg=MagicMock(),
        remediation=None,
        params_toml=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
    )
    mock_collect.assert_called_once_with(l4_hybrid_json=hybrid)
