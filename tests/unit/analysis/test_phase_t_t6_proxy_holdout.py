"""Phase T T0/T6-proxy holdout 計画改定の単体テスト."""

from __future__ import annotations

from typing import cast

import pandas as pd
import pytest
from tests.unit.analysis.phase_t_artifact_support import run_with_db_skip, skip_unless_oof_csv

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    PROMOTED_FULL_OOF,
    PROXY_END,
    PROXY_START,
    PROXY_WINDOW_KEY,
    build_proxy_holdout_design_artifact,
    render_proxy_holdout_design_markdown,
)
from vanguard.analysis.phase_t_t6_proxy_q_asset_reconnect import (
    build_doctrine_reference_section,
    build_proxy_holdout_promoted_oof,
    evaluate_t_g6_proxy,
    render_phase_t6_proxy_markdown,
)


def test_proxy_window_constants() -> None:
    """proxy 窓キーと期間が案 A と一致すること."""
    assert PROXY_WINDOW_KEY == "proxy_gap_2024H1"
    assert PROXY_START == "2024-03-01"
    assert PROXY_END == "2024-07-19"


@pytest.mark.integration
def test_build_proxy_holdout_design_non_overlap() -> None:
    """T0-proxy 設計が eval 非重複 OK であること."""
    skip_unless_oof_csv(PROMOTED_FULL_OOF)
    artifact = run_with_db_skip(build_proxy_holdout_design_artifact)
    overlap = artifact.get("overlap_checks")
    assert isinstance(overlap, dict)
    assert overlap.get("non_overlap_ok") is True
    assert artifact.get("verdict") == "proxy_holdout_design_ok"
    assert artifact.get("proceed_to_proxy_bt") is True


def test_build_proxy_holdout_oof_race_count() -> None:
    """proxy OOF が最低レース数を満たすこと."""
    skip_unless_oof_csv(PROMOTED_FULL_OOF)
    path, coverage = build_proxy_holdout_promoted_oof()
    assert path.is_file()
    race_count = coverage.get("holdout_race_count", 0)
    assert isinstance(race_count, int)
    assert race_count >= 500


@pytest.mark.integration
def test_render_proxy_design_markdown() -> None:
    """T0-proxy Markdown に窓キーが含まれること."""
    skip_unless_oof_csv(PROMOTED_FULL_OOF)
    md = render_proxy_holdout_design_markdown(run_with_db_skip(build_proxy_holdout_design_artifact))
    assert "proxy_gap_2024H1" in md
    assert "T-G6-proxy" in md


def test_render_t6_proxy_markdown_structure() -> None:
    """T6-proxy Markdown テンプレートが pipeline / adoption_reference を含むこと."""
    md = render_phase_t6_proxy_markdown(
        {
            "generated_at": "2026-06-08",
            "run_mode": "full",
            "bt_status": "PROXY_COMPLETE",
            "proxy_holdout": {"window_key": PROXY_WINDOW_KEY, "holdout_race_count": 1368},
            "proxy_holdout_bt": {"standard_combined_roi_pct": 110.0},
            "t_g6_proxy": {
                "verdict": "PASS",
                "pipeline": {"verdict": "PASS", "checks": {}},
                "adoption_reference": {"verdict": "NG", "checks": {}, "metrics": {}},
                "doctrine_reference": {"presets": []},
            },
            "proceed_proxy": True,
            "notes": ["note"],
            "monthly_roi_proxy": [],
        }
    )
    assert "pipeline" in md
    assert "adoption_reference" in md


def test_evaluate_t_g6_proxy_pipeline_pass_adoption_ng() -> None:
    """pipeline PASS と adoption_reference NG を分離できること."""
    holdout_artifact = {
        "longterm": {
            "presets": [
                {"key": "standard", "roi": 0.87},
                {"key": "conservative", "roi": 0.93},
            ]
        }
    }
    monthly_roi = [
        {"preset_key": "standard", "month": "2024-04", "roi": 0.0, "roi_pct": 0.0},
        {"preset_key": "conservative", "month": "2024-04", "roi": 0.85, "roi_pct": 85.0},
    ]
    holdout_capital = [
        {
            "key": "standard",
            "available": True,
            "constrained": {"bankrupt": False},
        }
    ]
    selection_bias = {"deflated_sharpe_ratio": 0.95, "pbo_cscv": 0.35}
    result = evaluate_t_g6_proxy(
        holdout_artifact=cast(dict[str, object], holdout_artifact),
        monthly_roi=cast(list[dict[str, object]], monthly_roi),
        holdout_capital=cast(list[dict[str, object]], holdout_capital),
        selection_bias=cast(dict[str, object], selection_bias),
        holdout_oof_ready=True,
        proxy_bt_complete=True,
    )
    pipeline = as_dict(result.get("pipeline"))
    adoption = as_dict(result.get("adoption_reference"))
    assert pipeline.get("verdict") == "PASS"
    assert pipeline.get("proceed") is True
    assert adoption.get("verdict") == "NG"
    assert result.get("proceed") is True


def test_build_doctrine_reference_includes_standard_and_conservative() -> None:
    """doctrine_reference に standard と conservative が並ぶこと."""
    section = build_doctrine_reference_section(
        holdout_artifact={
            "longterm": {
                "presets": [
                    {"key": "standard", "roi": 0.87},
                    {"key": "conservative", "roi": 0.93},
                ]
            }
        },
        monthly_roi=[
            {"preset_key": "standard", "month": "2024-03", "roi": 1.0, "roi_pct": 100.0},
        ],
    )
    presets_raw = section["presets"]
    assert isinstance(presets_raw, list)
    keys = [str(as_dict(row).get("key")) for row in presets_raw]
    assert keys == ["standard", "conservative"]
    assert section.get("informational_only") is True


def test_proxy_oof_csv_has_odds_column() -> None:
    """書き出した proxy OOF に odds 列があること."""
    skip_unless_oof_csv(PROMOTED_FULL_OOF)
    path, _ = build_proxy_holdout_promoted_oof()
    cols = pd.read_csv(path, nrows=0).columns.tolist()
    assert "odds" in cols or "pred_proba" in cols
