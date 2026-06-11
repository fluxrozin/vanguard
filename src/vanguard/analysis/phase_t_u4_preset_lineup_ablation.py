"""Phase T U4 — プリセットラインアップ ablation · 封印窓最終判定."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_defensive_zerobase_design import PRODUCTION_ACCOUNTING
from vanguard.analysis.phase_t_u4_preset_helpers import (
    U4_WINDOWS,
    U4LineupWindow,
    collect_lineup_purchased,
    compute_u4_window_metrics,
    exclude_wide_tickets,
    prepare_window_collection,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_preset_lineup_ablation"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_preset_lineup_ablation_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_preset_lineup_ablation_20260611.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_preset_lineup_ablation_20260611.md")

SEALED_JSON = Path("artifacts/monitoring/phase_t_u4_sealed_final_judgment_20260611.json")
SEALED_MD = Path("docs/analysis/evidence/phase_t_u4_sealed_final_judgment_20260611.md")

LINEUP_PRESETS: tuple[tuple[str, str], ...] = (
    ("standard", "標準"),
    ("focus", "集中"),
    ("defensive", "守備"),
)

SEALED_ROI_MIN_PCT = 90.0
SEALED_PROFIT_MIN_JPY = -80_000


class U4LineupWindowMetricsBlock(TypedDict):
    window_kind: str
    window_label: str
    window_start: str
    window_end: str
    oof_race_count: int
    presets: list[dict[str, object]]


class WindowCollectionContextRef(TypedDict):
    oof_race_count: int


class AblationArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    standard_wide_exclude_adopted: bool
    windows: list[dict[str, object]]
    by_window: list[dict[str, object]]
    validation_summary: dict[str, object]
    notes: list[str]


class SealedJudgmentArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    verdict: str
    window: dict[str, object]
    lineup: list[dict[str, object]]
    per_preset: list[dict[str, object]]
    adoption_decision: dict[str, object]
    notes: list[str]


def _evaluate_preset_viability(metrics: dict[str, object]) -> dict[str, object]:
    roi = as_float(metrics.get("roi_pct")) or 0.0
    profit = as_int(metrics.get("total_profit_jpy")) or 0
    n_bets = as_int(metrics.get("n_bets")) or 0
    passes = roi >= SEALED_ROI_MIN_PCT and profit >= SEALED_PROFIT_MIN_JPY and n_bets >= 5
    return {
        "passes_sealed_gate": passes,
        "roi_pct": roi,
        "total_profit_jpy": profit,
        "n_bets": n_bets,
    }


def _collect_window_metrics(
    *,
    window: U4LineupWindow,
    standard_no_wide: bool,
    oof_path: Path,
    params_toml: Path,
    unlock_sealed: bool,
    artifact_subdir: str,
) -> tuple[U4LineupWindowMetricsBlock, WindowCollectionContextRef]:
    ctx = prepare_window_collection(
        window,
        oof_path=oof_path,
        params_toml=params_toml,
        artifact_subdir=artifact_subdir,
        unlock_sealed=unlock_sealed,
    )
    rows: list[dict[str, object]] = []
    std_ref: dict[str, object] | None = None

    for preset_key, preset_label in LINEUP_PRESETS:
        purchased = collect_lineup_purchased(preset_key, ctx)
        if preset_key == "standard" and standard_no_wide:
            purchased = exclude_wide_tickets(purchased)
            key = "standard"
            label = "標準 (ワイド除外)"
        else:
            key = preset_key
            label = preset_label
        row = compute_u4_window_metrics(
            purchased,
            preset_key=key,
            preset_label=label,
            window=window,
            accounting_mode=PRODUCTION_ACCOUNTING,
            oof_race_count=ctx.oof_race_count,
            reference=std_ref if preset_key != "standard" else None,
        )
        if preset_key == "standard":
            std_ref = row
        rows.append(row)

    block: U4LineupWindowMetricsBlock = {
        "window_kind": window.kind,
        "window_label": window.label,
        "window_start": window.start,
        "window_end": window.end,
        "oof_race_count": ctx.oof_race_count,
        "presets": rows,
    }
    ctx_ref: WindowCollectionContextRef = {"oof_race_count": ctx.oof_race_count}
    return block, ctx_ref


def run_preset_lineup_ablation(
    *,
    standard_wide_exclude_adopted: bool,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> AblationArtifact:
    """設計窓 · 検証窓で 3 プリセットを比較する."""
    blocks: list[dict[str, object]] = []
    for kind in ("design_material", "validation"):
        block, _ctx = _collect_window_metrics(
            window=U4_WINDOWS[kind],
            standard_no_wide=standard_wide_exclude_adopted,
            oof_path=oof_path,
            params_toml=params_toml,
            unlock_sealed=False,
            artifact_subdir="u4_preset_lineup_ablation",
        )
        blocks.append(dict(block))

    validation_block = next(b for b in blocks if b.get("window_kind") == "validation")
    val_presets = as_list(validation_block.get("presets"))
    val_positive = sum(1 for p in val_presets if (as_float(as_dict(p).get("roi_pct")) or 0.0) >= 100.0)
    status = "validation_pass" if val_positive >= 2 else "validation_mixed"

    artifact: AblationArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": status,
        "standard_wide_exclude_adopted": standard_wide_exclude_adopted,
        "windows": [
            {
                "kind": w.kind,
                "label": w.label,
                "start": w.start,
                "end": w.end,
                "contaminated": w.contaminated,
            }
            for w in U4_WINDOWS.values()
            if w.kind in {"design_material", "validation"}
        ],
        "by_window": blocks,
        "validation_summary": {
            "presets_roi_ge_100_count": val_positive,
            "candidate_fixed": True,
            "standard_variant": "standard_no_wide" if standard_wide_exclude_adopted else "standard_baseline",
        },
        "notes": [
            "検証窓 1 ラウンドのみ。再調整は封印窓以降の探索扱い。",
            "会計は production_pipeline。",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_ablation_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_u4_preset_lineup_ablation_done", status=status)
    return artifact


def run_sealed_final_judgment(
    *,
    standard_wide_exclude_adopted: bool,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = SEALED_JSON,
    md_path: Path = SEALED_MD,
) -> SealedJudgmentArtifact:
    """封印窓 1 回開封で最終採否を判定する."""
    block, _ctx = _collect_window_metrics(
        window=U4_WINDOWS["sealed_test"],
        standard_no_wide=standard_wide_exclude_adopted,
        oof_path=oof_path,
        params_toml=params_toml,
        unlock_sealed=True,
        artifact_subdir="u4_sealed_final_judgment",
    )
    window = U4_WINDOWS["sealed_test"]
    per_preset: list[dict[str, object]] = []
    all_pass = True
    for row in block.get("presets") or []:
        item = as_dict(row)
        viability = _evaluate_preset_viability(item)
        passes = bool(viability.get("passes_sealed_gate"))
        if not passes:
            all_pass = False
        per_preset.append({**item, "viability": viability})

    verdict = "adopted" if all_pass else "continue_review"
    status = "closed" if all_pass else "continue_review"

    artifact: SealedJudgmentArtifact = {
        "generated_at": datetime.now(UTC).isoformat(),
        "experiment_id": "phase_t_u4_sealed_final_judgment",
        "approach": "phase_t_u4_sealed_final_judgment",
        "approach_version": "u4_sealed_final_judgment_v1",
        "status": status,
        "verdict": verdict,
        "window": {
            "kind": window.kind,
            "label": window.label,
            "start": window.start,
            "end": window.end,
            "oof_race_count": block.get("oof_race_count"),
        },
        "lineup": [
            {"key": "standard", "label": "標準 (ワイド除外)" if standard_wide_exclude_adopted else "標準"},
            {"key": "focus", "label": "集中"},
            {"key": "defensive", "label": "守備 (def_s2_wide_exclude)"},
        ],
        "per_preset": per_preset,
        "adoption_decision": {
            "lineup_adopted": all_pass,
            "verdict": verdict,
            "standard_wide_exclude": standard_wide_exclude_adopted,
            "mid_range_in_lineup": False,
            "production_toml_auto_apply": False,
        },
        "notes": [
            "封印窓は 1 回のみ開封。再調整は探索扱い。",
            f"ゲート: ROI>={SEALED_ROI_MIN_PCT}% · 利益>={SEALED_PROFIT_MIN_JPY} · n_bets>=5",
        ],
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(_render_sealed_markdown(artifact), encoding="utf-8")
    logger.info("phase_t_u4_sealed_final_judgment_done", verdict=verdict)
    return artifact


def _render_ablation_markdown(artifact: AblationArtifact) -> str:
    lines = [
        "# Phase T U4 — プリセットラインアップ ablation",
        "",
        "## 要点",
        "",
        "- **目的**: 設計窓と検証窓で標準・集中・守備を比較し、候補を固定する。",
        f"- **結論**: status = **{artifact.get('status')}**。",
        f"- **標準 variant**: {as_dict(artifact.get('validation_summary')).get('standard_variant')}。",
        "",
    ]
    for block in artifact.get("by_window") or []:
        b = as_dict(block)
        lines.extend(
            [
                f"## {b.get('window_label')} ({b.get('window_start')}〜{b.get('window_end')})",
                "",
                "| プリセット | ROI% | 純利益(円) | Max DD | 買い目数 |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for row in as_list(b.get("presets")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('preset_label')} | {item.get('roi_pct')} | "
                f"{item.get('total_profit_jpy')} | {round(as_float(item.get('max_drawdown')) or 0.0, 4)} | "
                f"{item.get('n_bets')} |"
            )
        lines.append("")
    lines.append(f"JSON 正本: `{DEFAULT_JSON}`")
    lines.append("")
    return "\n".join(lines)


def _render_sealed_markdown(artifact: SealedJudgmentArtifact) -> str:
    decision = as_dict(artifact.get("adoption_decision"))
    window = as_dict(artifact.get("window"))
    lines = [
        "# Phase T U4 — 封印窓 最終判定",
        "",
        "## 要点",
        "",
        "- **目的**: 候補固定後、封印窓 1 回だけ開封して採否を決める。",
        f"- **結論**: verdict = **{artifact.get('verdict')}**。",
        f"- **窓**: {window.get('start')}〜{window.get('end')}（{window.get('oof_race_count')} レース）。",
        "",
        "## 1. プリセット別",
        "",
        "| プリセット | ROI% | 純利益(円) | ゲート |",
        "| --- | ---: | ---: | --- |",
    ]
    for row in artifact.get("per_preset") or []:
        item = as_dict(row)
        viability = as_dict(item.get("viability"))
        gate = "PASS" if viability.get("passes_sealed_gate") else "FAIL"
        lines.append(
            f"| {item.get('preset_label')} | {item.get('roi_pct')} | {item.get('total_profit_jpy')} | {gate} |"
        )
    lines.extend(
        [
            "",
            "## 2. 採用判定",
            "",
            f"- **lineup_adopted**: {decision.get('lineup_adopted')}",
            f"- **standard_wide_exclude**: {decision.get('standard_wide_exclude')}",
            f"- **本番 TOML 自動反映**: {decision.get('production_toml_auto_apply')}",
            "",
            f"JSON 正本: `{SEALED_JSON}`",
            "",
        ]
    )
    return "\n".join(lines)
