"""Phase R1 t6-native 管線監査の単体テスト."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pandas as pd
from dirty_equals import IsPartialDict

from vanguard.analysis.phase_r1_pipeline_audit import (
    AuditFinding,
    audit_oof_window_slicing,
    compile_audit_findings,
    evaluate_g_r1,
    partition_blockers_waivers,
)


def test_g_r1_pass_when_no_blockers() -> None:
    """blocker 0 件なら G-R1 PASS であること."""
    verdict, proceed, meta = evaluate_g_r1(blockers=[], waivers=[])
    assert verdict == "pipeline_audit_pass"
    assert proceed is True
    assert meta == IsPartialDict(blocker_count=0)


def test_g_r1_pass_with_waiver_remediation() -> None:
    """blocker 0 · remediation 付き waiver なら G-R1 PASS であること."""
    waivers: list[AuditFinding] = [
        AuditFinding(
            finding_id="odds_drift",
            severity="waiver",
            passed=False,
            summary="drift",
            remediation="R4 で補正",
        )
    ]
    verdict, proceed, _ = evaluate_g_r1(blockers=[], waivers=waivers)
    assert verdict == "pipeline_audit_pass"
    assert proceed is True


def test_g_r1_ng_when_unresolved_blocker() -> None:
    """remediation なし blocker があると G-R1 NG であること."""
    blockers: list[AuditFinding] = [
        AuditFinding(
            finding_id="contract_ng",
            severity="blocker",
            passed=False,
            summary="契約 NG",
            remediation=None,
        )
    ]
    verdict, proceed, meta = evaluate_g_r1(blockers=blockers, waivers=[])
    assert verdict == "pipeline_audit_blocker"
    assert proceed is False
    assert meta == IsPartialDict(unresolved_blocker_count=1)


def test_partition_blockers_waivers() -> None:
    """未 PASS の blocker / waiver のみ分類されること."""
    findings: list[AuditFinding] = [
        AuditFinding(finding_id="ok", severity="info", passed=True, summary="ok"),
        AuditFinding(finding_id="b1", severity="blocker", passed=False, summary="ng"),
        AuditFinding(finding_id="w1", severity="waiver", passed=False, summary="w"),
    ]
    blockers, waivers = partition_blockers_waivers(findings)
    assert [b["finding_id"] for b in blockers] == ["b1"]
    assert [w["finding_id"] for w in waivers] == ["w1"]


def test_oof_window_slicing_detects_out_of_range(tmp_path: Path) -> None:
    """窓外日付行を slicing NG と判定すること."""
    csv_path = tmp_path / "oof_predictions_eval_2025H2.csv"
    frame = pd.DataFrame(
        {
            "race_date": ["2025-06-30", "2026-01-01"],
        }
    )
    frame.to_csv(csv_path, index=False)
    result = audit_oof_window_slicing(window_to_path={"eval_2025H2": csv_path})
    assert result["slicing_passed"] is False
    windows = cast(list[dict[str, object]], result["windows"])
    assert windows[0]["out_of_range_rows"] == 2


def test_compile_findings_flags_eval_holdout_overlap() -> None:
    """eval/holdout 重複候補が finding に載ること."""
    leak_candidates: list[dict[str, object]] = [
        {
            "candidate_id": "eval_2026H1_sealed_2026Q2_overlap",
            "severity": "waiver",
            "race_overlap": 600,
            "summary": "overlap",
            "remediation": "R4 exclude",
        }
    ]
    findings = compile_audit_findings(
        lineage={"i5_manifest_exists": True},
        feature_audit={"all_wf_use_t6_layer1": True, "any_legacy_odds_derived": False},
        oof_audit={"slicing_passed": True},
        reproducibility={"reproducibility_passed": True},
        odds_alignment={"available": True, "median_settlement_over_t6": 1.28, "drift_within_known_band": True},
        legacy={"legacy_contamination_passed": True},
        leak_candidates=leak_candidates,
    )
    overlap_ids = [f["finding_id"] for f in findings if f.get("finding_id") == "eval_2026H1_sealed_2026Q2_overlap"]
    assert len(overlap_ids) == 1
    overlap = next(f for f in findings if f["finding_id"] == "eval_2026H1_sealed_2026Q2_overlap")
    assert overlap["severity"] == "waiver"
    assert overlap["remediation"] == "R4 exclude"
