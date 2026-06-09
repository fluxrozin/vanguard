"""Phase N4: D6 gate 再判定 · Phase N 正式クローズ · E5 再開可否 (診断専用)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

from vanguard.analysis.layer1_t6_n2_basket_overlay import (
    D6_PURCHASE_RATE_MINIMUM,
    D6_ROI_GATE_MINIMUM,
    D6_WINDOW_ROI_MINIMUM_PCT,
)
from vanguard.analysis.layer1_t6_n3_strategy_backtest import N2_FIXED_CONCLUSION
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.t6_native_evaluation import evaluate_d6_gates_g2_full

APPROACH = "layer1_t6_n4_gate_decision"
APPROACH_VERSION = "layer1_t6_n4_gate_decision_v1"

SOURCE_PHASE = "I5"
ANALYSIS_PHASE = "N4"
INPUT_OOF = "frozen_i5"

DEFAULT_I5_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_N2_JSON = Path("artifacts/monitoring/layer1_t6_n2_basket_overlay_20260603.json")
DEFAULT_N3_JSON = Path("artifacts/monitoring/layer1_t6_n3_strategy_backtest_20260603.json")
DEFAULT_N1_JSON = Path("artifacts/monitoring/layer1_t6_n1_funnel_counterfactual_20260603.json")
DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_n4_gate_decision_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_n4_gate_decision_20260603.md")

N4Verdict = Literal["d6_gate_recheck_failed", "d6_gate_recheck_passed"]
E5Reopen = Literal["not_approved", "approved"]
ApprovalStatus = Literal["not_approved", "approved"]

PHASE_N_CLOSURE_NG = "phase_n_closed_ng"


class N4GateDecisionArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    analysis_phase: str
    source_phase: str
    input_oof: str
    plan_ref: str
    references: dict[str, str]
    n2_fixed_conclusion: dict[str, object]
    phase_n_summary: dict[str, object]
    i5_d6_gate_recheck: dict[str, object]
    judgment_table: list[dict[str, object]]
    n3_counterfactual_review: dict[str, object]
    n4_verdict: str
    e5_reopen: str
    adoption: str
    production_activation: str
    phase_n_closure: str
    verdict_rationale: str
    conclusion_lines: list[str]
    diagnostic_only: bool
    next_lanes: list[str]
    prohibition: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _gate_passed_label(passed: bool | None) -> str:
    if passed is True:
        return "PASS"
    if passed is False:
        return "NG"
    return "N/A"


def _build_i5_d6_gate_recheck(i5_doc: dict[str, object]) -> dict[str, object]:
    gate_block = as_dict(i5_doc.get("gate"))
    gates = as_list(gate_block.get("gates"))
    compliance_path = Path(str(i5_doc.get("compliance_json", "")))
    unified_path = Path(str(i5_doc.get("unified_json", "")))
    compliance_passed = False
    future_info_passed: bool | None = None
    if compliance_path.is_file():
        compliance_passed = bool(_load_json(compliance_path).get("compliance_passed"))
    audit_path = Path("artifacts/monitoring/layer1_feature_manifest_audit_t6_native_g2_20260603.json")
    if audit_path.is_file():
        for item in as_list(_load_json(audit_path).get("checks")):
            row = as_dict(item)
            if str(row.get("check_id", "")) == "future_information":
                future_info_passed = str(row.get("status", "")) == "pass"
    recheck_gates: list[dict[str, object]] = []
    if unified_path.is_file():
        unified_doc = _load_json(unified_path)
        recheck_gates = cast(
            list[dict[str, object]],
            evaluate_d6_gates_g2_full(
                unified_doc,
                compliance_passed=compliance_passed,
                future_info_passed=future_info_passed,
            ),
        )
    all_passed = all(row.get("passed") is True for row in recheck_gates if row.get("passed") is not None)
    return {
        "i5_gate_artifact_all_passed": gate_block.get("all_passed"),
        "n4_recheck_all_passed": all_passed,
        "gates_i5_artifact": gates,
        "gates_n4_recheck": recheck_gates,
        "unified_json": str(unified_path),
        "compliance_json": str(compliance_path),
        "note": "N4 formal D6 gate re-evaluation on frozen I5 unified BT",
    }


def _win_focus_gate_detail(win_focus: dict[str, object]) -> dict[str, object]:
    roi_pct = as_float(win_focus.get("ticket_roi_pct"))
    window_min = as_float(win_focus.get("window_min_roi_pct"))
    pr = as_float(win_focus.get("purchase_rate_race"))
    pr_pct = pr * 100.0 if pr is not None else None
    gate = as_dict(win_focus.get("gate_proxy"))
    roi_ok = roi_pct is not None and roi_pct >= D6_ROI_GATE_MINIMUM * 100.0
    window_ok = window_min is not None and window_min >= D6_WINDOW_ROI_MINIMUM_PCT
    pr_ok = pr_pct is not None and pr_pct >= D6_PURCHASE_RATE_MINIMUM * 100.0
    return {
        "roi_pct": roi_pct,
        "roi_ok": roi_ok,
        "window_min_roi_pct": window_min,
        "window_ok": window_ok,
        "purchase_rate_pct": pr_pct,
        "purchase_rate_ok": pr_ok,
        "gate_proxy_all_passed": gate.get("proxy_all_passed"),
        "sensitivity_only": True,
        "e5_candidate": False,
        "reason": (
            "ROI >= 100% だが window min < 90% のため sensitivity only"
            if roi_ok and not window_ok
            else "gate proxy 未達"
        ),
    }


def build_judgment_table(
    *,
    i5_doc: dict[str, object],
    n2_doc: dict[str, object],
    n3_doc: dict[str, object],
) -> list[dict[str, object]]:
    """N4 必須判定表を構築する."""
    gate_recheck = _build_i5_d6_gate_recheck(i5_doc)
    d6_ref = as_dict(n3_doc.get("d6_gate_reference"))
    scenarios = as_dict(n3_doc.get("scenarios"))
    win_focus = as_dict(scenarios.get("N3_i5_win_focus_sensitivity"))
    win_plus = as_dict(scenarios.get("N3_i5_win_plus_wide_sensitivity"))
    no_l2 = as_dict(scenarios.get("N3_i5_no_l2_overlay"))
    current = as_dict(scenarios.get("N3_i5_current_4preset"))
    portfolio = as_dict(current.get("portfolio"))
    n3_verdict = str(n3_doc.get("n3_verdict", ""))

    win_detail = _win_focus_gate_detail(win_focus)
    n2_scenarios = as_dict(n2_doc.get("scenarios"))
    l2 = as_dict(n2_scenarios.get("N2_D6_i5_L2_overlay"))
    p1 = as_dict(n2_scenarios.get("N2_D6_i5_P1_wide_top3_overlay"))

    has_pass_candidate = n3_verdict == "strategy_counterfactual_pass_candidate_found"

    return [
        {
            "target": "I5 current D6",
            "status": "gate_ng",
            "detail": (
                f"ROI {as_float(d6_ref.get('d6_roi_pct')):.1f}% · "
                f"window min {as_float(d6_ref.get('d6_window_min_roi_pct')):.1f}% · "
                f"gate all passed={d6_ref.get('d6_gate_all_passed')}"
            ),
            "metrics": {
                "roi_pct": d6_ref.get("d6_roi_pct"),
                "window_min_roi_pct": d6_ref.get("d6_window_min_roi_pct"),
                "gate_all_passed": gate_recheck.get("n4_recheck_all_passed"),
            },
        },
        {
            "target": "N3 win_focus",
            "status": "sensitivity_only",
            "detail": (
                f"ROI {as_float(win_detail.get('roi_pct')):.1f}% (OK={win_detail.get('roi_ok')}) · "
                f"window min {as_float(win_detail.get('window_min_roi_pct')):.1f}% "
                f"(OK={win_detail.get('window_ok')}) · {win_detail.get('reason')}"
            ),
            "metrics": win_detail,
        },
        {
            "target": "N3 win+wide",
            "status": "gate_ng",
            "detail": (
                f"ROI {as_float(win_plus.get('ticket_roi_pct')):.1f}% < 100% · "
                f"window min {as_float(win_plus.get('window_min_roi_pct')):.1f}%"
            ),
            "metrics": {
                "roi_pct": win_plus.get("ticket_roi_pct"),
                "window_min_roi_pct": win_plus.get("window_min_roi_pct"),
                "gate_proxy_all_passed": win_plus.get("gate_proxy_all_passed"),
            },
        },
        {
            "target": "L2/P1 overlay",
            "status": "excluded",
            "detail": (
                f"N2/N3 固定除外 · L2 {as_float(l2.get('ticket_roi')) * 100:.1f}% · "
                f"P1 {as_float(p1.get('ticket_roi')) * 100:.1f}% · "
                f"skipped={no_l2.get('l2_skipped_roi_pct')}%"
            ),
            "metrics": {
                "l2_roi_pct": (as_float(l2.get("ticket_roi")) or 0.0) * 100.0,
                "p1_roi_pct": (as_float(p1.get("ticket_roi")) or 0.0) * 100.0,
                "phase_m_unchanged": True,
            },
        },
        {
            "target": "4 preset portfolio",
            "status": "no_pass_candidate",
            "detail": (
                f"portfolio ROI {as_float(portfolio.get('portfolio_roi_pct')):.1f}% · "
                f"N3 verdict={n3_verdict} · pass candidate={has_pass_candidate}"
            ),
            "metrics": {
                "portfolio_roi_pct": portfolio.get("portfolio_roi_pct"),
                "n3_verdict": n3_verdict,
            },
        },
        {
            "target": "E5 reopen",
            "status": "not_approved",
            "detail": "D6 gate 未達 · N3 counterfactual に valid pass candidate なし",
            "metrics": {},
        },
        {
            "target": "adoption",
            "status": "not_approved",
            "detail": "Phase N 正式クローズ NG · freeze / 本番反映不可",
            "metrics": {},
        },
        {
            "target": "production activation",
            "status": "not_approved",
            "detail": "本番 TOML / portfolio / 購入ロジック変更なし",
            "metrics": {},
        },
    ]


def resolve_n4_decision(
    *,
    i5_gate_recheck: dict[str, object],
    n3_doc: dict[str, object],
) -> tuple[N4Verdict, E5Reopen, ApprovalStatus, ApprovalStatus, str, list[str]]:
    """N4 正式判定を決定する."""
    n4_recheck_passed = i5_gate_recheck.get("n4_recheck_all_passed") is True
    n3_verdict = str(n3_doc.get("n3_verdict", ""))
    has_pass_candidate = n3_verdict == "strategy_counterfactual_pass_candidate_found"

    if n4_recheck_passed and has_pass_candidate:
        n4_verdict: N4Verdict = "d6_gate_recheck_passed"
        e5: E5Reopen = "approved"
        adoption: ApprovalStatus = "not_approved"
        production: ApprovalStatus = "not_approved"
        rationale = "D6 gate re-check PASS かつ N3 pass candidate 検出 — 合議後に E5 再評価可 (adoption ではない)"
        lines = [
            "N4 verdict: d6_gate_recheck_passed",
            "E5 reopening may proceed after council review.",
            "Adoption and production activation remain not approved until explicit approval.",
        ]
        return n4_verdict, e5, adoption, production, rationale, lines

    n4_verdict = "d6_gate_recheck_failed"
    e5 = "not_approved"
    adoption = "not_approved"
    production = "not_approved"
    d6_ref = as_dict(n3_doc.get("d6_gate_reference"))
    rationale = (
        f"I5 D6 gate re-check NG (ROI {as_float(d6_ref.get('d6_roi_pct')):.1f}%, "
        f"window min {as_float(d6_ref.get('d6_window_min_roi_pct')):.1f}%). "
        f"N3 verdict={n3_verdict}. No valid E5 pass candidate."
    )
    lines = [
        "N4 verdict: d6_gate_recheck_failed",
        "I5 D6 remains below the D6 adoption gate.",
        "N3 counterfactuals did not produce a valid pass candidate.",
        "Win-focus signal reached ROI >= 100% but failed the window-min criterion and remains sensitivity-only.",
        "L2/P1 overlays remain rejected for D6 remediation.",
        "E5 reopening is not approved.",
        "No production TOML change.",
        "No portfolio replacement.",
        "No gate threshold adoption.",
        "No selector adoption.",
        "No bet composition production change.",
        "No purchase logic change.",
    ]
    return n4_verdict, e5, adoption, production, rationale, lines


def build_n4_gate_decision_artifact(
    *,
    i5_json_path: Path = DEFAULT_I5_JSON,
    n2_json_path: Path = DEFAULT_N2_JSON,
    n3_json_path: Path = DEFAULT_N3_JSON,
    json_path: Path = DEFAULT_JSON,
) -> N4GateDecisionArtifact:
    """N4 gate decision artifact を構築し JSON に保存する."""
    for path, label in (
        (i5_json_path, "I5"),
        (n2_json_path, "N2"),
        (n3_json_path, "N3"),
    ):
        if not path.is_file():
            msg = f"{label} JSON が存在しない: {path}"
            raise FileNotFoundError(msg)

    i5_doc = _load_json(i5_json_path)
    n2_doc = _load_json(n2_json_path)
    n3_doc = _load_json(n3_json_path)

    i5_gate_recheck = _build_i5_d6_gate_recheck(i5_doc)
    judgment_table = build_judgment_table(i5_doc=i5_doc, n2_doc=n2_doc, n3_doc=n3_doc)
    n4_verdict, e5_reopen, adoption, production_activation, rationale, conclusion_lines = resolve_n4_decision(
        i5_gate_recheck=i5_gate_recheck,
        n3_doc=n3_doc,
    )

    phase_n_summary = {
        "N0": "consensus_fixed",
        "N1": _load_json(DEFAULT_N1_JSON).get("n1_verdict", "unknown") if DEFAULT_N1_JSON.is_file() else "unknown",
        "N2": n2_doc.get("n2_verdict"),
        "N3": n3_doc.get("n3_verdict"),
        "N4": n4_verdict,
        "closure": PHASE_N_CLOSURE_NG if n4_verdict == "d6_gate_recheck_failed" else "pending_council",
    }

    artifact: N4GateDecisionArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "analysis_phase": ANALYSIS_PHASE,
        "source_phase": SOURCE_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "references": {
            "i5_json": str(i5_json_path),
            "n2_json": str(n2_json_path),
            "n3_json": str(n3_json_path),
        },
        "n2_fixed_conclusion": N2_FIXED_CONCLUSION,
        "phase_n_summary": phase_n_summary,
        "i5_d6_gate_recheck": i5_gate_recheck,
        "judgment_table": judgment_table,
        "n3_counterfactual_review": {
            "n3_verdict": n3_doc.get("n3_verdict"),
            "verdict_rationale": n3_doc.get("verdict_rationale"),
            "comparison": n3_doc.get("comparison"),
        },
        "n4_verdict": n4_verdict,
        "e5_reopen": e5_reopen,
        "adoption": adoption,
        "production_activation": production_activation,
        "phase_n_closure": PHASE_N_CLOSURE_NG if n4_verdict == "d6_gate_recheck_failed" else "open_pending_e5",
        "verdict_rationale": rationale,
        "conclusion_lines": conclusion_lines,
        "diagnostic_only": True,
        "next_lanes": [
            "P0 / Doctrine W1 (w23 DB 到達後)",
            "新 selector 設計 / preset 再設計の上位方針検討",
            "Phase M 日次 shadow 継続 (定義変更なし)",
        ],
        "prohibition": [
            "本番 TOML 変更",
            "portfolio 差替",
            "gate 閾値採用",
            "selector 採用",
            "券種構成本番変更",
            "実購入ロジック変更",
            "adoption 判定",
            "本番 shadow run 本番化",
            "Phase M L2 slice 定義変更",
        ],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return artifact


def render_layer1_t6_n4_gate_decision_markdown(artifact: N4GateDecisionArtifact) -> str:
    """N4 evidence Markdown を生成する."""
    gate_recheck = as_dict(artifact.get("i5_d6_gate_recheck"))
    lines = [
        "# Phase N4: D6 gate re-evaluation · Phase N closure",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- source_phase: `{artifact.get('source_phase')}`",
        f"- analysis_phase: `{artifact.get('analysis_phase')}`",
        f"- input_oof: `{artifact.get('input_oof')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- n4_verdict: `{artifact.get('n4_verdict')}`",
        f"- e5_reopen: `{artifact.get('e5_reopen')}`",
        f"- adoption: `{artifact.get('adoption')}`",
        f"- production_activation: `{artifact.get('production_activation')}`",
        f"- phase_n_closure: `{artifact.get('phase_n_closure')}`",
        f"- diagnostic_only: `{artifact.get('diagnostic_only')}`",
        "",
        "## 1. Phase N summary (N0-N4)",
        "",
        "| step | verdict |",
        "| --- | --- |",
    ]
    summary = as_dict(artifact.get("phase_n_summary"))
    for step in ("N0", "N1", "N2", "N3", "N4"):
        lines.append(f"| {step} | `{summary.get(step, '')}` |")
    lines.append(f"| closure | `{summary.get('closure')}` |")

    lines.extend(
        [
            "",
            "## 2. D6 gate re-check (I5 frozen unified)",
            "",
            f"- I5 gate artifact all_passed: `{gate_recheck.get('i5_gate_artifact_all_passed')}`",
            f"- N4 re-check all_passed: `{gate_recheck.get('n4_recheck_all_passed')}`",
            "",
            "| metric | minimum | value | passed |",
            "| --- | --- | ---: | --- |",
        ]
    )
    for row in as_list(gate_recheck.get("gates_n4_recheck")):
        item = as_dict(row)
        passed = item.get("passed")
        val = item.get("value")
        val_fmt = f"{val:.2f}" if isinstance(val, (int, float)) else str(val)
        passed_label = _gate_passed_label(passed if isinstance(passed, bool) else None)
        lines.append(f"| {item.get('metric')} | {item.get('minimum')} | {val_fmt} | `{passed_label}` |")

    lines.extend(
        [
            "",
            "## 3. N4 judgment table (required)",
            "",
            "| target | status | detail |",
            "| --- | --- | --- |",
        ]
    )
    for row in artifact.get("judgment_table", []):
        item = as_dict(row)
        lines.append(f"| {item.get('target')} | `{item.get('status')}` | {item.get('detail')} |")

    lines.extend(
        [
            "",
            "## 4. N2 fixed premise",
            "",
        ]
    )
    n2_fixed = as_dict(artifact.get("n2_fixed_conclusion"))
    lines.append(f"- {n2_fixed.get('summary')}")

    lines.extend(
        [
            "",
            "## 5. Conclusion",
            "",
        ]
    )
    for line in artifact.get("conclusion_lines", []):
        lines.append(f"- {line}")

    lines.extend(
        [
            "",
            f"- rationale: {artifact.get('verdict_rationale')}",
            "",
            "## 6. Next lanes (outside Phase N)",
            "",
        ]
    )
    for lane in artifact.get("next_lanes", []):
        lines.append(f"- {lane}")

    lines.extend(
        [
            "",
            "## 7. Prohibition (continued)",
            "",
        ]
    )
    for item in artifact.get("prohibition", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
