"""Phase M shadow observation rollup ユニットテスト."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.t6_native_ev_shadow_run_observation import (
    build_observation_rollup,
    extract_observation_metrics,
    list_settlement_artifact_paths,
    render_observation_rollup_markdown,
)


def _sample_settlement(*, run_date: str = "20260603") -> dict[str, object]:
    return {
        "run_date": run_date,
        "generated_at": "2026-06-03T06:00:00+00:00",
        "input_data_hash": "abc123",
        "scenario_definition_hash": "def456",
        "pre_race_artifact_path": "artifacts/shadow_run/pre_race/t6_native_ev_shadow_tickets_20260603.json",
        "operational_checks": {"all_passed": True, "passed_count": 7, "total_checks": 7},
        "m04_audit": {
            "audit_flags": {
                "settlement_join_coverage_pct": 100.0,
                "scenario_hash_consistent": True,
            }
        },
        "m04_verdict": {
            "m04_verdict": "initial_shadow_run_operationally_valid",
            "adoption": "not_approved",
        },
        "scenarios": {
            "L0_baseline_shadow": {"ticket_roi": 0.809, "max_drawdown": -0.1},
            "L1_wide_core_top3_shadow": {
                "ticket_roi": 0.822,
                "skipped_opportunity_roi": 0.74,
                "max_drawdown": -0.08,
            },
            "L2_combined_conservative_shadow": {
                "n_tickets": 10660,
                "n_races": 3175,
                "ticket_roi": 0.821,
                "roi_delta_vs_baseline": 0.012,
                "skipped_opportunity_roi": 0.73,
                "max_drawdown": -0.09,
                "payout_sensitivity": {"top1_hit_profit_share": 0.0},
            },
        },
    }


def test_extract_observation_metrics_includes_l2_comparator_fields() -> None:
    """L2 観測メトリクスと L1 比較 delta が抽出されること."""
    metrics = extract_observation_metrics(_sample_settlement())
    assert metrics["operational_all_passed"] is True
    assert metrics["join_coverage_pct"] == 100.0
    assert metrics["l2_n_tickets"] == 10660
    assert metrics["l2_vs_l1_skipped_opportunity_delta"] == pytest.approx(-0.01)


def test_list_settlement_artifact_paths_sorts_by_run_date(tmp_path: Path) -> None:
    """settlement artifact が run_date 昇順で列挙されること."""
    (tmp_path / "t6_native_ev_shadow_settlement_20260602.json").write_text("{}", encoding="utf-8")
    (tmp_path / "t6_native_ev_shadow_settlement_20260603.json").write_text("{}", encoding="utf-8")
    paths = list_settlement_artifact_paths(tmp_path)
    assert [p.name for p in paths] == [
        "t6_native_ev_shadow_settlement_20260602.json",
        "t6_native_ev_shadow_settlement_20260603.json",
    ]


def test_build_observation_rollup_aggregates_multiple_runs(tmp_path: Path) -> None:
    """複数 settlement から rollup summary が構築されること."""
    for run_date in ("20260602", "20260603"):
        path = tmp_path / f"t6_native_ev_shadow_settlement_{run_date}.json"
        path.write_text(json.dumps(_sample_settlement(run_date=run_date)), encoding="utf-8")
    rollup = build_observation_rollup(list(list_settlement_artifact_paths(tmp_path)))
    summary = as_dict(rollup.get("summary"))
    assert rollup["n_runs"] == 2
    assert summary["operational_pass_runs"] == 2
    assert summary["latest_run_date"] == "20260603"


def test_render_observation_rollup_markdown_contains_run_table() -> None:
    """rollup Markdown に run 表が含まれること."""
    rollup: dict[str, object] = {
        "generated_at": "2026-06-03T07:00:00+00:00",
        "plan_ref": "docs/history/plans/phase-remediation/v34_phase_m_shadow_run_execution_design.md",
        "n_runs": 1,
        "summary": {
            "operational_pass_runs": 1,
            "min_join_coverage_pct": 100.0,
            "min_l2_n_tickets": 10660,
            "latest_run_date": "20260603",
            "latest_m04_verdict": "initial_shadow_run_operationally_valid",
        },
        "runs": [extract_observation_metrics(_sample_settlement())],
    }
    md = render_observation_rollup_markdown(rollup)
    assert "Phase M: shadow observation rollup" in md
    assert "20260603" in md
