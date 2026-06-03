"""Phase I5: 再設計 Layer1 OOF 凍結 + t6-native 4 preset 再 BT + D6 ゲート."""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

from vanguard.analysis.layer1_t6_i3_calibration import (
    I3OofSource,
    compute_i3_method_metrics,
    load_i3_calibration_pool,
)
from vanguard.analysis.layer1_t6_i3b_calibration import (
    I3bCalibrationMethodId,
    apply_i3b_holdout_calibration,
    write_i3b_calibrated_oof_windows,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_baseline_t6_native import DEFAULT_MANIFEST_PATH_FULL
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    build_unified_longterm_artifact,
    save_unified_longterm_artifact,
)
from vanguard.analysis.t6_native_evaluation import (
    DEFAULT_LAYER1_MANIFEST_G2,
    DEFAULT_UNIFIED_JSON_G2,
    build_g2_full_compliance,
    evaluate_d6_gates_g2_full,
)

APPROACH = "layer1_t6_i5_preset_backtest"
APPROACH_VERSION = "layer1_t6_i5_preset_backtest_v1"

I5OofSource = Literal["i2_0"]
I5CalibrationMethodId = Literal["c8_race_wise_popularity_band"]

ADOPTED_OOF_SOURCE: I5OofSource = "i2_0"
ADOPTED_CALIBRATION_METHOD: I5CalibrationMethodId = "c8_race_wise_popularity_band"

DEFAULT_I5_OOF_ROOT = Path("artifacts/baseline_t6_native/i5")
DEFAULT_I5_MANIFEST = DEFAULT_I5_OOF_ROOT / "baseline_t6_native_i5_metrics.json"
DEFAULT_I3B_OOF_ROOT = Path("artifacts/baseline_t6_native/i3b_calibrated")
DEFAULT_G2_OOF_ROOT = Path("artifacts/baseline_t6_native/full")

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i5_preset_backtest_20260603.md")
DEFAULT_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_i5_20260603.json")
DEFAULT_COMPLIANCE_JSON = Path("artifacts/monitoring/phase_i5_t6_native_compliance_20260603.json")
DEFAULT_GATE_JSON = Path("artifacts/monitoring/phase_i5_t6_native_d6_gate_20260603.json")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_i5"

EVAL_WINDOWS: tuple[str, ...] = ("eval_2025H2", "eval_2026H1")
PRESET_KEYS: tuple[str, ...] = ("standard", "candidate_standard_v3", "v31_d3", "v31_d6")

I5_PIPELINE_LABEL = "I2-0 t6 Layer1 baseline + I3b LOO c8 (race-wise + popularity-band calibration)"


class I5PipelineSpec(TypedDict):
    oof_source: str
    calibration_method: str
    calibration_protocol: str
    label: str
    upstream_wf_manifest: str
    i3b_oof_root: str


class I5PresetRoiRow(TypedDict, total=False):
    key: str
    label: str
    i5_roi_pct: float | None
    g2_roi_pct: float | None
    delta_pt: float | None


class I5D6GateArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    series_id: str
    unified_json: str
    compliance_json: str
    gates: list[dict[str, object]]
    all_passed: bool
    verdict: str


class I5PresetBacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    pipeline: I5PipelineSpec
    oof_paths: dict[str, str]
    layer1_metrics: dict[str, object]
    preset_comparison: list[I5PresetRoiRow]
    g2_baseline_unified: str
    unified_json: str
    compliance_json: str
    gate_json: str
    gate: I5D6GateArtifact
    judgment: dict[str, object]
    prohibition: list[str]


def adopted_i5_pipeline_spec() -> I5PipelineSpec:
    """I1-I4 evidence で採用した Layer1 + calibration パイプラインを返す."""
    return {
        "oof_source": ADOPTED_OOF_SOURCE,
        "calibration_method": ADOPTED_CALIBRATION_METHOD,
        "calibration_protocol": "leave_one_eval_window_out (I3b)",
        "label": I5_PIPELINE_LABEL,
        "upstream_wf_manifest": str(DEFAULT_MANIFEST_PATH_FULL),
        "i3b_oof_root": str(DEFAULT_I3B_OOF_ROOT),
    }


def default_i5_oof_window_paths(
    *,
    output_root: Path = DEFAULT_I5_OOF_ROOT,
) -> dict[str, Path]:
    """I5 凍結 OOF の eval 窓パスを返す."""
    return {key: output_root / f"oof_predictions_{key}.csv" for key in EVAL_WINDOWS}


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _preset_roi_pct(doc: dict[str, object], key: str) -> float | None:
    for item in as_list(doc.get("presets")):
        row = as_dict(item)
        if str(row.get("key", "")) == key:
            roi = as_float(row.get("roi"))
            return None if roi is None else roi * 100.0
    return None


def freeze_i5_adopted_oof(
    *,
    output_root: Path = DEFAULT_I5_OOF_ROOT,
    manifest_path: Path = DEFAULT_I5_MANIFEST,
    force_rewrite: bool = False,
) -> dict[str, Path]:
    """I3b 採用 calibration を I5 凍結ディレクトリへ書き出す.

    Args:
        output_root: I5 OOF 出力ルート.
        manifest_path: 凍結 manifest JSON パス.
        force_rewrite: True のとき既存 CSV を上書きする.

    Returns:
        eval 窓キー → OOF CSV パスの辞書.
    """
    existing = default_i5_oof_window_paths(output_root=output_root)
    if not force_rewrite and all(path.is_file() for path in existing.values()):
        return existing

    pool = load_i3_calibration_pool(source=cast(I3OofSource, ADOPTED_OOF_SOURCE))
    proba = apply_i3b_holdout_calibration(
        pool,
        cast(I3bCalibrationMethodId, ADOPTED_CALIBRATION_METHOD),
    )
    paths = write_i3b_calibrated_oof_windows(
        pool,
        proba,
        source=cast(I3OofSource, ADOPTED_OOF_SOURCE),
        method_id=ADOPTED_CALIBRATION_METHOD,
        output_root=output_root,
    )

    i5_paths: dict[str, Path] = {}
    for key in EVAL_WINDOWS:
        src = paths.get(key)
        if src is None or not src.is_file():
            msg = f"I5 OOF 未生成: window={key}"
            raise FileNotFoundError(msg)
        dest = output_root / f"oof_predictions_{key}.csv"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        i5_paths[key] = dest

    manifest: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "I5_preset_backtest",
        "series_id": "t6_native_i5_v1",
        "pipeline": adopted_i5_pipeline_spec(),
        "output_root": str(output_root),
        "oof_paths": {k: str(v) for k, v in i5_paths.items()},
        "eval_windows": list(EVAL_WINDOWS),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return i5_paths


def compute_i5_layer1_metrics(
    *,
    oof_source: I5OofSource = ADOPTED_OOF_SOURCE,
    calibration_method: I5CalibrationMethodId = ADOPTED_CALIBRATION_METHOD,
) -> dict[str, object]:
    """G2 raw vs I5 calibrated の Layer1 指標比較."""
    pool = load_i3_calibration_pool(source=oof_source)
    raw_proba = apply_i3b_holdout_calibration(pool, "c0_raw")
    calibrated_proba = apply_i3b_holdout_calibration(
        pool,
        cast(I3bCalibrationMethodId, calibration_method),
    )
    return {
        "g2_raw": compute_i3_method_metrics(pool, raw_proba),
        "i5_calibrated": compute_i3_method_metrics(pool, calibrated_proba),
    }


def build_i5_preset_comparison(
    *,
    i5_unified_path: Path,
    g2_unified_path: Path = DEFAULT_UNIFIED_JSON_G2,
) -> list[I5PresetRoiRow]:
    """I5 vs G2-full の 4 preset ROI 差分表."""
    i5_doc = _load_json(i5_unified_path)
    g2_doc = _load_json(g2_unified_path) if g2_unified_path.is_file() else {}

    preset_labels = {
        "standard": "standard",
        "candidate_standard_v3": "v3",
        "v31_d3": "D3",
        "v31_d6": "D6",
    }
    rows: list[I5PresetRoiRow] = []
    for key in PRESET_KEYS:
        i5_roi = _preset_roi_pct(i5_doc, key)
        g2_roi = _preset_roi_pct(g2_doc, key) if g2_doc else None
        delta = None if i5_roi is None or g2_roi is None else i5_roi - g2_roi
        rows.append(
            {
                "key": key,
                "label": preset_labels.get(key, key),
                "i5_roi_pct": i5_roi,
                "g2_roi_pct": g2_roi,
                "delta_pt": delta,
            }
        )
    return rows


def build_i5_unified_backtest(
    *,
    window_to_path: dict[str, Path],
    output_path: Path = DEFAULT_UNIFIED_JSON,
    settlement_dir: Path = DEFAULT_SETTLEMENT_SUBDIR,
) -> Path:
    """I5 凍結 OOF で 4 preset 統合 BT を実行する."""
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=settlement_dir,
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_unified_longterm_artifact(
        window_to_path=window_to_path,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
        note=(
            "Phase I5: I2-0 t6 Layer1 + I3b LOO c8 calibration。G2-full raw OOF との比較系列。戦略パラメータ調整なし。"
        ),
    )
    save_unified_longterm_artifact(artifact, output_path)
    return output_path


def build_i5_d6_gate_artifact(
    *,
    unified_path: Path,
    compliance_path: Path,
    output_path: Path = DEFAULT_GATE_JSON,
    audit_path: Path | None = None,
) -> I5D6GateArtifact:
    """I5 系列の D6 採用ゲート artifact を構築する."""
    unified_doc = _load_json(unified_path)
    compliance = _load_json(compliance_path)
    compliance_passed = bool(compliance.get("compliance_passed"))

    future_info_passed: bool | None = None
    if audit_path is not None and audit_path.is_file():
        audit_doc = _load_json(audit_path)
        for item in as_list(audit_doc.get("checks")):
            row = as_dict(item)
            if str(row.get("check_id", "")) == "future_information":
                future_info_passed = str(row.get("status", "")) == "pass"

    gates = evaluate_d6_gates_g2_full(
        unified_doc,
        compliance_passed=compliance_passed,
        future_info_passed=future_info_passed,
    )
    all_passed = all(row["passed"] for row in gates if row["passed"] is not None)

    if all_passed:
        verdict = (
            "I5: D6 ROI ゲート再 PASS。t6-native I5 系列で Phase E E5 (adoption) 再評価可。"
            "legacy adoption とは別系列。合議後にのみ freeze / 本番反映を検討。"
        )
    else:
        verdict = (
            "I5: D6 ROI ゲート未達。Layer1+calibration 再設計だけでは D6 回復に不足。"
            "本番採用・freeze 禁止継続。D6_t6 gate / EV 帯の再探索は Phase I 禁止事項のまま。"
        )

    artifact: I5D6GateArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "I5_preset_backtest",
        "series_id": "t6_native_i5_v1",
        "unified_json": str(unified_path),
        "compliance_json": str(compliance_path),
        "gates": cast(list[dict[str, object]], gates),
        "all_passed": all_passed,
        "verdict": verdict,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def _build_i5_judgment(
    *,
    preset_comparison: list[I5PresetRoiRow],
    gate: I5D6GateArtifact,
    layer1_metrics: dict[str, object],
) -> dict[str, object]:
    d6_row = next((row for row in preset_comparison if row.get("key") == "v31_d6"), None)
    d6_i5 = d6_row.get("i5_roi_pct") if d6_row else None
    d6_g2 = d6_row.get("g2_roi_pct") if d6_row else None
    d6_delta = d6_row.get("delta_pt") if d6_row else None

    i5_cal = as_dict(layer1_metrics.get("i5_calibrated"))
    g2_raw = as_dict(layer1_metrics.get("g2_raw"))
    i5_ece = as_float(i5_cal.get("ece"))
    g2_ece = as_float(g2_raw.get("ece"))

    return {
        "pipeline_adopted": I5_PIPELINE_LABEL,
        "d6_roi_i5_pct": d6_i5,
        "d6_roi_g2_pct": d6_g2,
        "d6_delta_pt": d6_delta,
        "d6_gate_all_passed": gate["all_passed"],
        "ece_g2_raw": g2_ece,
        "ece_i5_calibrated": i5_ece,
        "proceed_e5_if_gate_pass": gate["all_passed"],
        "note": (
            "I5 は I1-I4 採用パイプライン (I2-0 + I3b c8 LOO) の formal 4 preset BT。"
            "G2-full raw OOF との差分で calibration 効果を評価。"
        ),
    }


def build_layer1_t6_i5_preset_backtest_artifact(
    *,
    force_oof_rewrite: bool = False,
    g2_unified_path: Path = DEFAULT_UNIFIED_JSON_G2,
    layer1_manifest_json: Path = DEFAULT_LAYER1_MANIFEST_G2,
    audit_path: Path | None = None,
    json_path: Path = DEFAULT_JSON,
    unified_path: Path = DEFAULT_UNIFIED_JSON,
    compliance_path: Path = DEFAULT_COMPLIANCE_JSON,
    gate_path: Path = DEFAULT_GATE_JSON,
) -> I5PresetBacktestArtifact:
    """Phase I5 全体 artifact を構築する."""
    window_to_path = freeze_i5_adopted_oof(force_rewrite=force_oof_rewrite)
    layer1_metrics = compute_i5_layer1_metrics()

    compliance = build_g2_full_compliance(
        window_to_path=window_to_path,
        layer1_manifest_json=layer1_manifest_json,
    )
    compliance_path.parent.mkdir(parents=True, exist_ok=True)
    compliance_path.write_text(json.dumps(compliance, ensure_ascii=False, indent=2), encoding="utf-8")
    if not compliance.get("compliance_passed"):
        msg = "I5 OOF 契約 NG — BT を中止"
        raise ValueError(msg)

    build_i5_unified_backtest(window_to_path=window_to_path, output_path=unified_path)
    preset_comparison = build_i5_preset_comparison(
        i5_unified_path=unified_path,
        g2_unified_path=g2_unified_path,
    )
    gate = build_i5_d6_gate_artifact(
        unified_path=unified_path,
        compliance_path=compliance_path,
        output_path=gate_path,
        audit_path=audit_path,
    )
    judgment = _build_i5_judgment(
        preset_comparison=preset_comparison,
        gate=gate,
        layer1_metrics=layer1_metrics,
    )

    artifact: I5PresetBacktestArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "I5_preset_backtest",
        "pipeline": adopted_i5_pipeline_spec(),
        "oof_paths": {k: str(v) for k, v in window_to_path.items()},
        "layer1_metrics": layer1_metrics,
        "preset_comparison": preset_comparison,
        "g2_baseline_unified": str(g2_unified_path),
        "unified_json": str(unified_path),
        "compliance_json": str(compliance_path),
        "gate_json": str(gate_path),
        "gate": gate,
        "judgment": judgment,
        "prohibition": [
            "D6_t6 gate 再チューニング",
            "EV 帯閾値再探索",
            "券種調整",
            "adoption / freeze / shadow run / 本番投入 (ゲート PASS + 合議前)",
        ],
    }
    save_layer1_t6_i5_preset_backtest_artifact(artifact, json_path)
    return artifact


def save_layer1_t6_i5_preset_backtest_artifact(artifact: I5PresetBacktestArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _fmt_pct(value: float | None) -> str:
    return "—" if value is None else f"{value:.1f}%"


def _fmt_delta(value: float | None) -> str:
    if value is None:
        return "—"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}"


def render_layer1_t6_i5_preset_backtest_markdown(artifact: I5PresetBacktestArtifact) -> str:
    """I5 evidence Markdown を生成する."""
    pipeline = as_dict(artifact.get("pipeline"))
    judgment = as_dict(artifact.get("judgment"))
    gate = as_dict(artifact.get("gate"))
    layer1 = as_dict(artifact.get("layer1_metrics"))
    g2_raw = as_dict(layer1.get("g2_raw"))
    i5_cal = as_dict(layer1.get("i5_calibrated"))
    g2_rank = as_dict(g2_raw.get("ranking"))
    i5_rank = as_dict(i5_cal.get("ranking"))

    lines: list[str] = [
        "# Layer1 I5: 再設計 OOF 凍結 + 4 preset 再 BT",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- pipeline: {pipeline.get('label', '')}",
        f"- calibration: `{pipeline.get('calibration_method', '')}` ({pipeline.get('calibration_protocol', '')})",
        f"- upstream WF: `{pipeline.get('upstream_wf_manifest', '')}`",
        "",
        "## 1. Layer1 指標 (G2 raw vs I5 calibrated)",
        "",
        "| 指標 | G2 raw | I5 c8 |",
        "| --- | ---: | ---: |",
        f"| AUC-ROC | {as_float(g2_raw.get('win_auc')):.4f} | {as_float(i5_cal.get('win_auc')):.4f} |",
        f"| ECE | {as_float(g2_raw.get('ece')):.4f} | {as_float(i5_cal.get('ece')):.4f} |",
        f"| NDCG@3 | {as_float(g2_rank.get('ndcg_at_3_mean')):.4f} | {as_float(i5_rank.get('ndcg_at_3_mean')):.4f} |",
        f"| Top1 | {as_float(g2_rank.get('top1_win_rate')) * 100:.1f}% | "
        f"{as_float(i5_rank.get('top1_win_rate')) * 100:.1f}% |",
        "",
        "## 2. 4 preset ROI (I5 vs G2-full)",
        "",
        "| preset | G2 ROI | I5 ROI | Δ (pt) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in as_list(artifact.get("preset_comparison")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('label', '')} | {_fmt_pct(as_float(item.get('g2_roi_pct')))} | "
            f"{_fmt_pct(as_float(item.get('i5_roi_pct')))} | {_fmt_delta(as_float(item.get('delta_pt')))} |"
        )

    lines.extend(
        [
            "",
            "## 3. D6 採用ゲート",
            "",
            f"- all_passed: `{gate.get('all_passed')}`",
            f"- D6 ROI (I5): `{judgment.get('d6_roi_i5_pct')}`%",
            f"- D6 ROI (G2): `{judgment.get('d6_roi_g2_pct')}`%",
            f"- Δ D6 (pt): `{judgment.get('d6_delta_pt')}`",
            "",
            "| metric | minimum | value | passed |",
            "| --- | --- | ---: | --- |",
        ]
    )
    for item in as_list(gate.get("gates")):
        row = as_dict(item)
        passed = row.get("passed")
        passed_str = "—" if passed is None else ("OK" if passed else "NG")
        value = row.get("value")
        value_str = "—" if value is None else f"{value:.1f}"
        lines.append(f"| {row.get('metric', '')} | {row.get('minimum', '')} | {value_str} | {passed_str} |")

    lines.extend(
        [
            "",
            "## 4. 判定",
            "",
            f"- verdict: {gate.get('verdict', '')}",
            f"- proceed E5: `{judgment.get('proceed_e5_if_gate_pass')}`",
            "",
            "## 禁止 (継続)",
            "",
        ]
    )
    for item in as_list(artifact.get("prohibition")):
        lines.append(f"- {item}")

    return "\n".join(lines) + "\n"
