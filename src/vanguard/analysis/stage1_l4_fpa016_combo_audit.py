"""FPA016: L4 Phase 3 3 系組み合わせ横並び監査."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

import structlog

from vanguard.analysis.stage1_l4_fpa015_audit import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_FPA015_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_fpa015_audit import (
    FPA015_REVIEW_ID,
    run_l4_fpa015_audit,
)
from vanguard.analysis.stage1_l4_gate7d_combo_audit import (
    FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
    FOCUS69_GATE7D_COMBO_CONFIG,
    FPA015_GATE7D_COMBO_CONFIG,
    Gate7dComboConfig,
    run_gate7d_combo_audit,
)
from vanguard.analysis.stage1_l4_phase3_milp_swap_combo_audit import (
    DEFAULT_FPA015_BASELINE_JSON,
    DEFENSIVE7C_SWAP_CONFIG,
    FOCUS69_SWAP_CONFIG,
    STANDARD7A_SWAP_CONFIG,
    Phase3MilpSwapComboConfig,
    run_phase3_milp_swap_fpa015_combo_audit,
)

logger = structlog.get_logger()

FPA016_REVIEW_ID = "20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix"
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_fpa016_combo_audit")
DEFAULT_OUTPUT_JSON = "fpa016_l4_phase3_combo_audit.json"
DEFAULT_COMPARISON_MD = "fpa016_phase3_combo_comparison.md"
DEFAULT_REVIEW_ROOT = Path("docs/review")
DEFAULT_FPA015_GATE_SUMMARY = "PG-L4-4 #4 · #38 · #49"

VariantId = Literal[
    "fpa015_baseline",
    "focus69_gate38",
    "focus69_gate7d21_hybrid",
    "fpa015_gate7d_best",
    "focus69_gate7d_best",
    "standard7a_fpa015",
    "defensive7c_fpa015",
]

PHASE3_SWAP_VARIANT_CONFIGS: dict[str, Phase3MilpSwapComboConfig] = {
    "focus69_gate38": FOCUS69_SWAP_CONFIG,
    "standard7a_fpa015": STANDARD7A_SWAP_CONFIG,
    "defensive7c_fpa015": DEFENSIVE7C_SWAP_CONFIG,
}

GATE7D_COMBO_CONFIGS: dict[str, Gate7dComboConfig] = {
    "fpa015_gate7d_best": FPA015_GATE7D_COMBO_CONFIG,
    "focus69_gate7d_best": FOCUS69_GATE7D_COMBO_CONFIG,
    "focus69_gate7d21_hybrid": FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG,
}


@dataclass(frozen=True, slots=True)
class ComboVariantSpec:
    """FPA016 比較行のメタデータ."""

    variant_id: VariantId
    label: str
    milp_summary: str
    gate_summary: str
    lane_id: str
    source_json: Path


DEFAULT_VARIANT_SPECS: tuple[ComboVariantSpec, ...] = (
    ComboVariantSpec(
        variant_id="fpa015_baseline",
        label="FPA015 本番正本",
        milp_summary="PG-L4-1 #56 · PG-L4-2 #16 · PG-7 #17",
        gate_summary="PG-L4-4 #4 · #38 · #49",
        lane_id="PG-L4-5",
        source_json=DEFAULT_FPA015_OUTPUT_ROOT / "fpa015_l4_milp_gates_audit.json",
    ),
    ComboVariantSpec(
        variant_id="focus69_gate38",
        label=FOCUS69_SWAP_CONFIG.label,
        milp_summary=FOCUS69_SWAP_CONFIG.milp_summary,
        gate_summary=DEFAULT_FPA015_GATE_SUMMARY,
        lane_id=FOCUS69_SWAP_CONFIG.lane_id,
        source_json=FOCUS69_SWAP_CONFIG.default_output_root / FOCUS69_SWAP_CONFIG.default_output_json,
    ),
    ComboVariantSpec(
        variant_id="focus69_gate7d21_hybrid",
        label=FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.label,
        milp_summary=FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.milp_summary,
        gate_summary=FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.gate_summary,
        lane_id=FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.lane_id,
        source_json=(
            FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.default_output_root
            / FOCUS69_GATE7D21_HYBRID_COMBO_CONFIG.default_output_json
        ),
    ),
    ComboVariantSpec(
        variant_id="fpa015_gate7d_best",
        label=FPA015_GATE7D_COMBO_CONFIG.label,
        milp_summary=FPA015_GATE7D_COMBO_CONFIG.milp_summary,
        gate_summary=FPA015_GATE7D_COMBO_CONFIG.gate_summary,
        lane_id=FPA015_GATE7D_COMBO_CONFIG.lane_id,
        source_json=FPA015_GATE7D_COMBO_CONFIG.default_output_root / FPA015_GATE7D_COMBO_CONFIG.default_output_json,
    ),
    ComboVariantSpec(
        variant_id="focus69_gate7d_best",
        label=FOCUS69_GATE7D_COMBO_CONFIG.label,
        milp_summary=FOCUS69_GATE7D_COMBO_CONFIG.milp_summary,
        gate_summary=FOCUS69_GATE7D_COMBO_CONFIG.gate_summary,
        lane_id=FOCUS69_GATE7D_COMBO_CONFIG.lane_id,
        source_json=FOCUS69_GATE7D_COMBO_CONFIG.default_output_root / FOCUS69_GATE7D_COMBO_CONFIG.default_output_json,
    ),
    ComboVariantSpec(
        variant_id="standard7a_fpa015",
        label=STANDARD7A_SWAP_CONFIG.label,
        milp_summary=STANDARD7A_SWAP_CONFIG.milp_summary,
        gate_summary=DEFAULT_FPA015_GATE_SUMMARY,
        lane_id=STANDARD7A_SWAP_CONFIG.lane_id,
        source_json=STANDARD7A_SWAP_CONFIG.default_output_root / STANDARD7A_SWAP_CONFIG.default_output_json,
    ),
    ComboVariantSpec(
        variant_id="defensive7c_fpa015",
        label=DEFENSIVE7C_SWAP_CONFIG.label,
        milp_summary=DEFENSIVE7C_SWAP_CONFIG.milp_summary,
        gate_summary=DEFAULT_FPA015_GATE_SUMMARY,
        lane_id=DEFENSIVE7C_SWAP_CONFIG.lane_id,
        source_json=DEFENSIVE7C_SWAP_CONFIG.default_output_root / DEFENSIVE7C_SWAP_CONFIG.default_output_json,
    ),
)


def format_fpa016_audit_command(*, review_id: str = FPA016_REVIEW_ID) -> str:
    """FPA016 監査の再現コマンド正本を返す."""
    return f"uv run task analysis:stage1-l4-fpa016-combo-audit -- --review-id {review_id}"


def _pairwise_row(pairwise: list[dict[str, Any]], label: str) -> dict[str, Any] | None:
    for row in pairwise:
        if row.get("label") == label:
            return row
    return None


def normalize_variant_manifest(
    manifest: dict[str, Any],
    *,
    spec: ComboVariantSpec,
) -> dict[str, Any]:
    """単一 variant の監査 JSON を FPA016 比較行に正規化する."""
    goals = cast(dict[str, Any], manifest.get("goal_assessment", {}))
    tier_s = cast(dict[str, Any], manifest.get("tier_s_assessment", {}))
    metrics = cast(dict[str, dict[str, Any]], manifest.get("per_preset_metrics", {}))
    pairwise = cast(list[dict[str, Any]], manifest.get("pairwise_stats", []))
    foc_def = _pairwise_row(pairwise, "守備 vs 集中")
    foc_std = _pairwise_row(pairwise, "集中 vs 標準")

    purchase_rates = goals.get("purchase_rates", {})
    if not isinstance(purchase_rates, dict):
        purchase_rates = {key: metrics.get(key, {}).get("purchase_rate") for key in ("standard", "focus", "defensive")}

    return {
        "variant_id": spec.variant_id,
        "label": spec.label,
        "lane_id": spec.lane_id,
        "milp_summary": spec.milp_summary,
        "gate_summary": spec.gate_summary,
        "source_json": str(spec.source_json),
        "adoption_tier": manifest.get("adoption_tier"),
        "objective_score": manifest.get("objective_score"),
        "goal_assessment": goals,
        "tier_s_assessment": tier_s,
        "per_preset_metrics": metrics,
        "pairwise_stats": pairwise,
        "focus_metrics": metrics.get("focus", {}),
        "summary": {
            "g_roi": bool(goals.get("g_roi")),
            "g_year": bool(goals.get("g_year")),
            "g_pr": bool(goals.get("g_pr_product_order")),
            "g_corr": bool(goals.get("g_corr")),
            "g_band_met": bool(goals.get("g_band_met")),
            "tier_s_g_year": bool(tier_s.get("g_year")),
            "tier_s_g_corr": bool(tier_s.get("g_corr")),
            "focus_roi_2025": metrics.get("focus", {}).get("year_2025_recovery_rate_pct"),
            "focus_roi_2026_ytd": metrics.get("focus", {}).get("year_2026_ytd_recovery_rate_pct"),
            "focus_roi_overall": metrics.get("focus", {}).get("overall_recovery_rate_pct"),
            "focus_pr": metrics.get("focus", {}).get("purchase_rate"),
            "overlap_def_vs_focus_pct_of_def": foc_def.get("overlap_pct_of_a") if foc_def else None,
            "overlap_def_vs_focus_pct_of_focus": foc_def.get("overlap_pct_of_b") if foc_def else None,
            "overlap_focus_vs_std": foc_std.get("overlap_pct_of_a") if foc_std else None,
        },
    }


def _goal_icon(value: bool | None) -> str:
    if value is True:
        return "✅"
    if value is False:
        return "❌"
    return "—"


def _focus_row_line(variant: dict[str, Any], baseline_focus: dict[str, Any]) -> str:
    focus = cast(dict[str, Any], variant.get("focus_metrics", {}))
    roi_2025 = focus.get("year_2025_recovery_rate_pct")
    roi_2026 = focus.get("year_2026_ytd_recovery_rate_pct")
    base_2025 = baseline_focus.get("year_2025_recovery_rate_pct")
    base_2026 = baseline_focus.get("year_2026_ytd_recovery_rate_pct")
    delta_2025 = (
        f"{float(roi_2025) - float(base_2025):+.2f}"
        if isinstance(roi_2025, (int, float)) and isinstance(base_2025, (int, float))
        else "—"
    )
    delta_2026 = (
        f"{float(roi_2026) - float(base_2026):+.2f}"
        if isinstance(roi_2026, (int, float)) and isinstance(base_2026, (int, float))
        else "—"
    )
    overall = focus.get("overall_recovery_rate_pct")
    overall_text = f"{float(overall):.2f}%" if isinstance(overall, (int, float)) else "—"
    roi_2025_text = f"{float(roi_2025):.2f}%" if isinstance(roi_2025, (int, float)) else "—"
    roi_2026_text = f"{float(roi_2026):.2f}%" if isinstance(roi_2026, (int, float)) else "—"
    pr = float(focus.get("purchase_rate", 0.0)) * 100.0
    return (
        f"| {variant['label']} | {overall_text} | {roi_2025_text} | {roi_2026_text} | "
        f"{pr:.2f}% | {delta_2025} | {delta_2026} |"
    )


def write_fpa016_comparison_md(
    *,
    review_dir: Path,
    review_id: str,
    variants: list[dict[str, Any]],
    baseline_variant_id: VariantId = "fpa015_baseline",
) -> Path:
    """FPA015 と Phase 3 候補の横並び比較表を書き出す."""
    review_dir.mkdir(parents=True, exist_ok=True)
    path = review_dir / DEFAULT_COMPARISON_MD
    baseline = next(v for v in variants if v["variant_id"] == baseline_variant_id)
    base_focus = cast(dict[str, Any], baseline.get("focus_metrics", {}))

    lines = [
        "# FPA015 ↔ FPA016 Phase 3 組み合わせ比較",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| FPA015 review | [`{FPA015_REVIEW_ID}`](../{FPA015_REVIEW_ID}/review.md) |",
        f"| FPA016 review | [`{review_id}`](./review.md) |",
        "",
        "## 1. 組み合わせ一覧",
        "",
        "| ID | ラベル | MILP | ゲート | Tier |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for variant in variants:
        lines.append(
            f"| `{variant['variant_id']}` | {variant['label']} | {variant['milp_summary']} | "
            f"{variant['gate_summary']} | **{variant.get('adoption_tier', '—')}** |"
        )

    lines.extend(
        [
            "",
            "## 2. 採用ゴール横並び",
            "",
            "| variant | G-ROI | G-YEAR | G-PR | G-CORR | G-BAND | Tier |",
            "| --- | --- | --- | --- | --- | --- | ---: |",
        ]
    )
    for variant in variants:
        summary = cast(dict[str, Any], variant.get("summary", {}))
        lines.append(
            f"| {variant['label']} | {_goal_icon(summary.get('g_roi'))} | "
            f"{_goal_icon(summary.get('g_year'))} | {_goal_icon(summary.get('g_pr'))} | "
            f"{_goal_icon(summary.get('g_corr'))} | {_goal_icon(summary.get('g_band_met'))} | "
            f"**{variant.get('adoption_tier', '—')}** |"
        )

    lines.extend(
        [
            "",
            "## 3. 利益最大(ゲート後)",
            "",
            "| variant | 全窓 ROI | 2025 | 2026 YTD | PR | Δ2025 vs FPA015 | Δ2026 vs FPA015 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for variant in variants:
        lines.append(_focus_row_line(variant, base_focus))

    lines.extend(
        [
            "",
            "## 4. G-CORR(別券種 vs 利益最大)",
            "",
            "| variant | overlap(別券種側) | overlap(利益最大側) |",
            "| --- | ---: | ---: |",
        ]
    )
    for variant in variants:
        summary = cast(dict[str, Any], variant.get("summary", {}))
        ov_a = summary.get("overlap_def_vs_focus_pct_of_def")
        ov_b = summary.get("overlap_def_vs_focus_pct_of_focus")
        ov_a_pct = f"{float(ov_a) * 100:.1f}%" if isinstance(ov_a, (int, float)) else "—"
        ov_b_pct = f"{float(ov_b) * 100:.1f}%" if isinstance(ov_b, (int, float)) else "—"
        lines.append(f"| {variant['label']} | {ov_a_pct} | {ov_b_pct} |")

    lines.extend(
        [
            "",
            "## 5. 3 系 ROI(ゲート後)",
            "",
            "| variant | 標準 | 利益最大 | 別券種 |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for variant in variants:
        metrics = cast(dict[str, dict[str, Any]], variant.get("per_preset_metrics", {}))
        std = metrics.get("standard", {}).get("overall_recovery_rate_pct")
        foc = metrics.get("focus", {}).get("overall_recovery_rate_pct")
        defn = metrics.get("defensive", {}).get("overall_recovery_rate_pct")
        if isinstance(std, (int, float)) and isinstance(foc, (int, float)) and isinstance(defn, (int, float)):
            lines.append(f"| {variant['label']} | {float(std):.2f}% | {float(foc):.2f}% | {float(defn):.2f}% |")
        else:
            lines.append(f"| {variant['label']} | — | — | — |")

    lines.extend(
        [
            "",
            "## 6. Tier S 候補ランキング(利益最大 2025 + G-CORR)",
            "",
            "| 順位 | variant | Tier | G-CORR | 利益最大 2025 | 利益最大 2026 | 推奨 |",
            "| ---: | --- | ---: | --- | ---: | ---: | --- |",
        ]
    )

    def _rank_key(v: dict[str, Any]) -> tuple[int, int, float, float]:
        summary = cast(dict[str, Any], v.get("summary", {}))
        focus = cast(dict[str, Any], v.get("focus_metrics", {}))
        tier_b = 1 if v.get("adoption_tier") == "B" else 0
        g_corr = 1 if summary.get("g_corr") else 0
        roi_2025 = float(focus.get("year_2025_recovery_rate_pct") or 0.0)
        roi_all = float(focus.get("overall_recovery_rate_pct") or 0.0)
        return (tier_b, g_corr, roi_2025, roi_all)

    ranked = sorted(variants, key=_rank_key, reverse=True)
    practical_id: str | None = None
    for candidate in ranked:
        cand_summary = cast(dict[str, Any], candidate.get("summary", {}))
        if candidate.get("adoption_tier") == "B" and cand_summary.get("g_corr"):
            practical_id = str(candidate["variant_id"])
            break
    for rank, variant in enumerate(ranked, start=1):
        summary = cast(dict[str, Any], variant.get("summary", {}))
        focus = cast(dict[str, Any], variant.get("focus_metrics", {}))
        roi_2025 = focus.get("year_2025_recovery_rate_pct")
        roi_2026 = focus.get("year_2026_ytd_recovery_rate_pct")
        roi_2025_text = f"{float(roi_2025):.1f}%" if isinstance(roi_2025, (int, float)) else "—"
        roi_2026_text = f"{float(roi_2026):.1f}%" if isinstance(roi_2026, (int, float)) else "—"
        recommend = ""
        if variant["variant_id"] == practical_id:
            recommend = "実務候補"
        elif summary.get("g_corr") and variant.get("adoption_tier") == "B":
            recommend = "参考"
        lines.append(
            f"| {rank} | {variant['label']} | **{variant.get('adoption_tier', '—')}** | "
            f"{_goal_icon(summary.get('g_corr'))} | {roi_2025_text} | {roi_2026_text} | {recommend} |"
        )

    lines.extend(
        [
            "",
            "## 7. 再現",
            "",
            "```bash",
            format_fpa016_audit_command(review_id=review_id),
            "```",
            "",
            "**本番 TOML 自動反映**: 禁止",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _load_or_run_variant(
    spec: ComboVariantSpec,
    *,
    refresh: bool,
    fpa015_output_root: Path,
    fpa015_baseline_json: Path,
) -> dict[str, Any]:
    if not refresh and spec.source_json.is_file():
        return cast(dict[str, Any], json.loads(spec.source_json.read_text(encoding="utf-8")))

    if spec.variant_id == "fpa015_baseline":
        return run_l4_fpa015_audit(
            output_root=fpa015_output_root,
            skip_audit_export=True,
        )
    swap_config = PHASE3_SWAP_VARIANT_CONFIGS.get(spec.variant_id)
    if swap_config is not None:
        return run_phase3_milp_swap_fpa015_combo_audit(
            swap_config,
            fpa015_baseline_json=fpa015_baseline_json,
            output_root=swap_config.default_output_root,
        )
    gate7d_config = GATE7D_COMBO_CONFIGS.get(spec.variant_id)
    if gate7d_config is not None:
        return run_gate7d_combo_audit(
            gate7d_config,
            fpa015_baseline_json=fpa015_baseline_json,
            output_root=gate7d_config.default_output_root,
        )
    msg = f"未知の variant: {spec.variant_id}"
    raise ValueError(msg)


def append_fpa016_review_stub(
    review_path: Path,
    *,
    review_id: str,
    variants: list[dict[str, Any]],
    comparison_path: Path,
) -> None:
    """review.md が無い場合に FPA016 スタブを書き出す."""
    review_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "---",
        f'review_id: "{review_id}"',
        f'generated_at: "{datetime.now(tz=UTC).isoformat()}"',
        "lane: FPA016",
        "---",
        "",
        f"# U4 Production Performance Audit — {review_id}",
        "",
        "## 要点",
        "",
        "- **FPA016**: L4 Phase 3 の 3 系組み合わせ横並び監査",
        f"- **比較表**: [`{comparison_path.name}`](./{comparison_path.name})",
        "",
        "## 登録 variant",
        "",
    ]
    for variant in variants:
        summary = cast(dict[str, Any], variant.get("summary", {}))
        lines.append(
            f"- **{variant['label']}** — Tier **{variant.get('adoption_tier', '—')}** · "
            f"G-CORR {_goal_icon(summary.get('g_corr'))} · "
            f"利益最大 2025 {summary.get('focus_roi_2025')}%"
        )
    lines.extend(
        [
            "",
            "**本番 TOML 自動反映**: 禁止",
            "",
        ]
    )
    review_path.write_text("\n".join(lines), encoding="utf-8")


def run_l4_fpa016_combo_audit(
    *,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    review_id: str = FPA016_REVIEW_ID,
    fpa015_output_root: Path = DEFAULT_FPA015_OUTPUT_ROOT,
    fpa015_baseline_json: Path = DEFAULT_FPA015_BASELINE_JSON,
    refresh: bool = False,
    variant_specs: tuple[ComboVariantSpec, ...] = DEFAULT_VARIANT_SPECS,
) -> dict[str, Any]:
    """FPA016 3 系組み合わせ横並び監査を実行する."""
    output_root.mkdir(parents=True, exist_ok=True)
    normalized_variants: list[dict[str, Any]] = []
    raw_manifests: dict[str, Any] = {}

    for spec in variant_specs:
        manifest = _load_or_run_variant(
            spec,
            refresh=refresh,
            fpa015_output_root=fpa015_output_root,
            fpa015_baseline_json=fpa015_baseline_json,
        )
        raw_manifests[spec.variant_id] = manifest
        normalized_variants.append(normalize_variant_manifest(manifest, spec=spec))

    review_dir = review_output_root / review_id
    comparison_path = write_fpa016_comparison_md(
        review_dir=review_dir,
        review_id=review_id,
        variants=normalized_variants,
    )
    append_fpa016_review_stub(
        review_dir / "review.md",
        review_id=review_id,
        variants=normalized_variants,
        comparison_path=comparison_path,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": review_id,
        "lane_id": "FPA016",
        "method": "fpa016_l4_phase3_combo_matrix_audit",
        "variant_specs": [
            {
                "variant_id": spec.variant_id,
                "label": spec.label,
                "milp_summary": spec.milp_summary,
                "gate_summary": spec.gate_summary,
                "source_json": str(spec.source_json),
            }
            for spec in variant_specs
        ],
        "variants": normalized_variants,
        "raw_manifests": {
            key: {
                "json_path": str(variant_specs[i].source_json),
                "adoption_tier": raw_manifests[key].get("adoption_tier"),
            }
            for i, key in enumerate(raw_manifests)
        },
        "comparison_md": str(comparison_path),
        "review_dir": str(review_dir),
        "note": "Phase 3 候補を FPA015 本番正本と横並び比較 · 本番 TOML 自動反映禁止",
    }

    json_path = output_root / DEFAULT_OUTPUT_JSON
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    artifact["json_path"] = str(json_path)

    logger.info(
        "fpa016_combo_audit_complete",
        n_variants=len(normalized_variants),
        comparison_md=str(comparison_path),
        json_path=str(json_path),
    )
    return artifact
