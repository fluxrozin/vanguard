"""Phase T T6-B — promoted candidate 送客の正式クローズ evidence."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import structlog

from vanguard.analysis.object_coercion import as_dict, as_str

logger = structlog.get_logger()

APPROACH = "phase_t_t6b_handoff_closure"
RELEASE_SCOPE = "Release_B_admin_only_experimental"

PROMOTED_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
FEATURE_SET_ID = "FT-T-PURE-EXT-A"
POLICY_ID = "top2_per_race"

EXT_A_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json")
EXT_B_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_ext_b_feature_ablation_20260608.json")
FOCAL_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_focal_loss_ablation_20260608.json")
V2C_CALIBRATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json")
T6B_PREFLIGHT_JSON = Path("artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json")
T6B_LIMITED_BT_JSON = Path("artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json")
ACTIVATION_DESIGN_JSON = Path("artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json")
RUNTIME_GUARD_JSON = Path("artifacts/monitoring/phase_t_release_b_runtime_guard_20260605.json")
DRY_RUN_ACTIVATION_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json")
DRY_RUN_LOG_REVIEW_JSON = Path("artifacts/monitoring/phase_t_release_b_dry_run_log_review_20260605.json")
LIVE_MICRO_JSON = Path("artifacts/monitoring/phase_t_release_b_live_micro_experiment_readiness_20260608.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6b_handoff_closure_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6b_handoff_closure_20260608.md")

EXPECTED_ABLATION_VERDICTS: dict[str, str] = {
    "ext_a": "ext_a_promoted",
    "ext_b": "ext_a_retained",
    "focal": "ext_a_retained_weak_focal",
}


class HandoffClosureArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    release_scope: str
    handoff_status: str
    verdict: str
    promoted_candidate: dict[str, str]
    prerequisite_chain: list[dict[str, object]]
    ablation_summary: dict[str, object]
    t6b_gates: dict[str, object]
    release_b_readiness: dict[str, object]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]
    next_actions: list[str]


def _load_json(path: Path) -> dict[str, object]:
    if not path.is_file():
        msg = f"prerequisite json missing: {path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _ablation_promoted_id(payload: dict[str, object]) -> str:
    verdict = as_dict(payload.get("ablation_verdict"))
    return as_str(verdict.get("promoted_candidate_id"))


def _ablation_verdict_key(payload: dict[str, object]) -> str:
    verdict = as_dict(payload.get("ablation_verdict"))
    return as_str(verdict.get("verdict"))


def _candidate_id_from_t6b(payload: dict[str, object]) -> str:
    candidate = as_dict(payload.get("candidate"))
    return as_str(candidate.get("candidate_id"))


def _release_b_prerequisite_status(label: str, payload: dict[str, object]) -> str:
    if label == "activation_design":
        return as_str(as_dict(payload.get("final_decision")).get("activation_design_status"))
    if label == "runtime_guard":
        return as_str(as_dict(payload.get("runtime_guard_contract")).get("runtime_guard_status"))
    if label == "dry_run_activation":
        return as_str(as_dict(payload.get("verification")).get("verdict"))
    if label == "dry_run_log_review":
        return as_str(as_dict(payload.get("log_review")).get("verdict"))
    return ""


def _is_release_b_prerequisite_pass(status: str) -> bool:
    return status in {"ready", "PASS", "pass"}


def verify_handoff_prerequisites() -> tuple[list[str], dict[str, object]]:
    """T6-B 送客クローズの前提 artifact を検証する."""
    violations: list[str] = []
    refs: dict[str, object] = {}

    ext_a = _load_json(EXT_A_ABLATION_JSON)
    ext_b = _load_json(EXT_B_ABLATION_JSON)
    focal = _load_json(FOCAL_ABLATION_JSON)
    t6b = _load_json(T6B_LIMITED_BT_JSON)
    live_micro = _load_json(LIVE_MICRO_JSON)

    refs["ext_a_ablation"] = str(EXT_A_ABLATION_JSON)
    refs["ext_b_ablation"] = str(EXT_B_ABLATION_JSON)
    refs["focal_ablation"] = str(FOCAL_ABLATION_JSON)
    refs["t6b_limited_bt"] = str(T6B_LIMITED_BT_JSON)
    refs["live_micro_readiness"] = str(LIVE_MICRO_JSON)

    ablation_payloads = {
        "ext_a": ext_a,
        "ext_b": ext_b,
        "focal": focal,
    }
    for key, payload in ablation_payloads.items():
        expected_verdict = EXPECTED_ABLATION_VERDICTS[key]
        actual_verdict = _ablation_verdict_key(payload)
        if actual_verdict != expected_verdict:
            violations.append(f"ablation_verdict_mismatch:{key}:{actual_verdict}")
        promoted = _ablation_promoted_id(payload)
        if promoted != PROMOTED_CANDIDATE_ID:
            violations.append(f"ablation_promoted_mismatch:{key}:{promoted}")

    v2c = _load_json(V2C_CALIBRATION_JSON)
    refs["v2c_calibration"] = str(V2C_CALIBRATION_JSON)
    t_x1_re = as_dict(as_dict(v2c.get("v2c_verdict")).get("t_x1_re_eval"))
    if as_str(t_x1_re.get("verdict")) != "PASS":
        violations.append("t_x1_v2c_not_pass")

    t6b_candidate = _candidate_id_from_t6b(t6b)
    if t6b_candidate != PROMOTED_CANDIDATE_ID:
        violations.append(f"t6b_candidate_mismatch:{t6b_candidate}")

    t_x2 = as_dict(t6b.get("t_x2"))
    t_x3 = as_dict(t6b.get("t_x3"))
    if not bool(t_x2.get("t_x2_pass")):
        violations.append("t_x2_not_pass")
    if not bool(t_x3.get("t_x3_pass")):
        violations.append("t_x3_not_pass")

    release_b_checks: dict[str, object] = {}
    for label, path in (
        ("activation_design", ACTIVATION_DESIGN_JSON),
        ("runtime_guard", RUNTIME_GUARD_JSON),
        ("dry_run_activation", DRY_RUN_ACTIVATION_JSON),
        ("dry_run_log_review", DRY_RUN_LOG_REVIEW_JSON),
    ):
        payload = _load_json(path)
        refs[label] = str(path)
        status = _release_b_prerequisite_status(label, payload)
        release_b_checks[label] = status
        if not _is_release_b_prerequisite_pass(status):
            violations.append(f"release_b_prerequisite_not_pass:{label}:{status}")

    live_verdict = as_dict(live_micro.get("verification"))
    if not bool(live_verdict.get("all_pass")) or as_str(live_verdict.get("verdict")) != "PASS":
        violations.append("live_micro_readiness_not_pass")
    live_fixed = as_dict(live_micro.get("live_micro_fixed"))
    if as_str(live_fixed.get("candidate")) != PROMOTED_CANDIDATE_ID:
        violations.append("live_micro_candidate_mismatch")

    refs["release_b_checks"] = release_b_checks
    return violations, refs


def evaluate_handoff_closure(*, violations: list[str]) -> tuple[str, str, list[str]]:
    """送客クローズ verdict を返す."""
    if violations:
        return "handoff_closure_blocked", "OPEN", ["resolve_prerequisite_violations"]
    notes = [
        "T5 ablation レーンは EXT-A で確定. EXT-B / focal は research-only.",
        "T6-B 限定 BT は T-X2/T-X3 PASS 済み.",
        "Release B は admin-only experimental. T-G6 / Release C は別工程.",
        "本番 TOML / production_flag は変更しない.",
    ]
    next_actions = [
        "continue_release_b_live_micro_manual_purchase_ops",
        "defer_t_g6_until_sealed_2026Q3",
    ]
    return "t6_b_handoff_closed", "CLOSED", notes + next_actions


def build_handoff_closure_artifact() -> HandoffClosureArtifact:
    """T6-B 送客クローズ artifact を構築する."""
    violations, refs = verify_handoff_prerequisites()
    verdict, handoff_status, tail_notes = evaluate_handoff_closure(violations=violations)
    notes, next_actions = tail_notes[:4], tail_notes[4:]

    ext_a = _load_json(EXT_A_ABLATION_JSON)
    ext_b = _load_json(EXT_B_ABLATION_JSON)
    focal = _load_json(FOCAL_ABLATION_JSON)
    t6b = _load_json(T6B_LIMITED_BT_JSON)

    t_x2 = as_dict(t6b.get("t_x2"))
    t_x3 = as_dict(t6b.get("t_x3"))
    release_b_checks = cast(dict[str, object], refs.get("release_b_checks", {}))

    checks = {
        "ext_a_promoted": _ablation_verdict_key(ext_a) == EXPECTED_ABLATION_VERDICTS["ext_a"],
        "ext_b_retained_ext_a": _ablation_verdict_key(ext_b) == EXPECTED_ABLATION_VERDICTS["ext_b"],
        "focal_retained_ext_a": _ablation_verdict_key(focal) == EXPECTED_ABLATION_VERDICTS["focal"],
        "promoted_candidate_consistent": all(
            _ablation_promoted_id(payload) == PROMOTED_CANDIDATE_ID for payload in (ext_a, ext_b, focal)
        ),
        "t_x2_pass": bool(t_x2.get("t_x2_pass")),
        "t_x3_pass": bool(t_x3.get("t_x3_pass")),
        "release_b_activation_ready": release_b_checks.get("activation_design") == "ready",
        "live_micro_readiness_pass": verdict == "t6_b_handoff_closed",
        "t6_b_eligible": verdict == "t6_b_handoff_closed",
        "t_g6_deferred": True,
    }

    return HandoffClosureArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        release_scope=RELEASE_SCOPE,
        handoff_status=handoff_status,
        verdict=verdict,
        promoted_candidate={
            "candidate_id": PROMOTED_CANDIDATE_ID,
            "feature_set_id": FEATURE_SET_ID,
            "policy_id": POLICY_ID,
            "detection_score_col": "detection_score_raw",
            "probability_score_col": "calibrated_score",
        },
        prerequisite_chain=[
            {"step": "T-X1 v2c", "artifact": str(V2C_CALIBRATION_JSON)},
            {"step": "T5 EXT-A ablation", "artifact": str(EXT_A_ABLATION_JSON)},
            {"step": "T5 EXT-B ablation", "artifact": str(EXT_B_ABLATION_JSON)},
            {"step": "T5 focal ablation", "artifact": str(FOCAL_ABLATION_JSON)},
            {"step": "T6-B preflight", "artifact": str(T6B_PREFLIGHT_JSON)},
            {"step": "T6-B limited BT", "artifact": str(T6B_LIMITED_BT_JSON)},
            {"step": "Release B activation design", "artifact": str(ACTIVATION_DESIGN_JSON)},
            {"step": "Release B runtime guard", "artifact": str(RUNTIME_GUARD_JSON)},
            {"step": "Release B dry-run activation", "artifact": str(DRY_RUN_ACTIVATION_JSON)},
            {"step": "Release B dry-run log review", "artifact": str(DRY_RUN_LOG_REVIEW_JSON)},
            {"step": "Release B live micro readiness", "artifact": str(LIVE_MICRO_JSON)},
        ],
        ablation_summary={
            "ext_a_verdict": _ablation_verdict_key(ext_a),
            "ext_b_verdict": _ablation_verdict_key(ext_b),
            "focal_verdict": _ablation_verdict_key(focal),
            "final_promoted_candidate_id": PROMOTED_CANDIDATE_ID,
            "research_only_ablations": ["FT-T-PURE-EXT-B", "focal_loss_gamma_2"],
        },
        t6b_gates={
            "t_x2_pass": bool(t_x2.get("t_x2_pass")),
            "t_x3_pass": bool(t_x3.get("t_x3_pass")),
            "release_b_experimental_eligible": as_str(
                as_dict(t6b.get("release_b_decision")).get("verdict", "release_b_experimental_eligible")
            ),
        },
        release_b_readiness=release_b_checks,
        checks=checks,
        violations=violations,
        notes=notes,
        next_actions=next_actions,
    )


def render_handoff_closure_markdown(artifact: HandoffClosureArtifact) -> str:
    """T6-B 送客クローズ evidence Markdown."""
    promoted = artifact.get("promoted_candidate", {})
    ablation = artifact.get("ablation_summary", {})
    t6b = artifact.get("t6b_gates", {})
    checks = artifact.get("checks", {})
    release_b = artifact.get("release_b_readiness", {})
    chain_lines = "\n".join(
        f"| {row.get('step')} | `{row.get('artifact')}` |" for row in artifact.get("prerequisite_chain", [])
    )
    note_lines = [f"- {note}" for note in artifact.get("notes", [])]
    next_lines = [f"- {action}" for action in artifact.get("next_actions", [])]
    violation_lines = [f"- `{v}`" for v in artifact.get("violations", [])]

    lines = [
        "# Phase T T6-B — Handoff Closure (Release B)",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- plan: [`v38_phase_t_strong_l1_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)",
        "- T6-B BT: [`phase_t_t6b_limited_backtest_20260605.md`](./phase_t_t6b_limited_backtest_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **verdict** | **{artifact.get('verdict')}** |",
        f"| **handoff_status** | **{artifact.get('handoff_status')}** |",
        f"| **release scope** | `{artifact.get('release_scope')}` |",
        f"| **promoted candidate** | `{promoted.get('candidate_id')}` |",
        f"| **feature set** | `{promoted.get('feature_set_id')}` |",
        f"| **policy** | `{promoted.get('policy_id')}` |",
        "",
        "**要点**: T5 ablation 完了後、**EXT-A v2c + top2** を T6-B 正式送客候補として確定する。",
        "正式本番採用 (T-G6) とは別レーンである。",
        "",
        "## 1. Ablation 確定",
        "",
        "| ablation | verdict | promoted |",
        "| --- | --- | --- |",
        f"| EXT-A | `{ablation.get('ext_a_verdict')}` | `{ablation.get('final_promoted_candidate_id')}` |",
        f"| EXT-B | `{ablation.get('ext_b_verdict')}` | `{ablation.get('final_promoted_candidate_id')}` |",
        f"| focal (gamma=2) | `{ablation.get('focal_verdict')}` | `{ablation.get('final_promoted_candidate_id')}` |",
        "",
        f"- research-only: {ablation.get('research_only_ablations')}",
        "",
        "## 2. T6-B gates",
        "",
        f"- T-X2: **{t6b.get('t_x2_pass')}**",
        f"- T-X3: **{t6b.get('t_x3_pass')}**",
        f"- experimental eligible: **{t6b.get('release_b_experimental_eligible')}**",
        "",
        "## 3. Release B readiness chain",
        "",
        f"- activation design: **{release_b.get('activation_design')}**",
        f"- runtime guard: **{release_b.get('runtime_guard')}**",
        f"- dry-run activation: **{release_b.get('dry_run_activation')}**",
        f"- dry-run log review: **{release_b.get('dry_run_log_review')}**",
        "",
        "## 4. Prerequisite chain",
        "",
        "| step | artifact |",
        "| --- | --- |",
        chain_lines,
        "",
        "## 5. Checks",
        "",
        f"- t6_b_eligible: **{checks.get('t6_b_eligible')}**",
        f"- promoted_candidate_consistent: **{checks.get('promoted_candidate_consistent')}**",
        f"- live_micro_readiness_pass: **{checks.get('live_micro_readiness_pass')}**",
        f"- t_g6_deferred: **{checks.get('t_g6_deferred')}**",
        "",
    ]
    if violation_lines:
        lines.extend(["## 6. Violations", "", *violation_lines, ""])
    lines.extend(
        [
            "## Next",
            "",
            *note_lines,
            "",
            *next_lines,
            "",
            f"JSON 正本: `{DEFAULT_JSON}`",
        ]
    )
    return "\n".join(lines) + "\n"


def run_phase_t_t6b_handoff_closure(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> HandoffClosureArtifact:
    """T6-B 送客クローズ evidence を生成する."""
    artifact = build_handoff_closure_artifact()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_handoff_closure_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t6b_handoff_closure_complete",
        verdict=artifact.get("verdict"),
        handoff_status=artifact.get("handoff_status"),
        violations=len(artifact.get("violations", [])),
    )
    if artifact.get("violations"):
        msg = f"T6-B handoff closure blocked: {artifact.get('violations')}"
        raise RuntimeError(msg)
    return artifact
