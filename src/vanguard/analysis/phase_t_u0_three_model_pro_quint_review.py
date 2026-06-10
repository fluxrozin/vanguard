"""Phase T U0 三モデル — PRO 五束指南書完全版レビュー (docs/review)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_u0_three_model_full_comparison import (
    EVAL_SET_FULL,
    EVAL_SET_OVERLAP,
    MODEL_SPECS,
    PRESET_KEYS,
    PRESET_LABELS,
)
from vanguard.analysis.pro_preset_quint_full_report import (
    REPORTING_GUIDE_PATH,
    render_pro_quint_full_work_review_markdown,
)
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact, _attach_equity_svg_files
from vanguard.analysis.standard_v3_unified_backtest_review import _fmt_roi, _pct

DEFAULT_REVIEW_MD = Path("docs/review/pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md")
APPROACH = "phase_t_u0_three_model_pro_quint_review_v1"


def _model_slug(model_key: str) -> str:
    return model_key.replace("-", "_").lower()


def _demote_headings(markdown: str, extra_levels: int = 1) -> str:
    prefix = "#" * extra_levels
    lines: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("#"):
            lines.append(prefix + line)
        else:
            lines.append(line)
    return "\n".join(lines)


def _strip_top_heading(markdown: str) -> str:
    lines = markdown.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
        if lines and not lines[0].strip():
            lines = lines[1:]
    return "\n".join(lines)


def _md_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _load_bt_artifact(path: Path) -> BacktestReviewArtifact:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return cast(BacktestReviewArtifact, raw)


def _resolve_full_bt_paths(artifact: dict[str, object]) -> dict[str, Path]:
    paths = as_dict(artifact.get("bt_artifact_paths"))
    resolved: dict[str, Path] = {}
    for spec in MODEL_SPECS:
        key = f"{spec.key}_{EVAL_SET_FULL.key}"
        raw = paths.get(key)
        if raw is None:
            continue
        path = Path(str(raw))
        if path.is_file():
            resolved[spec.key] = path
    return resolved


def _preset_roi_row(bt: BacktestReviewArtifact, preset_key: str) -> dict[str, object]:
    lt = as_dict(bt.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == preset_key:
            return block
    return {}


def _render_cross_model_sections(
    artifact: dict[str, object],
    bt_by_model: dict[str, BacktestReviewArtifact],
) -> str:
    decision = as_dict(artifact.get("decision"))
    full_pop = as_dict(as_dict(artifact.get("evaluation_sets")).get(EVAL_SET_FULL.key))
    overlap_pop = as_dict(as_dict(artifact.get("evaluation_sets")).get(EVAL_SET_OVERLAP.key))
    model_labels = [spec.label for spec in MODEL_SPECS]
    hdr = ["プリセット", *model_labels]
    align = ["---", *["---:"] * len(model_labels)]

    roi_rows: list[str] = []
    recovery_rows: list[str] = []
    for pk in PRESET_KEYS:
        roi_cells = [PRESET_LABELS[pk]]
        rec_cells = [PRESET_LABELS[pk]]
        for spec in MODEL_SPECS:
            block = _preset_roi_row(bt_by_model.get(spec.key, {}), pk)
            roi_val = as_float(block.get("roi"))
            rec_val = as_float(block.get("recovery_rate"))
            roi_cells.append(_fmt_roi(roi_val) if roi_val is not None else "—")
            rec_cells.append(_pct(rec_val) if rec_val is not None else "—")
        roi_rows.append(_md_row(roi_cells))
        recovery_rows.append(_md_row(rec_cells))

    std_summary_lines: list[str] = []
    for spec in MODEL_SPECS:
        bt = bt_by_model.get(spec.key)
        if bt is None:
            continue
        lt = as_dict(bt.get("longterm"))
        comp = as_dict(lt.get("comparison"))
        std_summary_lines.append(f"- **{spec.label}**: ROI 最大 `{comp.get('best_roi_key', '—')}`")
        for pk in PRESET_KEYS:
            block = _preset_roi_row(bt, pk)
            roi = as_float(block.get("roi"))
            if roi is not None:
                std_summary_lines.append(f"  - {PRESET_LABELS[pk]}: {_fmt_roi(roi)}")

    forbidden = [str(x) for x in as_list(artifact.get("forbidden"))]

    lines = [
        "# Phase T U0 — L1-1 / v2c / v2e 三モデル PRO 五束 BT 比較レビュー (完全版)",
        "",
        "本レポートは `docs/guide/backtest_reporting_guide.md` §9・§10.3 (複数系比較) に沿う。",
        "三モデルは **同一 race_id 集合** で PRO 五束 BT を実行した。",
        "数値正本は各モデル付録の JSON artifact および比較 JSON を参照する。",
        "",
        "## I. 三モデル横断 — エグゼクティブサマリー",
        "",
        f"正本 **{EVAL_SET_FULL.key}** ({full_pop.get('race_count', '—')} レース) で、"
        f"L1-1 / v2c baseline / v2e baseline の OOF 固定予測に同一プリセット群を適用した。",
        f"推奨: **{decision.get('recommendation')}** · maintain_v2c_primary: "
        f"**{decision.get('maintain_v2c_primary')}** · 次フェーズ: **{decision.get('next_phase')}**。",
        "標準 ROI は v2e が最良、保守は全モデルで回収率 100% 未満である。",
        "overlap_legacy_eval は参考のみ（採否判断の正本ではない）。",
        "",
        "### I.1 各モデル 5 preset ROI 概要",
        "",
        *std_summary_lines,
        "",
        "## II. 正本集合メタデータ (指南書 §3)",
        "",
        _md_row(["項目", "内容"]),
        _md_row(["---", "---"]),
        _md_row(["正本 eval", f"{EVAL_SET_FULL.key} ({EVAL_SET_FULL.start}〜{EVAL_SET_FULL.end})"]),
        _md_row(["正本レース数", str(full_pop.get("race_count", ""))]),
        _md_row(["参考 eval", f"{EVAL_SET_OVERLAP.key} ({overlap_pop.get('race_count', '')} レース)"]),
        _md_row(["race_id 一致", str(artifact.get("race_id_alignment_verified"))]),
        _md_row(["指南書", REPORTING_GUIDE_PATH]),
        _md_row(["approach", APPROACH]),
        _md_row(["比較 JSON", str(artifact.get("json_path", ""))]),
        _md_row(["生成", str(artifact.get("generated_at", ""))]),
        "",
        "### II.1 比較対象外 (forbidden)",
        "",
        *[f"- {item}" for item in forbidden],
        "",
        "### II.2 モデル識別",
        "",
        _md_row(["key", "label", "candidate_id", "feature_set", "calibration"]),
        _md_row(["---", "---", "---", "---", "---"]),
    ]
    for row in as_list(artifact.get("model_specs")):
        spec = as_dict(row)
        lines.append(
            _md_row(
                [
                    str(spec.get("key", "")),
                    str(spec.get("label", "")),
                    str(spec.get("candidate_id", "")),
                    str(spec.get("feature_set_id", "")),
                    str(spec.get("calibration", "")),
                ]
            )
        )

    lines.extend(
        [
            "",
            "## III. プリセット ROI マトリクス (正本 full_202501_202602)",
            "",
            "### III.1 ROI",
            "",
            _md_row(hdr),
            _md_row(align),
            *roi_rows,
            "",
            "### III.2 回収率",
            "",
            _md_row(hdr),
            _md_row(align),
            *recovery_rows,
            "",
            "## IV. 判定・次フェーズ",
            "",
            f"- recommendation: **{decision.get('recommendation')}**",
            f"- best_standard_model: **{decision.get('best_standard_model')}**",
            f"- best_conservative_model: **{decision.get('best_conservative_model')}**",
            f"- all_conservative_below_100pct: **{decision.get('all_conservative_below_100pct')}**",
            f"- next_phase: **{decision.get('next_phase')}**",
            "",
        ]
    )
    for note in as_list(decision.get("narrative")):
        lines.append(f"- {note}")

    lines.extend(
        [
            "",
            "---",
            "",
            "## V. 付録構成",
            "",
            "以下は各モデルについて指南書完全版 (単一モデル × PRO 五束) を付録として収録する。",
            "表・資金曲線 SVG・統計検定は付録内が正本である。",
            "",
        ]
    )
    for idx, spec in enumerate(MODEL_SPECS, start=1):
        bt_path = _resolve_full_bt_paths(artifact).get(spec.key)
        path_note = str(bt_path) if bt_path is not None else "—"
        lines.append(f"- **付録 {chr(ord('A') + idx - 1)}** — {spec.label}: BT JSON `{path_note}`")
    lines.append("")
    lines.append("---")
    lines.append("")
    return "\n".join(lines)


def render_u0_three_model_pro_quint_review_markdown(
    artifact: dict[str, object],
    *,
    enriched_bt_by_model: dict[str, BacktestReviewArtifact] | None = None,
) -> str:
    """三モデル横断サマリー + 各モデル PRO 五束完全版付録."""
    bt_paths = _resolve_full_bt_paths(artifact)
    if enriched_bt_by_model is None:
        enriched_bt_by_model = {key: _load_bt_artifact(path) for key, path in bt_paths.items()}

    parts = [_render_cross_model_sections(artifact, enriched_bt_by_model)]

    for idx, spec in enumerate(MODEL_SPECS):
        bt = enriched_bt_by_model.get(spec.key)
        if bt is None:
            parts.append(f"## 付録 {chr(ord('A') + idx)} — {spec.label}\n\nBT artifact 未生成。\n")
            continue
        body = render_pro_quint_full_work_review_markdown(bt)
        body = _strip_top_heading(body)
        body = _demote_headings(body, extra_levels=1)
        parts.append(
            "\n".join(
                [
                    f"## 付録 {chr(ord('A') + idx)} — {spec.label} (PRO 五束 指南書完全版)",
                    "",
                    f"- model_key: `{spec.key}`",
                    f"- candidate_id: `{spec.candidate_id}`",
                    f"- eval: `{EVAL_SET_FULL.key}`",
                    "",
                    body,
                    "",
                    "---",
                    "",
                ]
            )
        )

    return "\n".join(parts) + "\n"


def save_u0_three_model_pro_quint_review(
    artifact: dict[str, object],
    review_path: Path = DEFAULT_REVIEW_MD,
) -> Path:
    """docs/review 超長レビューと資金曲線 SVG を書き出す."""
    review_path.parent.mkdir(parents=True, exist_ok=True)
    bt_paths = _resolve_full_bt_paths(artifact)
    enriched: dict[str, BacktestReviewArtifact] = {}
    appendix_stem = review_path.stem
    for spec in MODEL_SPECS:
        path = bt_paths.get(spec.key)
        if path is None:
            continue
        bt = _load_bt_artifact(path)
        svg_base = review_path.parent / f"{appendix_stem}_{_model_slug(spec.key)}"
        enriched[spec.key] = _attach_equity_svg_files(bt, output_path=svg_base.with_suffix(".md"))

    review_path.write_text(
        render_u0_three_model_pro_quint_review_markdown(artifact, enriched_bt_by_model=enriched),
        encoding="utf-8",
    )
    return review_path
