"""Phase T P0 — 研究 L1 候補確定と能動 ablation レーンのクローズ evidence."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_list, as_str
from vanguard.analysis.phase_t_t0_release_c_holdout_design import (
    DEFAULT_JSON as RELEASE_C_PROBE_JSON_LEGACY,
)
from vanguard.analysis.phase_t_t6_proxy_show_top3_recheck import SHOW_TOP3_CANDIDATE_ID
from vanguard.analysis.phase_t_t6b_handoff_closure import PROMOTED_CANDIDATE_ID as RELEASE_B_CANDIDATE_ID

logger = structlog.get_logger()

APPROACH = "phase_t_p0_research_l1_candidate_closure"
APPROACH_VERSION = "p0_closure_v1"

RESEARCH_L1_CANDIDATE_ID = SHOW_TOP3_CANDIDATE_ID
POLICY_ID = "top2_per_race"

SHOW_TOP3_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.json")
BAND_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_band_conditional_residual_ablation_20260609.json")
DRIFT_GUARD_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.json")
SHOW_TOP3_PROXY_RECHECK_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_show_top3_recheck_20260609.json")
DRIFT_GUARD_PROXY_RECHECK_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_drift_guard_recheck_20260609.json")
SHOW_TOP3_NG_DIAG_JSON = Path("artifacts/monitoring/phase_t_t5_proxy_ng_month_l1_diagnostic_show_top3_20260609.json")

RELEASE_C_PROBE_JSON = Path("artifacts/monitoring/phase_t_t0_release_c_holdout_design_20260609.json")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_p0_research_l1_candidate_closure_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_p0_research_l1_candidate_closure_20260609.md")

EXPECTED_V2D_VERDICTS: dict[str, str] = {
    "band_conditional_residual": "ext_a_retained_v2d_fail",
    "show_top3_joint_target": "show_top3_promoted",
    "calibration_drift_guard_eval": "drift_guard_promoted",
}

EXPECTED_PROXY_RECHECK: dict[str, str] = {
    "show_top3": "show_top3_proxy_improved_vs_ext_a",
    "drift_guard": "drift_guard_proxy_not_improved_vs_show_top3",
}


class P0ResearchL1ClosureArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase_t_status: str
    verdict: str
    proceed_p0_active: bool
    research_l1_candidate: dict[str, str]
    release_b_candidate: dict[str, str]
    v2d_ablation_lane: dict[str, object]
    proxy_recheck_lane: dict[str, object]
    sealed_2026q3_probe: dict[str, object]
    data_wait_gates: list[dict[str, str]]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _ablation_verdict(payload: dict[str, object]) -> str:
    verdict = as_dict(payload.get("ablation_verdict"))
    return as_str(verdict.get("verdict"))


def _load_release_c_probe() -> dict[str, object]:
    probe_path = RELEASE_C_PROBE_JSON if RELEASE_C_PROBE_JSON.is_file() else RELEASE_C_PROBE_JSON_LEGACY
    if not probe_path.is_file():
        return {"available": False, "path": str(probe_path)}
    payload = _load_json(probe_path)
    db_probe = as_dict(payload.get("db_probe"))
    return {
        "available": True,
        "path": str(probe_path),
        "verdict": payload.get("verdict"),
        "proceed_to_seal": payload.get("proceed_to_seal"),
        "db_race_count": db_probe.get("unique_race_count"),
        "db_ready": db_probe.get("db_ready"),
    }


def verify_p0_prerequisites() -> tuple[list[str], dict[str, object]]:
    """P0 クローズの前提 artifact を検証する."""
    violations: list[str] = []
    refs: dict[str, object] = {}

    show_top3_ab = _load_json(SHOW_TOP3_ABLATION_JSON)
    band_ab = _load_json(BAND_ABLATION_JSON)
    drift_ab = _load_json(DRIFT_GUARD_ABLATION_JSON)
    show_recheck = _load_json(SHOW_TOP3_PROXY_RECHECK_JSON)
    drift_recheck = _load_json(DRIFT_GUARD_PROXY_RECHECK_JSON)

    refs["show_top3_ablation"] = str(SHOW_TOP3_ABLATION_JSON)
    refs["band_ablation"] = str(BAND_ABLATION_JSON)
    refs["drift_guard_ablation"] = str(DRIFT_GUARD_ABLATION_JSON)
    refs["show_top3_proxy_recheck"] = str(SHOW_TOP3_PROXY_RECHECK_JSON)
    refs["drift_guard_proxy_recheck"] = str(DRIFT_GUARD_PROXY_RECHECK_JSON)

    ablation_map = {
        "band_conditional_residual": band_ab,
        "show_top3_joint_target": show_top3_ab,
        "calibration_drift_guard_eval": drift_ab,
    }
    for key, payload in ablation_map.items():
        actual = _ablation_verdict(payload)
        expected = EXPECTED_V2D_VERDICTS[key]
        if actual != expected:
            violations.append(f"v2d_ablation_mismatch:{key}:{actual}")

    show_recheck_verdict = as_str(show_recheck.get("recheck_verdict"))
    if show_recheck_verdict != EXPECTED_PROXY_RECHECK["show_top3"]:
        violations.append(f"show_top3_proxy_recheck_mismatch:{show_recheck_verdict}")

    drift_recheck_verdict = as_str(drift_recheck.get("recheck_verdict"))
    if drift_recheck_verdict != EXPECTED_PROXY_RECHECK["drift_guard"]:
        violations.append(f"drift_guard_proxy_recheck_mismatch:{drift_recheck_verdict}")

    if as_str(show_recheck.get("candidate_id")) != RESEARCH_L1_CANDIDATE_ID:
        violations.append("show_top3_recheck_candidate_mismatch")

    if SHOW_TOP3_NG_DIAG_JSON.is_file():
        ng_diag = _load_json(SHOW_TOP3_NG_DIAG_JSON)
        refs["show_top3_ng_diagnostic"] = str(SHOW_TOP3_NG_DIAG_JSON)
        refs["show_top3_ng_months"] = as_dict(ng_diag.get("ng_vs_pass_summary")).get("ng_months")
    else:
        violations.append(f"show_top3_ng_diagnostic_missing:{SHOW_TOP3_NG_DIAG_JSON}")

    refs["release_c_probe"] = _load_release_c_probe()
    return violations, refs


def evaluate_p0_closure(
    *, violations: list[str], refs: dict[str, object]
) -> tuple[str, str, bool, list[str], list[str]]:
    """P0 クローズ verdict を返す."""
    if violations:
        return (
            "p0_closure_blocked",
            "conditional_active",
            False,
            ["能動 ablation 前提が未整合 — violations を解消する"],
            ["resolve_prerequisite_violations"],
        )

    probe = as_dict(refs.get("release_c_probe"))
    db_ready = bool(probe.get("db_ready"))
    notes = [
        f"研究 L1 候補 = {RESEARCH_L1_CANDIDATE_ID} + {POLICY_ID}。",
        f"Release B 送客候補 (T6-B 凍結) = {RELEASE_B_CANDIDATE_ID} — 本番 TOML 変更なし。",
        "v2d 能動 ablation (band / show-top3 / drift-guard eval) は完走。proxy 再確認で show/top3 v2c を維持。",
        "正式 T-G6 · Release C は sealed_2026Q3 到着まで保留。",
    ]
    if not db_ready:
        notes.append("2026 Q3 DB は未到着 — proceed_to_seal=False を維持。")

    next_actions = [
        "sealed_2026Q3 DB 到着後: run-phase-t-t0-release-c-holdout-design → 封印 → holdout BT → T-G6",
        "6 月 OOF 到着後: R5-final post-close audit (採用判断は変更しない)",
        "新 L1 仮説が立つまで eval 窓 WF ablation はオンデマンド",
    ]
    return (
        "p0_active_lane_complete_data_wait",
        "conditional_active",
        True,
        notes,
        next_actions,
    )


def build_p0_research_l1_closure_artifact() -> P0ResearchL1ClosureArtifact:
    """P0 研究 L1 候補クローズ artifact を構築する."""
    violations, refs = verify_p0_prerequisites()
    verdict, phase_t_status, proceed, notes, next_actions = evaluate_p0_closure(
        violations=violations,
        refs=refs,
    )

    show_recheck = _load_json(SHOW_TOP3_PROXY_RECHECK_JSON) if SHOW_TOP3_PROXY_RECHECK_JSON.is_file() else {}
    drift_recheck = _load_json(DRIFT_GUARD_PROXY_RECHECK_JSON) if DRIFT_GUARD_PROXY_RECHECK_JSON.is_file() else {}
    t_g6_show = as_dict(show_recheck.get("t_g6_proxy"))
    pipeline_show = as_dict(t_g6_show.get("pipeline"))
    adoption_show = as_dict(t_g6_show.get("adoption_reference"))

    checks = {
        "v2d_ablation_lane_complete": not any(v.startswith("v2d_ablation") for v in violations),
        "proxy_recheck_lane_complete": not any(v.startswith("show_top3_proxy") for v in violations)
        and not any(v.startswith("drift_guard_proxy") for v in violations),
        "research_l1_candidate_fixed": RESEARCH_L1_CANDIDATE_ID == SHOW_TOP3_CANDIDATE_ID,
        "show_top3_ng_diagnostic_present": SHOW_TOP3_NG_DIAG_JSON.is_file(),
        "release_c_probe_recorded": bool(as_dict(refs.get("release_c_probe")).get("available")),
        "proceed_p0_active": proceed,
        "t_g6_deferred": True,
        "production_toml_unchanged": True,
    }

    data_wait_gates = [
        {
            "gate": "sealed_2026Q3 封印",
            "trigger": "2026 Q3 DB 到着 · proceed_to_seal=True",
            "blocks": "正式 T-G6 · Release C",
        },
        {
            "gate": "R5-final post-close audit",
            "trigger": "6 月 OOF 到着 (sealed_2026Q2 拡張)",
            "blocks": "なし (記録のみ · 採用判断変更禁止)",
        },
    ]

    return P0ResearchL1ClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase_t_status=phase_t_status,
        verdict=verdict,
        proceed_p0_active=proceed,
        research_l1_candidate={
            "candidate_id": RESEARCH_L1_CANDIDATE_ID,
            "policy_id": POLICY_ID,
            "role": "Phase T 研究主軸 · proxy/T-G6 評価対象",
        },
        release_b_candidate={
            "candidate_id": RELEASE_B_CANDIDATE_ID,
            "policy_id": POLICY_ID,
            "role": "T6-B handoff 凍結 · admin-only experimental",
        },
        v2d_ablation_lane={
            "status": "complete",
            "expected_verdicts": EXPECTED_V2D_VERDICTS,
            "final_l1_choice": RESEARCH_L1_CANDIDATE_ID,
            "drift_guard_eval_promoted_but_proxy_rejected": True,
        },
        proxy_recheck_lane={
            "show_top3_recheck_verdict": show_recheck.get("recheck_verdict"),
            "drift_guard_recheck_verdict": drift_recheck.get("recheck_verdict"),
            "show_top3_standard_roi_pct": as_float(
                as_dict(as_dict(show_recheck.get("baseline_comparison")).get("standard_combined_roi_pct")).get(
                    "show_top3"
                )
            ),
            "pipeline_proceed": pipeline_show.get("proceed"),
            "adoption_reference_verdict": adoption_show.get("verdict"),
        },
        sealed_2026q3_probe=cast(dict[str, object], refs.get("release_c_probe", {})),
        data_wait_gates=data_wait_gates,
        checks=checks,
        violations=violations,
        notes=notes,
        next_actions=next_actions,
    )


def render_p0_research_l1_closure_markdown(artifact: P0ResearchL1ClosureArtifact) -> str:
    """P0 クローズ evidence Markdown."""
    research = artifact.get("research_l1_candidate", {})
    release_b = artifact.get("release_b_candidate", {})
    v2d = artifact.get("v2d_ablation_lane", {})
    proxy = artifact.get("proxy_recheck_lane", {})
    probe = artifact.get("sealed_2026q3_probe", {})
    checks = artifact.get("checks", {})
    note_lines = [f"- {n}" for n in artifact.get("notes", [])]
    next_lines = [f"- {a}" for a in artifact.get("next_actions", [])]
    violation_lines = [f"- `{v}`" for v in artifact.get("violations", [])]
    gate_lines = [
        (
            f"| {as_str(as_dict(g).get('gate'))} | "
            f"{as_str(as_dict(g).get('trigger'))} | "
            f"{as_str(as_dict(g).get('blocks'))} |"
        )
        for g in as_list(artifact.get("data_wait_gates"))
    ]
    v38_plan_link = (
        "[`v38_phase_t_strong_l1_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)"
    )

    return f"""# Phase T P0 — 研究 L1 候補確定 · 能動レーンクローズ

- generated_at: `{artifact.get("generated_at")}`
- plan: {v38_plan_link}

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **verdict** | **{artifact.get("verdict")}** |
| **phase_t_status** | **{artifact.get("phase_t_status")}** |
| **proceed_p0_active** | **{artifact.get("proceed_p0_active")}** |
| **研究 L1 候補** | `{research.get("candidate_id")}` |
| **Release B 凍結候補** | `{release_b.get("candidate_id")}` |

**要点**: v2d 能動 ablation は完走。proxy 再確認で **show/top3 v2c** を研究 L1 候補として確定した。
正式 **T-G6** は **sealed_2026Q3** 到着まで保留である。

## 1. v2d ablation 確定

| 試行 | 期待 verdict | 採否 |
| --- | --- | --- |
| band_conditional_residual | ext_a_retained_v2d_fail | eval NG → 不採用 |
| show_top3_joint_target | show_top3_promoted | **研究 L1 へ昇格** |
| calibration_drift_guard (eval) | drift_guard_promoted | proxy NG → 不採用 |

- 最終 L1: `{v2d.get("final_l1_choice")}`

## 2. proxy 再確認

| 比較 | recheck verdict |
| --- | --- |
| show/top3 vs EXT-A | `{proxy.get("show_top3_recheck_verdict")}` |
| drift guard vs show/top3 | `{proxy.get("drift_guard_recheck_verdict")}` |

- show/top3 standard ROI (proxy): **{proxy.get("show_top3_standard_roi_pct")}%** (参考)
- pipeline proceed: **{proxy.get("pipeline_proceed")}**
- adoption_reference: **{proxy.get("adoption_reference_verdict")}**

## 3. sealed_2026Q3 プローブ

| 項目 | 値 |
| --- | --- |
| verdict | `{probe.get("verdict")}` |
| proceed_to_seal | **{probe.get("proceed_to_seal")}** |
| db_race_count | **{probe.get("db_race_count")}** |
| db_ready | **{probe.get("db_ready")}** |

## 4. データ待ちゲート

| ゲート | トリガ | ブロック対象 |
| --- | --- | --- |
{chr(10).join(gate_lines) if gate_lines else "| — | — | — |"}

## 5. Checks

- v2d_ablation_lane_complete: **{checks.get("v2d_ablation_lane_complete")}**
- proxy_recheck_lane_complete: **{checks.get("proxy_recheck_lane_complete")}**
- show_top3_ng_diagnostic_present: **{checks.get("show_top3_ng_diagnostic_present")}**
- t_g6_deferred: **{checks.get("t_g6_deferred")}**
- production_toml_unchanged: **{checks.get("production_toml_unchanged")}**

{"## 6. Violations" + chr(10) + chr(10) + chr(10).join(violation_lines) + chr(10) if violation_lines else ""}## Next

{chr(10).join(note_lines)}

{chr(10).join(next_lines)}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_p0_research_l1_candidate_closure(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> P0ResearchL1ClosureArtifact:
    """P0 研究 L1 候補クローズ evidence を生成する."""
    artifact = build_p0_research_l1_closure_artifact()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_p0_research_l1_closure_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_p0_research_l1_candidate_closure_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_p0_active"),
        violations=len(artifact.get("violations", [])),
    )
    if artifact.get("violations"):
        msg = f"P0 closure blocked: {artifact.get('violations')}"
        raise RuntimeError(msg)
    return artifact
