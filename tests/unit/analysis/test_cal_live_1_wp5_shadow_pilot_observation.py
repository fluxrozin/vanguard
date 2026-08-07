"""CAL-LIVE-1 WP-5 shadow pilot 観測の単体テスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

from vanguard.analysis.cal_live_1_wp5_shadow_pilot_observation import (
    ShadowPilotVerdict,
    _aggregate_shadow_rows,
    _variant_gaps_from_layers,
    build_shadow_pilot_verdict,
    export_shadow_pilot_manifest,
    verdict_to_dict,
)
from vanguard.services.inference_engine import RaceScoreLayers


def _sample_layers() -> RaceScoreLayers:
    return RaceScoreLayers(
        horse_numbers=[1, 2, 3],
        raw_proba_by_horse={1: 0.2, 2: 0.15, 3: 0.1},
        calibrated_proba_by_horse={1: 0.35, 2: 0.25, 3: 0.15},
        calibration_method="isotonic",
        active_calibration_layer_id="shadow_dual",
        alternate_calibrated_proba_by_horse={1: 0.4, 2: 0.22, 3: 0.12},
        alternate_calibration_method="eval_lomo_platt:default",
    )


def test_variant_gaps_from_layers() -> None:
    """WF と eval_lomo の gap が両方算出されること."""
    gaps = _variant_gaps_from_layers(_sample_layers())
    assert gaps["wf_default"] is not None
    assert gaps["eval_lomo_platt"] is not None
    assert float(gaps["eval_lomo_platt"]) > float(gaps["wf_default"])


def test_aggregate_shadow_rows_counts_improvements() -> None:
    """eval_lomo で gap が改善したレース数が集計されること."""
    rows: list[dict[str, object]] = [
        {
            "status": "ok",
            "gaps_by_variant": {"wf_default": 0.03, "eval_lomo_platt": 0.05},
            "threshold_pass": {
                "wf_default": {"0.10": False},
                "eval_lomo_platt": {"0.10": False},
            },
            "eval_lomo_would_bet_with_rebuilt_tickets": True,
            "wf_would_bet_with_rebuilt_tickets": False,
        },
        {
            "status": "ok",
            "gaps_by_variant": {"wf_default": 0.08, "eval_lomo_platt": 0.07},
            "threshold_pass": {
                "wf_default": {"0.10": False},
                "eval_lomo_platt": {"0.10": False},
            },
            "eval_lomo_would_bet_with_rebuilt_tickets": False,
            "wf_would_bet_with_rebuilt_tickets": False,
        },
    ]
    summary = _aggregate_shadow_rows(rows, production_gap_threshold=0.10)
    assert summary["eval_lomo_gap_improved_race_count"] == 1
    assert summary["n_races_ok"] == 2
    ticket_rebuild = cast(dict[str, object], summary["ticket_rebuild"])
    assert ticket_rebuild["eval_lomo_would_bet_count"] == 1
    assert ticket_rebuild["wf_would_bet_count"] == 0


def test_build_shadow_pilot_verdict_rejects_prod_by_default() -> None:
    """採用率が低い場合は本番採用を保留すること."""
    summary: dict[str, object] = {
        "summary_by_variant": {
            "wf_default": {"gap_p50": 0.035, "gap_zero_rate": 0.15},
            "eval_lomo_platt": {"gap_p50": 0.042, "gap_zero_rate": 0.14},
        }
    }
    verdict = build_shadow_pilot_verdict(summary)
    assert verdict.recommended_action == "CONTINUE_SHADOW_OBSERVATION"
    assert verdict.production_toml_auto_apply is False
    assert verdict.threshold_relaxation == "reject_threshold_only_relaxation"


def test_verdict_to_dict_roundtrip() -> None:
    """判定 dataclass が JSON 化可能であること."""
    verdict = ShadowPilotVerdict(
        shadow_dual_pilot="continue_shadow_observation",
        eval_lomo_production="defer_eval_lomo_production",
        threshold_relaxation="reject_threshold_only_relaxation",
        band_foldwise_platt="reject_band_foldwise_platt",
        recommended_action="CONTINUE_SHADOW_OBSERVATION",
        production_toml_auto_apply=False,
    )
    payload = verdict_to_dict(verdict)
    assert payload["recommended_action"] == "CONTINUE_SHADOW_OBSERVATION"


def test_export_shadow_pilot_manifest_writes_file(tmp_path: Path) -> None:
    """manifest が lane メタデータを含むこと."""
    path = tmp_path / "manifest.json"
    payload = export_shadow_pilot_manifest(manifest_path=path)
    assert path.is_file()
    assert payload["lane_id"] == "CAL-LIVE-1"
    assert payload["production_toml_auto_apply"] is False
