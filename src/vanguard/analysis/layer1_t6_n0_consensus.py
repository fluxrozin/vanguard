"""Phase N0: Phase I 完走後の合議結論 · Phase N 解禁範囲の固定."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

from vanguard.analysis.object_coercion import as_dict, as_float, as_list, as_str

APPROACH = "layer1_t6_n0_consensus"
APPROACH_VERSION = "layer1_t6_n0_consensus_v1"

D6_ROI_GATE_MINIMUM_PCT = 100.0
D6_WINDOW_ROI_MINIMUM_PCT = 90.0

DEFAULT_I5_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_FAILURE_JSON = Path("artifacts/monitoring/standard_v31_t6_native_failure_analysis_20260603.json")
DEFAULT_J35_JSON = Path("artifacts/monitoring/t6_native_ev_prototype_basket_diagnostic_20260603.json")
DEFAULT_L_JSON = Path("artifacts/monitoring/t6_native_ev_phase_l_conclusion_20260603.json")
DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_n0_consensus_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_n0_consensus_20260603.md")

PHASE_N_STEPS: tuple[tuple[str, str, str], ...] = (
    ("N0", "I5 合議 · Phase I クローズ", "done"),
    ("N1", "D6 funnel counterfactual", "pending"),
    ("N2", "I5 OOF + J3/K/L basket overlay BT", "pending"),
    ("N3", "戦略層統合 4 preset 再 BT", "pending"),
    ("N4", "D6 ゲート再判定 → E5 可否", "pending"),
)

PHASE_N_UNLOCKED: tuple[str, ...] = (
    "D6 funnel counterfactual (I5 凍結 OOF 入力 · オフライン)",
    "gate / selector 逆転 ROI 診断 (N1 · 閾値グリッド探索は 1 回限り診断)",
    "J3/K/L shadow basket overlay (L2 primary · P1 top3 比較)",
    "I5 + overlay の D6 preset 再 BT (N3)",
)

PHASE_N_PROHIBITIONS: tuple[str, ...] = (
    "本番 TOML / portfolio 差替",
    "adoption / freeze / 本番 shadow run 本番化",
    "Phase M L2/L1/L3 slice 定義変更",
    "Layer1 確定オッズ学習行列への混入",
    "N4 PASS + 合議前の実購入ロジック変更",
)


class PhaseIClosure(TypedDict):
    status: str
    i5_d6_roi_pct: float
    g2_d6_roi_pct: float
    d6_delta_pt: float
    d6_gate_all_passed: bool
    proceed_e5: bool
    layer1_only_insufficient: bool
    verdict: str


class RemainingGap(TypedDict):
    d6_roi_gap_to_gate_pt: float
    d6_roi_gate_minimum_pct: float
    d6_window_min_roi_pct: float | None
    d6_window_gate_minimum_pct: float
    window_gate_failed: bool


class StrategyFactorRow(TypedDict):
    factor: str
    score: float
    phase_i_addressed: bool
    phase_n_scope: str


class N0ConsensusArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    inputs: dict[str, str]
    phase_i_closure: PhaseIClosure
    remaining_gaps: RemainingGap
    strategy_factors: list[StrategyFactorRow]
    j3_shadow_candidates: list[str]
    l_primary_shadow: str
    phase_n_unlocked: list[str]
    phase_n_prohibitions: list[str]
    phase_n_steps: list[dict[str, str]]
    consensus_verdict: str
    next_action: str
    proceed_phase_n: bool


def _load_json(path: Path) -> dict[str, object]:
    return cast(dict[str, object], json.loads(path.read_text(encoding="utf-8")))


def _gate_value(gate_doc: dict[str, object], metric_prefix: str) -> float | None:
    for row in as_list(gate_doc.get("gates")):
        item = as_dict(row)
        metric = as_str(item.get("metric"))
        if metric.startswith(metric_prefix):
            return as_float(item.get("value"))
    return None


def _gate_passed(gate_doc: dict[str, object], metric_prefix: str) -> bool | None:
    for row in as_list(gate_doc.get("gates")):
        item = as_dict(row)
        metric = as_str(item.get("metric"))
        if metric.startswith(metric_prefix):
            passed = item.get("passed")
            return bool(passed) if passed is not None else None
    return None


def build_phase_i_closure(i5_doc: dict[str, object]) -> PhaseIClosure:
    """I5 結果から Phase I クローズ判定を構築する."""
    judgment = as_dict(i5_doc.get("judgment"))
    gate = as_dict(i5_doc.get("gate"))
    d6_roi_i5 = as_float(judgment.get("d6_roi_i5_pct")) or 0.0
    d6_roi_g2 = as_float(judgment.get("d6_roi_g2_pct")) or 0.0
    d6_delta = as_float(judgment.get("d6_delta_pt")) or (d6_roi_i5 - d6_roi_g2)
    all_passed = bool(judgment.get("d6_gate_all_passed", gate.get("all_passed")))
    proceed_e5 = bool(judgment.get("proceed_e5_if_gate_pass")) and all_passed
    gate_verdict = as_str(gate.get("verdict"))
    return {
        "status": "closed_d6_gate_ng" if not all_passed else "closed_d6_gate_pass",
        "i5_d6_roi_pct": d6_roi_i5,
        "g2_d6_roi_pct": d6_roi_g2,
        "d6_delta_pt": d6_delta,
        "d6_gate_all_passed": all_passed,
        "proceed_e5": proceed_e5,
        "layer1_only_insufficient": not all_passed,
        "verdict": gate_verdict or "I5: D6 ROI ゲート未達。Layer1+calibration 再設計だけでは D6 回復に不足。",
    }


def build_remaining_gaps(i5_doc: dict[str, object]) -> RemainingGap:
    """D6 ゲートまでの残ギャップを定量化する."""
    judgment = as_dict(i5_doc.get("judgment"))
    gate = as_dict(i5_doc.get("gate"))
    d6_roi_i5 = as_float(judgment.get("d6_roi_i5_pct")) or 0.0
    window_min = _gate_value(gate, "D6 窓別 ROI")
    window_failed = _gate_passed(gate, "D6 窓別 ROI") is False
    return {
        "d6_roi_gap_to_gate_pt": max(0.0, D6_ROI_GATE_MINIMUM_PCT - d6_roi_i5),
        "d6_roi_gate_minimum_pct": D6_ROI_GATE_MINIMUM_PCT,
        "d6_window_min_roi_pct": window_min,
        "d6_window_gate_minimum_pct": D6_WINDOW_ROI_MINIMUM_PCT,
        "window_gate_failed": window_failed,
    }


def build_strategy_factors(failure_doc: dict[str, object]) -> list[StrategyFactorRow]:
    """failure analysis の要因スコアを Phase N スコープに写像する."""
    classification = as_dict(failure_doc.get("classification"))
    scores = as_dict(classification.get("scores"))
    phase_i_addressed = {"model", "ev_calibration", "odds_drift"}
    phase_n_scope_map = {
        "model": "Phase I 完走 · 追加 Layer1 変更は N スコープ外",
        "ev_calibration": "I3/I3b 完走 · N1 funnel で EV 段逆転のみ",
        "odds_drift": "I4 完走 · N2 overlay で間接評価",
        "bet_type": "N2 basket overlay (L2 / P1 top3)",
        "gate": "N1 funnel counterfactual",
        "selector": "N1 funnel counterfactual",
    }
    rows: list[StrategyFactorRow] = []
    for factor, score_val in sorted(scores.items(), key=lambda item: (-as_float(item[1]) or 0.0, item[0])):
        score = as_float(score_val) or 0.0
        rows.append(
            {
                "factor": factor,
                "score": score,
                "phase_i_addressed": factor in phase_i_addressed,
                "phase_n_scope": phase_n_scope_map.get(factor, "N1-N3 で診断"),
            }
        )
    return rows


def build_n0_consensus_artifact(
    *,
    i5_path: Path = DEFAULT_I5_JSON,
    failure_path: Path = DEFAULT_FAILURE_JSON,
    j35_path: Path = DEFAULT_J35_JSON,
    l_path: Path = DEFAULT_L_JSON,
    json_path: Path = DEFAULT_JSON,
) -> N0ConsensusArtifact:
    """N0 合議 artifact を構築し JSON に保存する."""
    i5_doc = _load_json(i5_path)
    failure_doc = _load_json(failure_path)
    j35_doc = _load_json(j35_path)

    phase_i_closure = build_phase_i_closure(i5_doc)
    remaining_gaps = build_remaining_gaps(i5_doc)
    strategy_factors = build_strategy_factors(failure_doc)

    j3_shadow = [as_str(item) for item in as_list(j35_doc.get("shadow_diagnostic_candidates")) if as_str(item)]
    l_primary = "L2_combined_conservative_shadow"
    if l_path.is_file():
        l_doc = _load_json(l_path)
        for row in as_list(l_doc.get("frozen_conclusion")):
            item = as_dict(row)
            if as_str(item.get("frozen_verdict")) == "primary_shadow_run_candidate":
                l_primary = as_str(item.get("scenario_id")) or l_primary
                break

    gap_pt = remaining_gaps["d6_roi_gap_to_gate_pt"]
    consensus_verdict = (
        f"Phase I 完走 · D6 ROI {phase_i_closure['i5_d6_roi_pct']:.1f}% "
        f"(ゲートまで {gap_pt:.1f}pt 不足)。"
        "Layer1+calibration 単独では不十分 - Phase N (戦略層 counterfactual) へ分岐。"
    )
    next_action = "N1: D6 funnel counterfactual を I5 凍結 OOF で実行"

    artifact: N0ConsensusArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "N0_consensus",
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "inputs": {
            "i5_json": str(i5_path),
            "failure_json": str(failure_path),
            "j35_json": str(j35_path),
            "l_json": str(l_path) if l_path.is_file() else "",
        },
        "phase_i_closure": phase_i_closure,
        "remaining_gaps": remaining_gaps,
        "strategy_factors": strategy_factors,
        "j3_shadow_candidates": j3_shadow,
        "l_primary_shadow": l_primary,
        "phase_n_unlocked": list(PHASE_N_UNLOCKED),
        "phase_n_prohibitions": list(PHASE_N_PROHIBITIONS),
        "phase_n_steps": [
            {"id": step_id, "label": label, "status": status} for step_id, label, status in PHASE_N_STEPS
        ],
        "consensus_verdict": consensus_verdict,
        "next_action": next_action,
        "proceed_phase_n": not phase_i_closure["d6_gate_all_passed"],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def render_layer1_t6_n0_consensus_markdown(artifact: N0ConsensusArtifact) -> str:
    """N0 合議 evidence Markdown を生成する."""
    closure = artifact["phase_i_closure"]
    gaps = artifact["remaining_gaps"]
    lines = [
        "# Phase N0: I5 合議 · Phase I クローズ · Phase N 分岐",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- proceed_phase_n: `{artifact.get('proceed_phase_n')}`",
        "",
        "## 1. Phase I クローズ",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| status | `{closure['status']}` |",
        f"| I5 D6 ROI | {closure['i5_d6_roi_pct']:.1f}% |",
        f"| G2 D6 ROI | {closure['g2_d6_roi_pct']:.1f}% |",
        f"| Δ D6 (pt) | {closure['d6_delta_pt']:+.1f} |",
        f"| D6 gate | {'PASS' if closure['d6_gate_all_passed'] else '**NG**'} |",
        f"| proceed E5 | `{closure['proceed_e5']}` |",
        f"| Layer1 単独不十分 | `{closure['layer1_only_insufficient']}` |",
        "",
        f"> {closure['verdict']}",
        "",
        "## 2. 残ギャップ (D6 ゲート)",
        "",
        "| 指標 | 値 | 閾値 |",
        "| --- | ---: | ---: |",
        f"| D6 ROI 不足 (pt) | {gaps['d6_roi_gap_to_gate_pt']:.1f} | >= {gaps['d6_roi_gate_minimum_pct']:.0f}% |",
    ]
    if gaps["d6_window_min_roi_pct"] is not None:
        lines.append(
            f"| 窓別 min ROI | {gaps['d6_window_min_roi_pct']:.1f}% | >= {gaps['d6_window_gate_minimum_pct']:.0f}% |"
        )
    lines.extend(
        [
            "",
            "## 3. 戦略層要因 (Phase N スコープ)",
            "",
            "| 要因 | score | Phase I 対処 | Phase N |",
            "| --- | ---: | --- | --- |",
        ]
    )
    for row in artifact.get("strategy_factors", []):
        addressed = "✅" if row["phase_i_addressed"] else "—"
        lines.append(f"| {row['factor']} | {row['score']:.1f} | {addressed} | {row['phase_n_scope']} |")

    lines.extend(
        [
            "",
            "## 4. J3/K/L 入力 (N2 overlay 候補)",
            "",
            f"- L primary shadow: `{artifact.get('l_primary_shadow', '')}`",
            "- J3.5 shadow candidates:",
        ]
    )
    for candidate in artifact.get("j3_shadow_candidates", []):
        lines.append(f"  - `{candidate}`")

    lines.extend(["", "## 5. Phase N 工程", ""])
    lines.extend(["| ID | 内容 | 状態 |", "| --- | --- | --- |"])
    for step in artifact.get("phase_n_steps", []):
        lines.append(f"| {step['id']} | {step['label']} | {step['status']} |")

    lines.extend(["", "## 6. 合議判定", ""])
    lines.append(f"- verdict: {artifact.get('consensus_verdict', '')}")
    lines.append(f"- next_action: **{artifact.get('next_action', '')}**")
    lines.extend(["", "### Phase N 解禁", ""])
    for item in artifact.get("phase_n_unlocked", []):
        lines.append(f"- {item}")
    lines.extend(["", "### 禁止 (継続)", ""])
    for item in artifact.get("phase_n_prohibitions", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
