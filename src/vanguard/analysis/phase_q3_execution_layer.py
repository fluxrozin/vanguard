"""Phase Q3: L3-L4 執行層 remediation (券種候補拡張 · 中間 BT)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.layer1_t6_q2_calibration import _extract_standard_eri_125_roi_pct, _run_pro_quint_backtest
from vanguard.analysis.object_coercion import as_dict, as_list

logger = structlog.get_logger()

Q2_ADOPTED_METHOD = "c8_race_wise_popularity_band"
Q2_C8_OOF_ROOT = Path("artifacts/baseline_q2_calibrated") / Q2_ADOPTED_METHOD
Q2_BASELINE_BT_JSON = Path(f"artifacts/monitoring/phase_q_q2_pro_quint_bt_{Q2_ADOPTED_METHOD}_20260604.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_q_q3_execution_layer_20260604.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_q_q3_execution_layer_20260604.md")

EVAL_WINDOWS: tuple[str, ...] = ("2023_2024", "2024_2025")


class PhaseQ3Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    q2_baseline_bt_path: str
    q3_bt: dict[str, object]
    comparison: dict[str, object]
    l3_l4_scope: dict[str, object]
    notes: list[str]


def resolve_q2_c8_window_paths() -> dict[str, Path]:
    """Q2 採用 c8 校正 OOF の eval 窓パス."""
    resolved: dict[str, Path] = {}
    for window in EVAL_WINDOWS:
        path = Q2_C8_OOF_ROOT / f"oof_predictions_{window}.csv"
        if path.is_file():
            resolved[window] = path
    if not resolved:
        msg = f"Q2 c8 OOF が見つからない: {Q2_C8_OOF_ROOT}"
        raise FileNotFoundError(msg)
    return resolved


def _standard_combined_roi(artifact: dict[str, object]) -> float | None:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == "standard":
            roi = block.get("roi")
            return float(roi) if isinstance(roi, (int, float)) else None
    return None


def build_phase_q3_execution_artifact(
    *,
    q3_bt_output: Path | None = None,
) -> PhaseQ3Artifact:
    """Q3 執行層 BT と Q2 baseline の比較 artifact を構築する."""
    window_paths = resolve_q2_c8_window_paths()
    q3_out = q3_bt_output or Path(f"artifacts/monitoring/phase_q_q3_pro_quint_bt_{Q2_ADOPTED_METHOD}_20260604.json")
    q3_summary = _run_pro_quint_backtest(window_paths, method_id="q3_c8_execution", output_path=q3_out)

    q2_baseline: dict[str, object] = {}
    if Q2_BASELINE_BT_JSON.is_file():
        q2_baseline = json.loads(Q2_BASELINE_BT_JSON.read_text(encoding="utf-8"))
    q2_roi = _standard_combined_roi(q2_baseline)
    q2_eri = _extract_standard_eri_125_roi_pct(q2_baseline)
    q3_roi_raw = q3_summary.get("standard_combined_roi")
    q3_eri_raw = q3_summary.get("standard_eri_125_recovery_pct")
    q3_roi = float(q3_roi_raw) if isinstance(q3_roi_raw, (int, float)) else None
    q3_eri = float(q3_eri_raw) if isinstance(q3_eri_raw, (int, float)) else None

    delta_standard: float | None = None
    if q2_roi is not None and q3_roi is not None:
        delta_standard = (float(q3_roi) - float(q2_roi)) * 100.0
    delta_eri: float | None = None
    if q2_eri is not None and q3_eri is not None:
        delta_eri = float(q3_eri) - float(q2_eri)

    comparison: dict[str, object] = {
        "q2_standard_roi": q2_roi,
        "q3_standard_roi": q3_roi,
        "delta_standard_roi_pct": delta_standard,
        "q2_eri_125_recovery_pct": q2_eri,
        "q3_eri_125_recovery_pct": q3_eri,
        "delta_eri_125_pct": delta_eri,
    }

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "phase_q3_execution_layer",
        "q2_baseline_bt_path": str(Q2_BASELINE_BT_JSON),
        "q3_bt": q3_summary,
        "comparison": comparison,
        "l3_l4_scope": {
            "ticket_candidates": (
                "prediction_service._build_ticket_candidates に trio/trifecta/frame_quinella 追加 (案 A)"
            ),
            "oof_input": {k: str(v) for k, v in window_paths.items()},
            "params_toml": "artifacts/portfolio_opt/best_portfolio_config.toml (変更なし)",
            "zone_filter": "AUD-7 · 本番 OFF 維持 · Q3 ではオフライン BT のみ",
            "sealed_holdout": "2026 Q1 · Q6 まで未使用",
        },
        "notes": [
            "効果分離: L1=c8 固定 · L3 差分=券種候補 8 種化",
            "frame_quinella は OOF に bracket_number 列が無いため BT では候補 0 · 本番 RaceDetail 経由で有効",
            "eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)",
        ],
    }


def render_phase_q3_execution_markdown(artifact: PhaseQ3Artifact) -> str:
    """Phase Q3 evidence Markdown."""
    cmp = as_dict(artifact.get("comparison"))
    q3 = as_dict(artifact.get("q3_bt"))
    scope = as_dict(artifact.get("l3_l4_scope"))
    lines = [
        "# Phase Q Q3 — L3-L4 執行層 (券種候補拡張)",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- Q2 baseline BT: `{artifact.get('q2_baseline_bt_path')}`",
        f"- Q3 BT JSON: `{q3.get('output_path')}`",
        "",
        "## 1. スコープ",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| 券種候補 | {scope.get('ticket_candidates')} |",
        f"| OOF 入力 | c8 LOO 校正 ({Q2_ADOPTED_METHOD}) |",
        f"| portfolio TOML | {scope.get('params_toml')} |",
        f"| zone_filter | {scope.get('zone_filter')} |",
        "",
        "## 2. 効果分離 (標準 preset · eval 窓合算)",
        "",
        "| 指標 | Q2 (L1 のみ) | Q3 (L1+L3) | Δ |",
        "| --- | ---: | ---: | ---: |",
        f"| 合算 ROI | {_pct(cmp.get('q2_standard_roi'))} | {_pct(cmp.get('q3_standard_roi'))} | "
        f"{_delta(cmp.get('delta_standard_roi_pct'))} |",
        f"| ERI 1.25+ 回収 | {_num(cmp.get('q2_eri_125_recovery_pct'))}% | "
        f"{_num(cmp.get('q3_eri_125_recovery_pct'))}% | "
        f"{_delta(cmp.get('delta_eri_125_pct'))} |",
        "",
        "## 3. 注意",
        "",
    ]
    for note in artifact.get("notes") or []:
        lines.append(f"- {note}")
    lines.extend(
        [
            "",
            "## 4. 再現",
            "",
            "```bash",
            "uv run task analysis:run-phase-q3-execution-batch",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value) * 100:.2f}%"
    return "—"


def _num(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.2f}"
    return "—"


def _delta(value: object) -> str:
    if isinstance(value, (int, float)):
        sign = "+" if float(value) >= 0 else ""
        return f"{sign}{float(value):.2f}pt"
    return "—"


def save_phase_q3_execution_artifact(artifact: PhaseQ3Artifact, json_path: Path) -> Path:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return json_path


def run_phase_q3_execution_batch(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseQ3Artifact:
    artifact = build_phase_q3_execution_artifact()
    save_phase_q3_execution_artifact(artifact, json_path)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_phase_q3_execution_markdown(artifact), encoding="utf-8")
    logger.info("Phase Q3 batch 完了", json=str(json_path), md=str(md_path))
    return artifact
