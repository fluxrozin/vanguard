"""Stage1 L4 Phase 0 — FPA009 ベースライン 3 枠の失敗分解."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    _slice_tickets,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.phase_t_u4_standard_failure_dissection import (
    FailureSliceAnalysis,
    analyze_failure_slice,
)
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    DEFAULT_OUTPUT_ROOT,
    PRESET_CACHE_FILENAMES,
    PresetKey,
)

logger = structlog.get_logger()

EXPERIMENT_ID = "stage1_l4_phase0_preset_failure_dissection"
APPROACH_VERSION = "l4_phase0_fpa009_baseline_v1"

DEFAULT_JSON = Path("artifacts/monitoring/stage1_l4_phase0/stage1_l4_phase0_preset_failure_dissection_20260615.json")
DEFAULT_MD = Path("docs/analysis/evidence/stage1_l4_phase0_preset_failure_dissection_20260615.md")

PRESET_UI_LABELS: dict[PresetKey, str] = {
    "standard": "標準(堅実)",
    "focus": "利益最大",
    "defensive": "別券種",
}

PHASE0_SLICES: tuple[dict[str, str], ...] = (
    {
        "slice_id": "year_2025",
        "label": "2025通年",
        "start": "2025-01-01",
        "end": "2025-12-31",
        "kind": "year",
    },
    {
        "slice_id": "q_2025_q3",
        "label": "2025年Q3（7〜9月）",
        "start": "2025-07-01",
        "end": "2025-09-30",
        "kind": "quarter",
    },
    {
        "slice_id": "year_2026_ytd",
        "label": "2026 YTD",
        "start": "2026-01-01",
        "end": PERFORMANCE_TEST_END,
        "kind": "ytd",
    },
    {
        "slice_id": "overall",
        "label": "全体（性能監査窓）",
        "start": PERFORMANCE_TEST_START,
        "end": PERFORMANCE_TEST_END,
        "kind": "audit_window",
    },
)


class PresetFailureArtifact(TypedDict, total=False):
    preset_key: str
    ui_label: str
    cache_path: str
    n_purchased_rows: int
    oof_race_count: int
    slices: list[FailureSliceAnalysis]
    hypotheses: list[str]


class L4Phase0Artifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach_version: str
    status: str
    baseline: str
    audit_window: dict[str, str]
    presets: list[PresetFailureArtifact]
    cross_preset_notes: list[str]
    json_path: str
    md_path: str


def _empty_skipped_like(purchased: pd.DataFrame) -> pd.DataFrame:
    """購入後ゲート用 skipped 相当の空 DataFrame を返す."""
    return purchased.iloc[0:0].copy()


def _load_purchased_cache(preset_key: PresetKey, cache_root: Path) -> pd.DataFrame:
    """FPA009 購入 CSV キャッシュを読み込む."""
    path = cache_root / PRESET_CACHE_FILENAMES[preset_key]
    if not path.is_file():
        msg = f"購入キャッシュが無い: {path}"
        raise FileNotFoundError(msg)
    return pd.read_csv(path)


def _oof_race_count(purchased: pd.DataFrame, start: str, end: str) -> int:
    sliced = _slice_tickets(purchased, start, end)
    if sliced.empty or "race_id" not in sliced.columns:
        return 0
    return int(sliced["race_id"].nunique())


def analyze_preset_failures(
    preset_key: PresetKey,
    purchased: pd.DataFrame,
    *,
    cache_path: Path,
) -> PresetFailureArtifact:
    """1 プリセットの Phase 0 スライス分解を構築する."""
    skipped = _empty_skipped_like(purchased)
    slices: list[FailureSliceAnalysis] = []
    for slice_def in PHASE0_SLICES:
        race_count = _oof_race_count(purchased, slice_def["start"], slice_def["end"])
        slice_result = analyze_failure_slice(
            purchased,
            skipped,
            slice_def,
            oof_race_count=race_count,
        )
        summary = as_dict(slice_result.get("summary"))
        summary["preset_key"] = preset_key
        summary["preset_label"] = PRESET_UI_LABELS[preset_key]
        slice_result["summary"] = summary
        slices.append(slice_result)
    # build_failure_hypotheses は Q4 / 2026-01〜02 向け — year_2025 用に拡張
    hypotheses = _build_l4_hypotheses(preset_key, slices)
    return cast(
        PresetFailureArtifact,
        {
            "preset_key": preset_key,
            "ui_label": PRESET_UI_LABELS[preset_key],
            "cache_path": str(cache_path),
            "n_purchased_rows": len(purchased),
            "oof_race_count": _oof_race_count(purchased, PERFORMANCE_TEST_START, PERFORMANCE_TEST_END),
            "slices": slices,
            "hypotheses": hypotheses,
        },
    )


def _worst_profit_lines(rows: list[object], label_key: str, limit: int = 3) -> list[str]:
    scored: list[tuple[float, str]] = []
    for row_obj in rows:
        row = as_dict(row_obj)
        profit = as_int(row.get("total_profit"))
        n_bets = as_int(row.get("n_bets")) or 0
        if profit is None or n_bets <= 0:
            continue
        label = str(row.get(label_key, ""))
        recovery = as_float(row.get("recovery_rate_pct"))
        recovery_txt = f"{recovery:.1f}%" if recovery is not None else "—"
        scored.append((float(profit), f"{label}: {n_bets}点 · 回収{recovery_txt} · 損益{profit:,}円"))
    scored.sort(key=lambda x: x[0])
    return [line for _, line in scored[:limit]]


def _build_l4_hypotheses(preset_key: PresetKey, slices: list[FailureSliceAnalysis]) -> list[str]:
    """2025 通年・Q3 中心の仮説メモを生成する."""
    by_id = {s["slice_id"]: s for s in slices}
    hypotheses: list[str] = []
    label = PRESET_UI_LABELS[preset_key]

    y2025 = by_id.get("year_2025")
    if y2025 is not None:
        summary = as_dict(y2025.get("summary"))
        recovery = as_float(summary.get("recovery_rate_pct"))
        profit = as_int(summary.get("total_profit"))
        if recovery is not None and recovery < 100.0:
            hypotheses.append(
                f"{label}の2025通年は回収{recovery:.1f}%（損益{profit:,}円）— 全体ROI改善の主ボトルネック。"
            )
        worst_bt = _worst_profit_lines(as_list(y2025.get("by_bet_type")), "bet_type_ja")
        if worst_bt:
            hypotheses.append(f"{label} 2025通年の損失寄与券種: {'; '.join(worst_bt)}。")
        worst_odds = _worst_profit_lines(as_list(y2025.get("odds_band_purchased")), "band")
        if worst_odds:
            hypotheses.append(f"{label} 2025通年の損失寄与オッズ帯: {'; '.join(worst_odds)}。")

    q3 = by_id.get("q_2025_q3")
    if q3 is not None:
        summary = as_dict(q3.get("summary"))
        recovery = as_float(summary.get("recovery_rate_pct"))
        if recovery is not None and recovery < 90.0:
            hypotheses.append(f"{label}の2025年Q3は回収{recovery:.1f}% — 季節要因またはレジームシフトの疑い。")

    if not hypotheses:
        hypotheses.append(f"{label}: 重点スライスで単一要因は未特定。帯別表を参照。")
    return hypotheses


def _cross_preset_notes(presets: list[PresetFailureArtifact]) -> list[str]:
    """3 枠横断の所見を生成する."""
    notes: list[str] = []
    y2025_roi: list[tuple[str, float]] = []
    for preset in presets:
        key = str(preset.get("preset_key", ""))
        for sl in as_list(preset.get("slices")):
            row = as_dict(sl)
            if row.get("slice_id") != "year_2025":
                continue
            summary = as_dict(row.get("summary"))
            roi = as_float(summary.get("recovery_rate_pct"))
            if roi is not None:
                y2025_roi.append((key, roi))
    if y2025_roi:
        worst = min(y2025_roi, key=lambda x: x[1])
        best = max(y2025_roi, key=lambda x: x[1])
        notes.append(
            f"2025通年ROI最悪: {PRESET_UI_LABELS[cast(PresetKey, worst[0])]} {worst[1]:.1f}% · "
            f"最良: {PRESET_UI_LABELS[cast(PresetKey, best[0])]} {best[1]:.1f}%"
        )
    notes.append("是正レーンは固定OOF+MILP/ゲートのみ — L1〜L4 改善は本レーンの対象。")
    return notes


def render_l4_phase0_markdown(artifact: L4Phase0Artifact) -> str:
    """Phase 0 成果物を Markdown に整形する."""
    lines = [
        "# Stage1 L4 Phase 0 — 3 枠失敗分解（FPA009 ベースライン）— 2026-06-15",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- experiment_id: `{artifact.get('experiment_id', '')}`",
        "",
        "## 要点",
        "",
        "- **目的**: FPA009 ベースライン購入行から、2025 通年赤字の券種・帯・月を 3 枠分固定する。",
        "- **結論**: Phase 1（特徴量・モデル）の仮説入力として利用する。",
        "",
        "## 1. 監査窓",
        "",
        f"| 開始 | {PERFORMANCE_TEST_START} |",
        f"| 終了 | {PERFORMANCE_TEST_END} |",
        "",
    ]
    for preset in as_list(artifact.get("presets")):
        p = as_dict(preset)
        key = str(p.get("preset_key", ""))
        ui = str(p.get("ui_label", key))
        lines.extend(
            [
                f"## 2.{key} — {ui}",
                "",
                f"- キャッシュ: `{p.get('cache_path', '')}`",
                f"- 購入行数: {p.get('n_purchased_rows', '—')}",
                "",
            ]
        )
        for sl_obj in as_list(p.get("slices")):
            sl = as_dict(sl_obj)
            summary = as_dict(sl.get("summary"))
            lines.append(
                f"### {sl.get('label', '')} — 回収 "
                f"{as_float(summary.get('recovery_rate_pct')) or 0:.1f}% · "
                f"損益 {as_int(summary.get('total_profit')) or 0:,} 円 · "
                f"買い目 {as_int(summary.get('n_bets')) or 0} 点"
            )
            lines.append("")
        for hyp in as_list(p.get("hypotheses")):
            lines.append(f"- {hyp}")
        lines.append("")
    for note in as_list(artifact.get("cross_preset_notes")):
        lines.append(f"- {note}")
    lines.append("")
    lines.append(f"JSON 正本: `{DEFAULT_JSON}`")
    return "\n".join(lines)


def run_l4_phase0_preset_failure_dissection(
    *,
    cache_root: Path = DEFAULT_OUTPUT_ROOT,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> L4Phase0Artifact:
    """L4 Phase 0: 3 枠 FPA009 購入キャッシュの失敗分解を実行する."""
    preset_results: list[PresetFailureArtifact] = []
    for preset_key in ("standard", "focus", "defensive"):
        cache_path = cache_root / PRESET_CACHE_FILENAMES[preset_key]
        purchased = _load_purchased_cache(preset_key, cache_root)
        preset_results.append(analyze_preset_failures(preset_key, purchased, cache_path=cache_path))
        logger.info(
            "l4_phase0_preset_done",
            preset=preset_key,
            rows=len(purchased),
        )

    artifact = cast(
        L4Phase0Artifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "experiment_id": EXPERIMENT_ID,
            "approach_version": APPROACH_VERSION,
            "status": "phase0_complete",
            "baseline": "fpa009_v3_oof_milp_remediation_no_gates",
            "audit_window": {
                "start": PERFORMANCE_TEST_START,
                "end": PERFORMANCE_TEST_END,
            },
            "presets": preset_results,
            "cross_preset_notes": _cross_preset_notes(preset_results),
        },
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_l4_phase0_markdown(artifact), encoding="utf-8")
    logger.info("l4_phase0_complete", json_path=str(json_path), md_path=str(md_path))
    artifact["json_path"] = str(json_path)
    artifact["md_path"] = str(md_path)
    return artifact
