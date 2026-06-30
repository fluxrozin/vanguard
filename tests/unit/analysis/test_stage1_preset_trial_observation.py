"""stage1_preset_trial_observation のユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pytest_mock import MockerFixture

from vanguard.analysis.stage1_preset_trial_observation import (
    PresetTrialObservationArtifact,
    PresetTrialObservationConfig,
    _band_assessment,
    _load_json_metrics,
    _reproduction_pass,
    preset_trial_observation_paths_for_round,
    render_preset_trial_observation_markdown,
    run_preset_trial_observation,
    steady_trial_bt_psych_profile,
)


def test_steady_trial_bt_psych_profile_maps_manifest_v1_to_off() -> None:
    """manifest psych v1 (P1 ラベル) は凍結再現のため BT off に解決されること."""
    assert steady_trial_bt_psych_profile({"psych_profile": "v1"}) == "off"
    assert steady_trial_bt_psych_profile({"psych_profile": "v1", "bt_psych_profile": "off"}) == "off"


def test_band_assessment_in_and_out_of_band() -> None:
    assert _band_assessment(0.063, 6.0, 8.0) == "in_band"
    assert _band_assessment(0.05, 6.0, 8.0) == "below_band"
    assert _band_assessment(0.15, 10.0, 14.0) == "above_band"


def test_reproduction_pass_within_tolerance() -> None:
    assert _reproduction_pass({"roi_pct": 0.0, "purchase_rate_pct": 0.3}, 0.5) is True
    assert _reproduction_pass({"roi_pct": 0.6, "purchase_rate_pct": 0.0}, 0.5) is False


def test_load_json_metrics_from_u4_shadow_format(tmp_path: Path) -> None:
    payload = {
        "presets": [
            {
                "key": "standard",
                "roi": 2.35,
                "purchase_rate": 0.063,
                "n_bets": 315,
                "total_profit": 339680,
            }
        ]
    }
    path = tmp_path / "shadow.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    metrics = _load_json_metrics(path)
    assert metrics["roi_pct"] == pytest.approx(235.0)
    assert metrics["n_bets"] == 315


def test_run_preset_trial_observation_roundtrip(tmp_path: Path, mocker: MockerFixture) -> None:
    manifest = {
        "trial_presets": {
            "steady": {
                "ui_label": "堅実",
                "tier": "trial",
                "reference_band_pct": [6.0, 8.0],
                "roi_target_pct": 200.0,
                "metrics": {
                    "purchase_rate": 0.063,
                    "roi_pct": 234.8,
                    "n_bets": 315,
                    "total_profit_jpy": 339680,
                },
            },
            "l4_participation": {
                "ui_label": "機会最大",
                "tier": "trial",
                "reference_band_pct": [10.0, 14.0],
                "metrics": {
                    "purchase_rate": 0.117,
                    "roi_pct": 92.3,
                    "n_bets": 597,
                    "total_profit_jpy": -36775,
                },
            },
        }
    }
    manifest_path = tmp_path / "manifest.json"
    steady_json = tmp_path / "steady.json"
    l4_json = tmp_path / "l4.json"
    l4_json.write_text(
        json.dumps(
            {
                "gate_configs": {
                    "standard": {
                        "exclude_odds_under_3": False,
                        "exclude_odds_3_5": False,
                        "exclude_odds_5_10": False,
                        "exclude_odds_10_20": False,
                        "exclude_odds_20_plus": False,
                        "halt_month_07": False,
                        "halt_month_08": False,
                        "halt_month_09": False,
                        "halt_month_10": False,
                        "stake_scale_month_07": 1.0,
                        "stake_scale_month_08": 1.0,
                        "stake_scale_month_09": 1.0,
                        "stake_scale_month_10": 1.0,
                        "apply_mode": "global",
                    }
                },
                "per_preset_metrics": {
                    "standard": {
                        "purchase_rate": 0.11711,
                        "overall_recovery_rate_pct": 92.3,
                        "n_bets": 597,
                        "slices": {"overall": {"total_profit_jpy": -36775}},
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    manifest["trial_presets"]["l4_participation"]["hybrid_json"] = str(l4_json)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    steady_json.write_text(
        json.dumps(
            {
                "presets": [
                    {
                        "key": "standard",
                        "roi": 2.348,
                        "purchase_rate": 0.06309,
                        "n_bets": 315,
                        "total_profit": 339680,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    out_json = tmp_path / "obs.json"
    out_md = tmp_path / "obs.md"

    mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation._run_steady_shadow_bt",
        return_value=steady_json,
    )
    mocker.patch("vanguard.analysis.stage1_preset_trial_observation._run_l4_hybrid_refresh")
    mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation._collect_shadow_standard_tickets",
        return_value=MagicMock(empty=False),
    )
    mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation._collect_l4_hybrid_gated_standard",
        return_value=MagicMock(empty=False),
    )
    mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation._ticket_keys",
        side_effect=[{"a"}, {"b"}],
    )
    mocker.patch(
        "vanguard.analysis.stage1_preset_trial_observation.bet_overlap_metrics",
        return_value={"jaccard": 0.004, "overlap_n": 4},
    )

    artifact = run_preset_trial_observation(
        cfg=PresetTrialObservationConfig(
            manifest_path=manifest_path,
            json_path=out_json,
            md_path=out_md,
            skip_steady_bt=False,
            skip_l4_refresh=True,
            steady_run_id="test_steady",
        ),
    )

    assert artifact["observation_round"] == 1
    assert artifact["verdict"]["reproduction"] == "PASS"
    assert artifact["verdict"]["recommendation"] == "CONTINUE_OBSERVATION"
    assert out_json.is_file()
    assert out_md.is_file()
    md = out_md.read_text(encoding="utf-8")
    assert "堅実" in md
    assert "CONTINUE_OBSERVATION" in md


def test_preset_trial_observation_paths_for_round() -> None:
    r1 = preset_trial_observation_paths_for_round(1)
    assert r1["prior_observation"] is None
    assert r1["steady_run_id"] == "trial_steady_obs_r1"
    assert "round1.json" in str(r1["json_path"])

    r2 = preset_trial_observation_paths_for_round(2)
    assert r2["steady_run_id"] == "trial_steady_obs_r2"
    assert "round2.json" in str(r2["json_path"])
    assert r2["prior_observation"] is not None
    assert str(r2["prior_observation"]).endswith("round1.json")


def test_render_markdown_contains_round() -> None:
    artifact: PresetTrialObservationArtifact = {
        "generated_at": "2026-06-20T00:00:00+00:00",
        "observation_round": 1,
        "prior_observation": None,
        "tolerance_pp": 0.5,
        "trial_presets": {
            "steady": {
                "baseline": {"roi_pct": 234.8, "purchase_rate_pct": 6.31, "n_bets": 315},
                "observed": {"roi_pct": 234.8, "purchase_rate_pct": 6.31, "n_bets": 315},
                "delta": {"roi_pct": 0.0, "purchase_rate_pct": 0.0, "n_bets": 0},
                "reference_band_pct": [6.0, 8.0],
                "band_assessment": "in_band",
                "reproduction_pass": True,
            },
            "l4_participation": {
                "baseline": {"roi_pct": 92.3, "purchase_rate_pct": 11.71, "n_bets": 597},
                "observed": {"roi_pct": 92.3, "purchase_rate_pct": 11.71, "n_bets": 597},
                "delta": {"roi_pct": 0.0, "purchase_rate_pct": 0.0, "n_bets": 0},
                "reference_band_pct": [10.0, 14.0],
                "band_assessment": "in_band",
                "reproduction_pass": True,
                "participation_10pct_met": True,
            },
        },
        "jaccard_steady_vs_l4": {"jaccard": 0.004, "overlap_n": 4},
        "verdict": {
            "reproduction": "PASS",
            "reference_bands": "PASS",
            "independence": "PASS",
            "recommendation": "CONTINUE_OBSERVATION",
        },
    }
    md = render_preset_trial_observation_markdown(artifact, json_path=Path("artifacts/test.json"))
    assert "round 1" in md
    assert "CONTINUE_OBSERVATION" in md
