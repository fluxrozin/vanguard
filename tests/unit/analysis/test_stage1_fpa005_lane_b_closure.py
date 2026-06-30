"""stage1_fpa005_lane_b_closure のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
from pytest_mock import MockerFixture

from vanguard.analysis.five_presets_performance_audit import EVAL_WINDOW_KEY
from vanguard.analysis.stage1_fpa005_lane_b_closure import (
    build_lane_b_resolutions,
    export_lane_b_closure,
    lane_b_resolution_to_dict,
)
from vanguard.analysis.u4_plus_trial_presets_performance_audit import (
    _merge_orphan_performance_audit_window,
    _normalize_l4_window_column,
)


def _sample_artifact() -> dict[str, object]:
    return {
        "guide_coverage": {f"section_{i}": True for i in range(3)},
        "guide_comparison_stats": {
            "holdout_proxy": {
                "proxy_window": "2024_2025",
                "rows": [
                    {"key": "standard", "label": "標準", "roi": 0.9, "purchase_rate": 0.05, "total_profit": 100},
                    {"key": "focus", "label": "集中", "roi": 0.8, "purchase_rate": 0.06, "total_profit": -50},
                    {"key": "defensive", "label": "守備", "roi": 1.1, "purchase_rate": 0.04, "total_profit": 200},
                    {"key": "steady", "label": "堅実", "roi": 0.95, "purchase_rate": 0.05, "total_profit": 80},
                ],
            },
            "sealed_test": {
                "configured": False,
                "design": {
                    "status": "not_opened",
                    "planned_period": "2026-07-01--TBD",
                },
            },
        },
        "performance_audit": {
            "sealed_test_period": None,
            "sealed_test_design": {
                "status": "not_opened",
                "planned_period": "2026-07-01--TBD",
            },
        },
        "longterm": {
            "by_window": {
                EVAL_WINDOW_KEY: [
                    {
                        "key": "l4_participation",
                        "label": "機会最大",
                        "purchase_rate": 0.1127,
                        "n_bet_races": 559,
                        "oof_race_count": 4961,
                    },
                ],
            },
        },
    }


def test_lane_b_resolution_to_dict_roundtrip(tmp_path: Path) -> None:
    """LaneBResolution の dict 変換に必須キーが含まれること."""
    artifact_path = tmp_path / "artifact.json"
    artifact_path.write_text(json.dumps(_sample_artifact()), encoding="utf-8")
    resolutions = build_lane_b_resolutions(artifact_path=artifact_path)
    first = lane_b_resolution_to_dict(resolutions[0])
    assert "item_key" in first
    assert first["status"] in {"closed", "open"}


def test_build_lane_b_resolutions_has_four_items(tmp_path: Path) -> None:
    """レーン B は 4 項目すべての完走記録を返すこと."""
    artifact_path = tmp_path / "artifact.json"
    artifact_path.write_text(json.dumps(_sample_artifact()), encoding="utf-8")
    resolutions = build_lane_b_resolutions(artifact_path=artifact_path)
    keys = {item.item_key for item in resolutions}
    assert keys == {
        "sealed_test_design",
        "holdout_proxy_table",
        "checklist_guide_coverage",
        "l4_eval_window_purchase_rate",
    }
    assert all(item.status == "closed" for item in resolutions)


def test_export_lane_b_closure_writes_json(tmp_path: Path, mocker: MockerFixture) -> None:
    """export が JSON を書き出し lane_b_verdict を含むこと."""
    out = tmp_path / "lane_b.json"
    mocker.patch(
        "vanguard.analysis.stage1_fpa005_lane_b_closure.build_lane_b_closure_artifact",
        return_value={
            "lane_b_verdict": "closed",
            "resolutions": [{"item_key": "sealed_test_design"}] * 4,
        },
    )
    path = export_lane_b_closure(output_json=out)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["lane_b_verdict"] == "closed"
    assert len(payload["resolutions"]) == 4


def test_normalize_l4_window_column_maps_performance_audit() -> None:
    """L4 の window 列が性能監査窓キーへ正規化されること."""
    frame = pd.DataFrame({"window": ["performance_audit", "performance_audit"]})
    out = _normalize_l4_window_column(frame)
    assert list(out["window"]) == [EVAL_WINDOW_KEY, EVAL_WINDOW_KEY]


def test_merge_orphan_performance_audit_window() -> None:
    """orphan performance_audit キーが正本窓へ統合されること."""
    by_window: dict[str, list[dict[str, object]]] = {
        EVAL_WINDOW_KEY: [{"key": "standard"}],
        "performance_audit": [{"key": "l4_participation"}],
    }
    _merge_orphan_performance_audit_window(by_window)
    assert "performance_audit" not in by_window
    assert len(by_window[EVAL_WINDOW_KEY]) == 2


def test_append_holdout_proxy_skips_l4(mocker: MockerFixture) -> None:
    """後半窓収集で機会最大は N/A 行を付与すること."""
    from vanguard.analysis.u4_plus_trial_presets_performance_audit import (
        U4_PLUS_TRIAL_SLOTS,
        append_holdout_proxy_window_metrics,
    )

    holdout_path = Path("/tmp/holdout.csv")
    mocker.patch(
        "vanguard.analysis.u4_plus_trial_presets_performance_audit.resolve_holdout_proxy_oof_path",
        return_value=holdout_path,
    )
    mocker.patch(
        "vanguard.analysis.u4_plus_trial_presets_performance_audit._ensure_fresh_settlement_supplements",
        return_value={},
    )
    mocker.patch(
        "vanguard.analysis.standard_v3_longterm_comparison.count_oof_races_in_path",
        return_value=500,
    )
    mocker.patch(
        "vanguard.analysis.u4_plus_trial_presets_performance_audit._collect_u4_plus_trial_slot_frames",
        return_value=(pd.DataFrame(), pd.DataFrame(), {}, MagicMock()),
    )
    mocker.patch(
        "vanguard.analysis.u4_plus_trial_presets_performance_audit._append_slot_metrics",
    )
    by_window: dict[str, list[dict[str, object]]] = {"2024_2025": []}
    append_holdout_proxy_window_metrics(
        slots=U4_PLUS_TRIAL_SLOTS,
        by_window_out=by_window,
        params_toml=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
        base_params=MagicMock(),
        cfg=MagicMock(),
        remediation=None,
        holdout_oof_path=holdout_path,
    )
    l4_rows = [r for r in by_window["2024_2025"] if r.get("key") == "l4_participation"]
    assert len(l4_rows) == 1
    assert l4_rows[0].get("available") is False
