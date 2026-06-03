"""Phase G: t6-native 統合 BT・採用ゲート."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_e_t6 import T6OofComplianceArtifact, build_t6_oof_compliance_artifact
from vanguard.analysis.standard_v31_design_audit import AuditArtifact, build_standard_v31_design_audit_artifact

T6NativeEvalPhase = Literal["g1_short", "g2_full"]

APPROACH = "t6_native_evaluation"
APPROACH_VERSION = "t6_native_evaluation_v1"

DEFAULT_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_g1_20260603.json")
DEFAULT_COMPLIANCE_JSON = Path("artifacts/monitoring/phase_g_t6_native_g1_compliance_20260603.json")
DEFAULT_GATE_JSON = Path("artifacts/monitoring/phase_g_t6_native_g1_d6_gate_20260603.json")

DEFAULT_UNIFIED_JSON_G2 = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_g2_20260603.json")
DEFAULT_COMPLIANCE_JSON_G2 = Path("artifacts/monitoring/phase_g_t6_native_g2_compliance_20260603.json")
DEFAULT_GATE_JSON_G2 = Path("artifacts/monitoring/phase_g_t6_native_g2_d6_gate_20260603.json")
DEFAULT_LAYER1_MANIFEST_G2 = Path("artifacts/monitoring/layer1_feature_manifest_audit_t6_native_g2_20260603.json")


class T6NativeGateRow(TypedDict):
    metric: str
    minimum: str
    value: float | None
    passed: bool | None
    phase: T6NativeEvalPhase
    comment: str


class T6NativeD6GateArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    phase: T6NativeEvalPhase
    series_id: str
    unified_json: str
    compliance_json: str
    gates: list[T6NativeGateRow]
    all_passed: bool
    verdict: str


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _preset_row(doc: dict[str, object], key: str) -> dict[str, object] | None:
    for item in as_list(doc.get("presets")):
        row = as_dict(item)
        if str(row.get("key", "")) == key:
            return row
    return None


def _pct(metric: str, row: dict[str, object] | None) -> float | None:
    if row is None or metric not in row:
        return None
    value = as_float(row.get(metric))
    if metric in {"roi", "purchase_rate", "max_drawdown"}:
        return value * 100.0
    return value


def _d6_window_rois(unified_doc: dict[str, object]) -> list[float]:
    by_window = as_dict(unified_doc.get("by_window"))
    window_rois: list[float] = []
    for wkey in ("eval_2025H2", "eval_2026H1"):
        rows = as_list(by_window.get(wkey))
        for item in rows:
            row = as_dict(item)
            if str(row.get("key", "")) == "v31_d6":
                window_rois.append(as_float(row.get("roi")) * 100.0)
    return window_rois


def evaluate_d6_gates(
    unified_doc: dict[str, object],
    *,
    phase: T6NativeEvalPhase,
    compliance_passed: bool,
    future_info_passed: bool | None = None,
) -> list[T6NativeGateRow]:
    d6 = _preset_row(unified_doc, "v31_d6")
    v3 = _preset_row(unified_doc, "candidate_standard_v3")
    roi = _pct("roi", d6)
    pr = _pct("purchase_rate", d6)
    dd_d6 = _pct("max_drawdown", d6)
    dd_v3 = _pct("max_drawdown", v3)
    window_rois = _d6_window_rois(unified_doc)

    window_ok: bool | None
    if len(window_rois) >= 2:
        window_ok = min(window_rois) >= 90.0
    elif window_rois:
        window_ok = window_rois[0] >= 90.0
    else:
        window_ok = None

    dd_ok = None if dd_d6 is None or dd_v3 is None else dd_d6 >= dd_v3

    gates: list[T6NativeGateRow] = [
        {
            "metric": "compliance_passed",
            "minimum": "true",
            "value": 1.0 if compliance_passed else 0.0,
            "passed": compliance_passed,
            "phase": phase,
            "comment": "t6 契約検証",
        },
        {
            "metric": "D6 ROI (%)",
            "minimum": ">= 100 (理想 >= 105)" if phase == "g2_full" else ">= 100",
            "value": roi,
            "passed": roi is not None and roi >= 100.0,
            "phase": phase,
            "comment": "G2-full 本判定" if phase == "g2_full" else "G1-short 暫定ゲート",
        },
        {
            "metric": "D6 購入率 (%)",
            "minimum": ">= 5",
            "value": pr,
            "passed": pr is not None and pr >= 5.0,
            "phase": phase,
            "comment": "G2-full 本判定" if phase == "g2_full" else "G1-short 暫定ゲート",
        },
        {
            "metric": "D6 窓別 ROI",
            "minimum": "片窓 90% 未満なし",
            "value": min(window_rois) if window_rois else None,
            "passed": window_ok,
            "phase": phase,
            "comment": "eval_2025H2 / eval_2026H1",
        },
        {
            "metric": "D6 Max DD vs v3 (%)",
            "minimum": "v3 より悪化しない",
            "value": dd_d6,
            "passed": dd_ok,
            "phase": phase,
            "comment": "t6-native 窓内比較",
        },
    ]

    if phase == "g2_full":
        gates.append(
            {
                "metric": "D6 ROI 理想 (%)",
                "minimum": ">= 105 (参考)",
                "value": roi,
                "passed": None if roi is None else roi >= 105.0,
                "phase": phase,
                "comment": "参考指標。all_passed 判定には含めない",
            }
        )
        if future_info_passed is not None:
            gates.append(
                {
                    "metric": "future_info_pass",
                    "minimum": "pass",
                    "value": 1.0 if future_info_passed else 0.0,
                    "passed": future_info_passed,
                    "phase": phase,
                    "comment": "§10.1 Layer1 t6 契約",
                }
            )

    return gates


def evaluate_d6_gates_g1_short(
    unified_doc: dict[str, object],
    *,
    compliance_passed: bool,
) -> list[T6NativeGateRow]:
    return evaluate_d6_gates(unified_doc, phase="g1_short", compliance_passed=compliance_passed)


def evaluate_d6_gates_g2_full(
    unified_doc: dict[str, object],
    *,
    compliance_passed: bool,
    future_info_passed: bool | None = None,
) -> list[T6NativeGateRow]:
    return evaluate_d6_gates(
        unified_doc,
        phase="g2_full",
        compliance_passed=compliance_passed,
        future_info_passed=future_info_passed,
    )


def _gate_all_passed(gates: list[T6NativeGateRow]) -> bool:
    return all(row["passed"] for row in gates if row["passed"] is not None)


def build_t6_native_d6_gate_artifact(
    *,
    unified_path: Path,
    compliance_path: Path,
    phase: T6NativeEvalPhase = "g1_short",
    audit_path: Path | None = None,
    output_path: Path = DEFAULT_GATE_JSON,
) -> T6NativeD6GateArtifact:
    unified_doc = _load_json(unified_path)
    compliance = _load_json(compliance_path)
    compliance_passed = bool(compliance.get("compliance_passed"))

    future_info_passed: bool | None = None
    if phase == "g2_full" and audit_path is not None and audit_path.is_file():
        audit_doc = _load_json(audit_path)
        checks = as_list(audit_doc.get("checks"))
        for item in checks:
            row = as_dict(item)
            if str(row.get("check_id", "")) == "future_information":
                status = str(row.get("status", ""))
                future_info_passed = status == "pass"

    if phase == "g1_short":
        gates = evaluate_d6_gates_g1_short(unified_doc, compliance_passed=compliance_passed)
    else:
        gates = evaluate_d6_gates_g2_full(
            unified_doc,
            compliance_passed=compliance_passed,
            future_info_passed=future_info_passed,
        )

    all_passed = _gate_all_passed(gates)
    if phase == "g1_short":
        if all_passed:
            verdict = (
                "G1-short: D6 は t6-native 窓で暫定ゲート通過。"
                "G2-full (Layer1 OOF 再生成) まで adoption 更新不可。"
            )
        else:
            verdict = "G1-short: D6 暫定ゲート未達。G2-full で pred_proba 層を t6 契約に作り直す。"
    elif all_passed:
        verdict = (
            "G2-full: D6 は t6-native full 条件付き候補に戻せる。"
            "legacy adoption とは別系列。§10.1 full pass 確認後に adoption 更新可否を判断。"
        )
    else:
        verdict = (
            "G2-full: D6 本判定未達。t6-native 前提の再探索へ進む "
            "(D6 パラメータ再チューニングは分解分析後)。"
        )

    artifact: T6NativeD6GateArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": phase,
        "series_id": "t6_native_v1",
        "unified_json": str(unified_path),
        "compliance_json": str(compliance_path),
        "gates": gates,
        "all_passed": all_passed,
        "verdict": verdict,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def build_g1_short_compliance(
    *,
    window_to_path: dict[str, Path],
) -> T6OofComplianceArtifact:
    return build_t6_oof_compliance_artifact(
        window_to_path=window_to_path,
        remediation_path="e1_short",
    )


def build_g2_full_compliance(
    *,
    window_to_path: dict[str, Path],
    layer1_manifest_json: Path = DEFAULT_LAYER1_MANIFEST_G2,
) -> T6OofComplianceArtifact:
    return build_t6_oof_compliance_artifact(
        window_to_path=window_to_path,
        remediation_path="e1b_full",
        layer1_feature_manifest_json=layer1_manifest_json,
    )


def build_g1_short_design_audit(
    *,
    parity_d6: Path | None = None,
    parity_d3: Path | None = None,
) -> AuditArtifact:
    return build_standard_v31_design_audit_artifact(
        parity_d6_path=parity_d6 or Path("artifacts/monitoring/v31_production_parity_d6_t6_native_g1_20260603.json"),
        parity_d3_path=parity_d3 or Path("artifacts/monitoring/v31_production_parity_d3_t6_native_g1_20260603.json"),
        odds_contract="t6",
        remediation_path="e1_short",
    )


def build_g2_full_design_audit(
    *,
    parity_d6: Path | None = None,
    parity_d3: Path | None = None,
) -> AuditArtifact:
    return build_standard_v31_design_audit_artifact(
        parity_d6_path=parity_d6 or Path("artifacts/monitoring/v31_production_parity_d6_t6_native_g2_20260603.json"),
        parity_d3_path=parity_d3 or Path("artifacts/monitoring/v31_production_parity_d3_t6_native_g2_20260603.json"),
        odds_contract="t6",
        remediation_path="e1b_full",
    )
