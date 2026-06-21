"""stage1_deploy_shadow_pilot_observation のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.stage1_deploy_shadow_pilot_observation import (
    DeployShadowPilotObservationConfig,
    _extract_preset_metrics,
    run_deploy_shadow_pilot_observation,
)


def _sample_audit(preset_key: str, *, roi: float, purchase_rate: float) -> dict[str, object]:
    return {
        "review_id": f"review_{preset_key}",
        "pg9_meta": {"trial_number": 7},
        "gate_bundle_meta": {"joint_gates_trial": 24},
        "per_preset_metrics": {
            preset_key: {
                "purchase_rate": purchase_rate,
                "overall_recovery_rate_pct": roi,
                "year_2025_recovery_rate_pct": roi,
                "year_2026_ytd_recovery_rate_pct": roi,
            }
        },
    }


def test_extract_preset_metrics_from_minimal_audit() -> None:
    """最小監査 JSON から指標を抽出できる."""
    audit = _sample_audit("standard", roi=101.85, purchase_rate=0.1294)
    metrics = _extract_preset_metrics(audit, "standard")
    assert metrics["overall_roi_pct"] == 101.85
    assert abs(metrics["purchase_rate_pct"] - 12.94) < 0.01


def test_run_deploy_shadow_pilot_observation_cache_continuity(tmp_path: Path) -> None:
    """前回観測と同一指標なら cache continuity PASS となる."""
    fpa014 = tmp_path / "fpa014.json"
    fpa013 = tmp_path / "fpa013.json"
    prior = tmp_path / "prior.json"
    fpa014.write_text(json.dumps(_sample_audit("standard", roi=101.85, purchase_rate=0.1294)), encoding="utf-8")
    fpa013.write_text(json.dumps(_sample_audit("focus", roi=101.59, purchase_rate=0.3140)), encoding="utf-8")
    prior.write_text(
        json.dumps(
            {
                "presets": {
                    "standard": {
                        "observed": {
                            "overall_roi_pct": 101.85,
                            "purchase_rate_pct": 12.94,
                            "year_2025_roi_pct": 101.85,
                            "year_2026_ytd_roi_pct": 101.85,
                        }
                    },
                    "focus": {
                        "observed": {
                            "overall_roi_pct": 101.59,
                            "purchase_rate_pct": 31.40,
                            "year_2025_roi_pct": 101.59,
                            "year_2026_ytd_roi_pct": 101.59,
                        }
                    },
                }
            }
        ),
        encoding="utf-8",
    )

    json_path = tmp_path / "round5.json"
    md_path = tmp_path / "round5.md"
    artifact = run_deploy_shadow_pilot_observation(
        cfg=DeployShadowPilotObservationConfig(
            observation_round=5,
            fpa014_json=fpa014,
            fpa013_json=fpa013,
            json_path=json_path,
            md_path=md_path,
            prior_observation=prior,
        ),
    )
    assert artifact["verdict"]["reproduction"] == "PASS"
    assert artifact["verdict"]["recommendation"] == "CONTINUE_OBSERVATION"
    assert json_path.is_file()
    assert md_path.is_file()
