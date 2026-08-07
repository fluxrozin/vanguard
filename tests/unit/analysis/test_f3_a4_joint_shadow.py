"""F3 / A4-2 joint shadow 集計の単体テスト."""

from __future__ import annotations

import json
from pathlib import Path

from vanguard.analysis.f3_a4_joint_shadow import build_joint_shadow_artifact


def _write_wp5(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text(json.dumps({"race_rows": rows}, ensure_ascii=False), encoding="utf-8")


def test_build_joint_shadow_three_stage_funnel(tmp_path: Path) -> None:
    """gap / EV / 最終 BET の 3 段が WF と eval で対比されること."""
    src = tmp_path / "wp5.json"
    _write_wp5(
        src,
        [
            {
                "status": "ok",
                "race_date": "2026-07-18",
                "decision": "NO_BET",
                "no_bet_reason_code": "MIN_CONFIDENCE_GAP",
                "production_gap_threshold": 0.10,
                "gaps_by_variant": {"wf_default": 0.05, "eval_lomo_platt": 0.15},
                "eval_lomo_portfolio_gate_reasons": ["min_race_ev"],
            },
            {
                "status": "ok",
                "race_date": "2026-07-18",
                "decision": "NO_BET",
                "no_bet_reason_code": "EV_BELOW_THRESHOLD",
                "production_gap_threshold": 0.10,
                "gaps_by_variant": {"wf_default": 0.12, "eval_lomo_platt": 0.14},
                "eval_lomo_portfolio_gate_reasons": ["min_race_ev"],
            },
            {
                "status": "ok",
                "race_date": "2026-07-19",
                "decision": "BET",
                "no_bet_reason_code": None,
                "production_gap_threshold": 0.10,
                "gaps_by_variant": {"wf_default": 0.20, "eval_lomo_platt": 0.22},
                "eval_lomo_portfolio_gate_reasons": [],
            },
        ],
    )
    out = tmp_path / "joint.json"
    artifact = build_joint_shadow_artifact(sources=[src], output_path=out)
    assert out.exists()
    assert artifact["n_races"] == 3
    wf = artifact["stages_by_variant"]["wf_default"]
    ev = artifact["stages_by_variant"]["eval_lomo_platt"]
    assert wf["gap_pass_count"] == 2
    assert wf["final_bet_count"] == 1
    assert ev["gap_pass_count"] == 3
    assert ev["final_bet_count"] == 1
    assert ev["counterfactual_ignore_min_race_ev_bet_count"] == 3
    assert artifact["recommendation"]["production_toml_changed"] is False
    assert artifact["recommendation"]["q_f3_3_eval_lomo_prod_alone"] == "reject"


def test_build_joint_shadow_skips_non_ok(tmp_path: Path) -> None:
    """status!=ok の行は集計対象外であること."""
    src = tmp_path / "wp5.json"
    _write_wp5(
        src,
        [
            {
                "status": "inference_failed",
                "race_date": "2026-07-18",
                "production_gap_threshold": 0.10,
                "gaps_by_variant": {"wf_default": 0.2, "eval_lomo_platt": 0.2},
                "eval_lomo_portfolio_gate_reasons": [],
                "decision": "BET",
            }
        ],
    )
    artifact = build_joint_shadow_artifact(sources=[src], output_path=tmp_path / "out.json")
    assert artifact["n_races"] == 0
