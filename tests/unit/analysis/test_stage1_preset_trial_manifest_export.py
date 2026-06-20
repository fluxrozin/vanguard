"""stage1_preset_trial_manifest_export のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PRESET_PR_REFERENCE_BANDS,
    PRESET_UI_LABELS,
)
from vanguard.analysis.stage1_preset_trial_manifest_export import (
    build_trial_preset_blocks,
    merge_trial_presets_into_manifest,
    run_preset_trial_manifest_export,
)


def test_preset_reference_bands_include_steady_and_l4_participation() -> None:
    assert PRESET_PR_REFERENCE_BANDS["steady"] == (0.06, 0.08)
    assert PRESET_PR_REFERENCE_BANDS["l4_participation"] == (0.10, 0.14)


def test_preset_ui_labels_include_steady() -> None:
    assert PRESET_UI_LABELS["steady"] == "堅実"
    assert PRESET_UI_LABELS["l4_participation"] == "参戦(L4)"


def test_build_trial_preset_blocks_from_p1_closure() -> None:
    p1 = {
        "steady_preset": {
            "remediation_config": "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json",
            "psych_profile": "v1",
            "shadow_bt_json": "artifacts/monitoring/u4_triple_preset_shadow_bt_steady_preset_shadow_b2.json",
            "metrics": {"purchase_rate": 0.063, "roi_pct": 234.8, "n_bets": 315, "total_profit_jpy": 339680},
            "band_assessment": "in_band",
            "roi_target_pct": 200.0,
        },
        "l4_participation_preset": {
            "frame": "gate7d_milp_combo_audit",
            "hybrid_json": (
                "artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json"
            ),
            "metrics": {"purchase_rate": 0.117, "roi_pct": 92.3, "n_bets": 597, "total_profit_jpy": -36775},
            "band_assessment": "in_band",
            "participation_10pct_met": True,
        },
    }
    blocks = build_trial_preset_blocks(p1)
    assert blocks["steady"]["ui_label"] == "堅実"
    assert blocks["steady"]["production_toml_auto_apply"] is False
    assert blocks["steady"]["reference_band_pct"] == [6.0, 8.0]
    assert blocks["l4_participation"]["ui_label"] == "参戦(L4)"
    assert blocks["l4_participation"]["participation_10pct_met"] is True


def test_merge_trial_presets_preserves_production_presets() -> None:
    base = {
        "method": "stage1_l4_production_manifest",
        "presets": {"standard": {"ui_label": "標準(堅実)"}},
    }
    trial = {"steady": {"ui_label": "堅実", "tier": "trial"}}
    merged = merge_trial_presets_into_manifest(
        base,
        trial,
        p1_closure_path=Path("artifacts/monitoring/stage1_preset_p1_lane/stage1_preset_p1_lane_closure.json"),
    )
    assert merged["presets"]["standard"]["ui_label"] == "標準(堅実)"
    assert merged["trial_presets"]["steady"]["tier"] == "trial"
    assert merged["trial_presets_meta"]["production_toml_auto_apply"] is False


def test_run_preset_trial_manifest_export_roundtrip(tmp_path: Path) -> None:
    base_manifest = {
        "method": "stage1_l4_production_manifest",
        "presets": {"standard": {"ui_label": "標準(堅実)"}},
    }
    p1_closure = {
        "steady_preset": {
            "remediation_config": "deploy.json",
            "psych_profile": "v1",
            "shadow_bt_json": "artifacts/monitoring/u4_triple_preset_shadow_bt_steady_preset_shadow_b2.json",
            "metrics": {"purchase_rate": 0.063, "roi_pct": 234.8, "n_bets": 315},
        },
        "l4_participation_preset": {
            "hybrid_json": "hybrid.json",
            "metrics": {"purchase_rate": 0.117, "roi_pct": 92.3, "n_bets": 597},
            "participation_10pct_met": True,
        },
        "jaccard_shadow_steady_vs_l4_hybrid": {"jaccard": 0.0044},
    }
    manifest_path = tmp_path / "base_manifest.json"
    p1_path = tmp_path / "p1_closure.json"
    manifest_path.write_text(json.dumps(base_manifest), encoding="utf-8")
    p1_path.write_text(json.dumps(p1_closure), encoding="utf-8")

    result = run_preset_trial_manifest_export(
        manifest_path=manifest_path,
        p1_closure_path=p1_path,
        write_shadow_copy=False,
    )
    out_path = Path(result["trial_manifest_path"])
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert "trial_presets" in payload
    assert set(payload["trial_presets"]) == {"steady", "l4_participation"}
    assert payload["presets"]["standard"]["ui_label"] == "標準(堅実)"
