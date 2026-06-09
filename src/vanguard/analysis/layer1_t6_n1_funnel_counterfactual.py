"""Phase N1: I5 凍結 OOF 上の D6 funnel counterfactual 診断."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

from vanguard.analysis.layer1_t6_i5_preset_backtest import (
    DEFAULT_I5_OOF_ROOT,
    DEFAULT_SETTLEMENT_SUBDIR,
    default_i5_oof_window_paths,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.standard_v31_t6_native_failure_analysis import collect_d6_funnel_analysis

APPROACH = "layer1_t6_n1_funnel_counterfactual"
APPROACH_VERSION = "layer1_t6_n1_funnel_counterfactual_v1"

SOURCE_PHASE = "I5"
ANALYSIS_PHASE = "N1"
INPUT_OOF = "frozen_i5"

DEFAULT_I5_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_n1_funnel_counterfactual_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_n1_funnel_counterfactual_20260603.md")

D6_REFERENCE_ROI_PCT = 87.9
D6_REFERENCE_WINDOW_MIN_ROI_PCT = 83.1

N1Verdict = Literal["funnel_inversion_detected", "strategy_layer_remediation_needed", "no_inversion_detected"]


class N1QuestionAnswer(TypedDict):
    question_id: str
    question: str
    answer: bool
    evidence: str


class N1FunnelCounterfactualArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    analysis_phase: str
    source_phase: str
    input_oof: str
    plan_ref: str
    oof_paths: dict[str, str]
    settlement_dir: str
    d6_gate_reference: dict[str, object]
    funnel: dict[str, object]
    stage_rows: list[dict[str, object]]
    window_stage_rows: list[dict[str, object]]
    bet_type_purchased: list[dict[str, object]]
    purchase_rate: float | None
    selector_inversion: dict[str, object]
    questions: list[N1QuestionAnswer]
    n1_verdict: str
    diagnostic_only: bool
    next_step: str
    prohibition: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _stage_row(stage_rows: list[dict[str, object]], stage_name: str) -> dict[str, object]:
    for row in stage_rows:
        if str(row.get("stage_name", "")) == stage_name:
            return row
    return {}


def load_d6_gate_reference(*, i5_json_path: Path = DEFAULT_I5_JSON) -> dict[str, object]:
    """I5 evidence から D6 ゲート参照値 (固定) を読み込む."""
    if not i5_json_path.is_file():
        return {
            "d6_roi_pct": D6_REFERENCE_ROI_PCT,
            "d6_window_min_roi_pct": D6_REFERENCE_WINDOW_MIN_ROI_PCT,
            "source": "hardcoded_fallback",
        }
    doc = _load_json(i5_json_path)
    judgment = as_dict(doc.get("judgment"))
    gate = as_dict(doc.get("gate"))
    window_min = None
    for row in as_list(gate.get("gates")):
        item = as_dict(row)
        if str(item.get("metric", "")).startswith("D6 窓別 ROI"):
            window_min = as_float(item.get("value"))
            break
    return {
        "d6_roi_pct": as_float(judgment.get("d6_roi_i5_pct"), default=D6_REFERENCE_ROI_PCT),
        "d6_window_min_roi_pct": window_min if window_min is not None else D6_REFERENCE_WINDOW_MIN_ROI_PCT,
        "d6_gate_all_passed": bool(judgment.get("d6_gate_all_passed", False)),
        "source": str(i5_json_path),
    }


def build_n1_questions(
    *,
    stage_rows: list[dict[str, object]],
    bet_type_rows: list[dict[str, object]],
    selector_inversion: dict[str, object],
    window_stage_rows: list[dict[str, object]],
) -> list[N1QuestionAnswer]:
    """N1 の 4 問 (Q1-Q4) に答える."""
    weak_ev = _stage_row(stage_rows, "after_weak_ev_exclusion")
    gate = _stage_row(stage_rows, "after_gate")
    purchased = _stage_row(stage_rows, "purchased")

    wide_row = next((row for row in bet_type_rows if str(row.get("bet_type")) == "wide"), {})
    wide_share = as_float(wide_row.get("stake_share"), default=0.0)
    wide_roi = as_float(wide_row.get("roi_pct"))

    weak_ev_window_inversions = [
        row
        for row in window_stage_rows
        if str(row.get("stage_name")) == "after_weak_ev_exclusion"
        and (inversion_pt := as_float(row.get("inversion_pt"))) is not None
        and inversion_pt > 0.0
    ]
    q1_aggregate = bool(weak_ev.get("excluded_beats_passed"))
    q1_window = len(weak_ev_window_inversions) > 0
    q1_inversion = q1_aggregate or q1_window

    q2_inversion = bool(gate.get("excluded_beats_passed"))

    purchased_excluded_n = as_int(purchased.get("excluded_n"), default=0)
    if purchased_excluded_n > 0:
        q3_inversion = bool(selector_inversion.get("skipped_beats_bought"))
        q3_evidence = (
            f"purchased: skipped ROI {selector_inversion.get('skipped_roi_pct')}% "
            f"vs bought {selector_inversion.get('bought_roi_pct')}% "
            f"(inversion {selector_inversion.get('inversion_pt')}pt)"
        )
    else:
        q3_inversion = False
        q3_evidence = (
            "purchased stage に skipped ticket 0 件 (I5 系列). "
            f"gate-failed pool ROI {gate.get('excluded_roi_pct')}% vs purchased "
            f"{purchased.get('passed_roi_pct')}% (selector skip counterfactual 不可)."
        )

    q4_wide_dominant = wide_share >= 0.5

    return [
        {
            "question_id": "Q1",
            "question": "weak EV exclusion は、利益候補を落としていないか",
            "answer": q1_inversion,
            "evidence": (
                f"aggregate: excluded ROI {weak_ev.get('excluded_roi_pct')}% "
                f"vs passed {weak_ev.get('passed_roi_pct')}% "
                f"(inversion {weak_ev.get('inversion_pt')}pt); "
                f"window inversions at weak_ev: {len(weak_ev_window_inversions)}"
            ),
        },
        {
            "question_id": "Q2",
            "question": "gate は、通すべき候補より落とした候補のほうが高ROIになっていないか",
            "answer": q2_inversion,
            "evidence": (
                f"after_gate: excluded ROI {gate.get('excluded_roi_pct')}% "
                f"vs passed {gate.get('passed_roi_pct')}% "
                f"(inversion {gate.get('inversion_pt')}pt)"
            ),
        },
        {
            "question_id": "Q3",
            "question": "selector は、購入候補より見送り候補のほうが高ROIになっていないか",
            "answer": q3_inversion,
            "evidence": q3_evidence,
        },
        {
            "question_id": "Q4",
            "question": "D6 の不振は bet_type 構成、特に wide 過多で説明できるか",
            "answer": q4_wide_dominant,
            "evidence": (
                f"wide stake_share {wide_share * 100:.1f}% · wide ROI {wide_roi}% "
                f"(purchased stage bet_type breakdown on frozen I5 OOF)"
            ),
        },
    ]


def resolve_n1_verdict(
    *,
    stage_rows: list[dict[str, object]],
    questions: list[N1QuestionAnswer],
    window_stage_rows: list[dict[str, object]],
) -> N1Verdict:
    """N1 診断 verdict を決定する (採用判断は出さない)."""
    aggregate_inversions = [row for row in stage_rows if bool(row.get("excluded_beats_passed"))]
    key_window_stages = {"after_weak_ev_exclusion", "after_gate", "ev_threshold_pass", "after_low_odds_exclusion"}
    window_inversions = [
        row
        for row in window_stage_rows
        if str(row.get("stage_name")) in key_window_stages
        and (inversion_pt := as_float(row.get("inversion_pt"))) is not None
        and inversion_pt > 0.0
    ]
    any_question_yes = any(bool(q.get("answer")) for q in questions)
    if aggregate_inversions or window_inversions or any_question_yes:
        return "funnel_inversion_detected"
    return "strategy_layer_remediation_needed"


def collect_i5_d6_funnel_n1(
    *,
    oof_root: Path = DEFAULT_I5_OOF_ROOT,
    settlement_dir: Path = DEFAULT_SETTLEMENT_SUBDIR,
) -> dict[str, object]:
    """I5 凍結 OOF で D6 funnel counterfactual を収集する."""
    window_to_path = default_i5_oof_window_paths(output_root=oof_root)
    missing = [str(path) for path in window_to_path.values() if not path.is_file()]
    if missing:
        msg = f"I5 凍結 OOF が不足: {missing}"
        raise FileNotFoundError(msg)
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=settlement_dir,
        export_missing=True,
    )
    return collect_d6_funnel_analysis(
        window_to_path=window_to_path,
        settlement_supplements=supplements,
        normalize_budget_jpy=3000,
        include_n1_diagnostics=True,
    )


def build_n1_funnel_counterfactual_artifact(
    *,
    oof_root: Path = DEFAULT_I5_OOF_ROOT,
    settlement_dir: Path = DEFAULT_SETTLEMENT_SUBDIR,
    i5_json_path: Path = DEFAULT_I5_JSON,
    json_path: Path = DEFAULT_JSON,
) -> N1FunnelCounterfactualArtifact:
    """N1 funnel counterfactual artifact を構築し JSON に保存する."""
    funnel = collect_i5_d6_funnel_n1(oof_root=oof_root, settlement_dir=settlement_dir)
    n1_diag = as_dict(funnel.get("n1_diagnostics"))
    stage_rows = cast(list[dict[str, object]], n1_diag.get("stage_rows", []))
    window_stage_rows = cast(list[dict[str, object]], n1_diag.get("window_stage_rows", []))
    bet_type_rows = cast(list[dict[str, object]], n1_diag.get("bet_type_purchased", []))
    selector_inversion = as_dict(n1_diag.get("selector_inversion"))
    purchase_rate = as_float(n1_diag.get("purchase_rate"))

    questions = build_n1_questions(
        stage_rows=stage_rows,
        bet_type_rows=bet_type_rows,
        selector_inversion=selector_inversion,
        window_stage_rows=window_stage_rows,
    )
    n1_verdict = resolve_n1_verdict(
        stage_rows=stage_rows,
        questions=questions,
        window_stage_rows=window_stage_rows,
    )
    gate_ref = load_d6_gate_reference(i5_json_path=i5_json_path)
    window_paths = default_i5_oof_window_paths(output_root=oof_root)

    artifact: N1FunnelCounterfactualArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "analysis_phase": ANALYSIS_PHASE,
        "source_phase": SOURCE_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "oof_paths": {key: str(path) for key, path in window_paths.items()},
        "settlement_dir": str(settlement_dir),
        "d6_gate_reference": gate_ref,
        "funnel": {
            "profile_id": funnel.get("profile_id"),
            "stages": funnel.get("stages"),
            "final_purchased_roi": funnel.get("final_purchased_roi"),
        },
        "stage_rows": stage_rows,
        "window_stage_rows": window_stage_rows,
        "bet_type_purchased": bet_type_rows,
        "purchase_rate": purchase_rate,
        "selector_inversion": selector_inversion,
        "questions": questions,
        "n1_verdict": n1_verdict,
        "diagnostic_only": True,
        "next_step": "N2 I5 OOF + J3/K/L basket overlay offline backtest",
        "prohibition": [
            "本番 TOML 変更",
            "portfolio 差替",
            "gate 閾値採用",
            "selector 採用",
            "券種構成本番変更",
            "実購入ロジック変更",
            "adoption 判定",
            "閾値 grid 最適化 (counterfactual diagnostic only)",
        ],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def render_layer1_t6_n1_funnel_counterfactual_markdown(artifact: N1FunnelCounterfactualArtifact) -> str:
    """N1 evidence Markdown を生成する."""
    gate_ref = as_dict(artifact.get("d6_gate_reference"))
    lines = [
        "# Phase N1: D6 funnel counterfactual (frozen I5 OOF)",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- source_phase: `{artifact.get('source_phase')}`",
        f"- analysis_phase: `{artifact.get('analysis_phase')}`",
        f"- input_oof: `{artifact.get('input_oof')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- n1_verdict: `{artifact.get('n1_verdict')}`",
        f"- diagnostic_only: `{artifact.get('diagnostic_only')}`",
        "",
        "## 1. D6 gate reference (I5 fixed)",
        "",
        "| metric | value |",
        "| --- | ---: |",
        f"| D6 ROI (I5) | {as_float(gate_ref.get('d6_roi_pct')):.1f}% |",
        f"| window min ROI | {as_float(gate_ref.get('d6_window_min_roi_pct')):.1f}% |",
        f"| gate all passed | `{gate_ref.get('d6_gate_all_passed')}` |",
        "",
        "## 2. Funnel stage counterfactual",
        "",
        "| stage | passed_n | passed_roi | excluded_n | excluded_roi | inversion (pt) | excluded > passed |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in artifact.get("stage_rows", []):
        inv = row.get("inversion_pt")
        inv_str = f"{inv:+.1f}" if isinstance(inv, (int, float)) else "-"
        passed_roi = row.get("passed_roi_pct")
        excluded_roi = row.get("excluded_roi_pct")
        lines.append(
            f"| {row.get('stage_name')} | {row.get('passed_n')} | "
            f"{passed_roi:.1f}% | {row.get('excluded_n')} | "
            f"{excluded_roi:.1f}% | {inv_str} | "
            f"{'YES' if row.get('excluded_beats_passed') else 'no'} |"
            if isinstance(passed_roi, (int, float)) and isinstance(excluded_roi, (int, float))
            else f"| {row.get('stage_name')} | - | - | - | - | - | - |"
        )

    lines.extend(
        [
            "",
            f"- purchase_rate (race): {artifact.get('purchase_rate')}",
            "",
            "## 3. Window stability",
            "",
            "| window | stage | passed_roi | excluded_roi | inversion (pt) |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
    )
    for row in artifact.get("window_stage_rows", []):
        passed_roi = row.get("passed_roi_pct")
        excluded_roi = row.get("excluded_roi_pct")
        inv = row.get("inversion_pt")
        if not isinstance(passed_roi, (int, float)) or not isinstance(excluded_roi, (int, float)):
            continue
        inv_str = f"{inv:+.1f}" if isinstance(inv, (int, float)) else "-"
        lines.append(
            f"| {row.get('window')} | {row.get('stage_name')} | {passed_roi:.1f}% | {excluded_roi:.1f}% | {inv_str} |"
        )

    lines.extend(
        [
            "",
            "## 4. Bet type (purchased stage)",
            "",
            "| bet_type | n | stake_share | roi |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for row in artifact.get("bet_type_purchased", []):
        share = as_float(row.get("stake_share"), default=0.0)
        roi = row.get("roi_pct")
        roi_str = f"{roi:.1f}%" if isinstance(roi, (int, float)) else "-"
        lines.append(f"| {row.get('bet_type')} | {row.get('n')} | {share * 100:.1f}% | {roi_str} |")

    sel = as_dict(artifact.get("selector_inversion"))
    lines.extend(
        [
            "",
            "## 5. Selector inversion (bought vs skipped)",
            "",
            f"- bought_roi: {sel.get('bought_roi_pct')}%",
            f"- skipped_roi: {sel.get('skipped_roi_pct')}%",
            f"- inversion_pt: {sel.get('inversion_pt')}",
            f"- skipped_beats_bought: `{sel.get('skipped_beats_bought')}`",
            "",
            "## 6. Questions (Q1-Q4)",
            "",
        ]
    )
    for q in artifact.get("questions", []):
        lines.append(f"- **{q.get('question_id')}**: {q.get('question')} -> `{q.get('answer')}`")
        lines.append(f"  - {q.get('evidence')}")

    lines.extend(
        [
            "",
            "## 7. Verdict",
            "",
            f"- n1_verdict: `{artifact.get('n1_verdict')}`",
            "- diagnostic_only: `True`",
            "",
            "> D6 failure is not fully explained by Layer1 score quality.",
            "> Funnel-level inversion was evaluated on frozen I5 OOF.",
            "> No production TOML change.",
            "> No gate threshold adoption.",
            "> No selector adoption.",
            "> No bet composition change.",
            "> No purchase logic change.",
            "",
            f"- next_step: **{artifact.get('next_step')}**",
            "",
            "### 禁止 (継続)",
            "",
        ]
    )
    for item in artifact.get("prohibition", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
