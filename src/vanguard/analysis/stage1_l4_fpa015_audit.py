"""PG-L4-5: FPA015+ L4 MILP + PG-L4-4 ゲート 3 系性能監査."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    build_performance_audit_artifact,
    export_performance_audit_package,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import (
    FPA009_REVIEW_ID,
    FPA012_REVIEW_ID,
    apply_postpurchase_gates_to_frames,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    FPA013_REVIEW_ID,
    FPA013B_REVIEW_ID,
    _goal_assessment,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    FPA009_BASELINE,
    PRESET_LABELS,
    AdoptionTier,
    ObjectiveMode,
    PresetGateConfig,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import DEFAULT_REMEDIATION_CONFIG
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_L4_FOCUS_TRIAL_NUMBER,
    DEFAULT_L4_STANDARD_TRIAL_NUMBER,
    load_l4_milp_purchased_cache,
)
from vanguard.analysis.stage1_l4_milp_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_CACHE_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_L4_GATE_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_l4_postpurchase_gate_optuna import (
    load_l4_postpurchase_best_gate_bundle,
)

logger = structlog.get_logger()

FPA015_REVIEW_ID = "20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates"
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_fpa015_audit")
DEFAULT_REVIEW_ROOT = Path("docs/review")


def format_fpa015_audit_command(*, review_id: str = FPA015_REVIEW_ID) -> str:
    """FPA015 監査の再現コマンド正本を返す."""
    return f"uv run task analysis:stage1-l4-fpa015-audit -- --review-id {review_id}"


def write_fpa015_comparison_md(
    *,
    review_dir: Path,
    review_id: str,
    tier: AdoptionTier,
    metrics: dict[str, Any],
    goals: dict[str, Any],
    milp_meta: dict[str, Any],
    gate_meta: dict[str, Any],
    gate_configs: dict[PresetKey, PresetGateConfig],
    single_preset_tiers: dict[str, Any],
) -> Path:
    """FPA009 / FPA012 / FPA013 対照 + L4 Tier 表を review 配下に書き出す."""
    path = review_dir / "fpa009_fpa012_fpa013_fpa015_comparison.md"
    ref_trials = milp_meta.get("reference_trials", {})
    trial_numbers = gate_meta.get("trial_numbers", {})
    std_trial = ref_trials.get("standard", {}).get("trial_number", DEFAULT_L4_STANDARD_TRIAL_NUMBER)
    foc_trial = ref_trials.get("focus", {}).get("trial_number", DEFAULT_L4_FOCUS_TRIAL_NUMBER)
    def_trial = ref_trials.get("defensive", {}).get("trial_number", 17)
    lines = [
        "# FPA009 ↔ FPA012 ↔ FPA013 ↔ FPA015 (L4 Phase 2 MILP + 系別ゲート)",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| FPA009 review | [`{FPA009_REVIEW_ID}`](../{FPA009_REVIEW_ID}/review.md) |",
        f"| FPA012 review | [`{FPA012_REVIEW_ID}`](../{FPA012_REVIEW_ID}/review.md) |",
        f"| FPA013 review | [`{FPA013_REVIEW_ID}`](../{FPA013_REVIEW_ID}/review.md) |",
        f"| FPA013b review | [`{FPA013B_REVIEW_ID}`](../{FPA013B_REVIEW_ID}/review.md) |",
        f"| FPA015 review | [`{review_id}`](./review.md) |",
        f"| MILP 標準 | PG-L4-1 **#{std_trial}** |",
        f"| MILP 利益最大 | PG-L4-2 **#{foc_trial}** |",
        f"| MILP 別券種 | PG-7 **#{def_trial}** |",
        f"| ゲート 標準 | PG-L4-4 **#{trial_numbers.get('standard')}** |",
        f"| ゲート 利益最大 | PG-L4-4 **#{trial_numbers.get('focus')}** |",
        f"| ゲート 別券種 | PG-L4-4 **#{trial_numbers.get('defensive')}** |",
        "",
        "## 1. 全体回収率 · 購入率",
        "",
        "| プリセット | FPA009 回収率 | FPA015 回収率 | Δ pt | FPA009 購入率 | FPA015 購入率 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in ("standard", "focus", "defensive"):
        label = PRESET_LABELS[key]
        base = FPA009_BASELINE[key]
        row = cast(dict[str, Any], metrics.get(key, {}))
        fpa015_roi = row.get("overall_recovery_rate_pct")
        fpa009_roi = base["overall_recovery_rate_pct"]
        delta = float(fpa015_roi) - float(fpa009_roi) if isinstance(fpa015_roi, (int, float)) else None
        delta_text = f"{delta:+.2f}" if delta is not None else "—"
        lines.append(
            f"| {label} | {fpa009_roi:.2f}% | "
            f"{fpa015_roi:.2f}% | {delta_text} | "
            f"{base['purchase_rate'] * 100:.2f}% | "
            f"{float(row.get('purchase_rate', 0.0)) * 100:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## 2. 採用ゴール充足 (§0.6)",
            "",
            "| ゴール | 充足 | 備考 |",
            "| --- | --- | --- |",
            f"| G-ROI (3 系 ≥100%) | {'✅' if goals['g_roi'] else '❌'} | 全体 4961 レース |",
            f"| G-YEAR (2025 + 2026 YTD) | {'✅' if goals['g_year'] else '❌'} | 年次スライス |",
            f"| G-PR (利益最大 > 標準 > 別券種) | {'✅' if goals['g_pr_product_order'] else '❌'} | "
            f"pr_foc={goals['purchase_rates']['focus'] * 100:.2f}% · "
            f"pr_std={goals['purchase_rates']['standard'] * 100:.2f}% · "
            f"pr_def={goals['purchase_rates']['defensive'] * 100:.2f}% |",
            f"| G-BAND (指南書帯) | {'✅' if goals['g_band_met'] else '❌'} | v3_g_band baseline |",
            f"| G-CORR (相関の絶対値 < 0.4) | {'✅' if goals['g_corr'] else '❌'} | §11 参照 |",
            f"| **3 系組み合わせ Tier** | **{tier}** | assign_adoption_tier · v3_g_band |",
            "",
            "## 3. PG-L4-4 系別 Tier (参考)",
            "",
            "| 系 | 単系 study best Tier | trial |",
            "| --- | --- | ---: |",
            f"| 標準 | **{single_preset_tiers.get('standard', '—')}** | #{trial_numbers.get('standard')} |",
            f"| 利益最大 | **{single_preset_tiers.get('focus', '—')}** | #{trial_numbers.get('focus')} |",
            f"| 別券種 | **{single_preset_tiers.get('defensive', '—')}** | #{trial_numbers.get('defensive')} |",
            "",
            "## 4. ゲート設定",
            "",
        ]
    )
    for key in ("standard", "focus", "defensive"):
        lines.append(f"### {PRESET_LABELS[key]} (`{key}`)")
        lines.append("")
        lines.append("```json")
        lines.append(json.dumps(gate_configs[key].to_dict(), ensure_ascii=False, indent=2))
        lines.append("```")
        lines.append("")

    lines.extend(
        [
            "## 5. 再現",
            "",
            "```bash",
            format_fpa015_audit_command(review_id=review_id),
            "```",
            "",
            "**本番 TOML 自動反映**: 禁止",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def append_fpa015_tier_section(
    review_path: Path,
    *,
    tier: AdoptionTier,
    goals: dict[str, Any],
    gate_meta: dict[str, Any],
    comparison_path: Path,
) -> None:
    """review.md 末尾に Tier 判定節を追記する."""
    if not review_path.is_file():
        return
    text = review_path.read_text(encoding="utf-8")
    trials = gate_meta.get("trial_numbers", {})
    appendix = [
        "",
        "---",
        "",
        "## 18.4 FPA015 L4 Phase 2 · Tier 判定 (PG-L4-5)",
        "",
        "- **MILP**: PG-L4-1 #56 · PG-L4-2 #16 · PG-7 #17",
        f"- **ゲート**: PG-L4-4 系別 best — 標準 #{trials.get('standard')} · "
        f"利益最大 #{trials.get('focus')} · 別券種 #{trials.get('defensive')}",
        f"- **3 系組み合わせ Tier**: **{tier}** — [`{comparison_path.name}`](./{comparison_path.name})",
        f"- **G-ROI**: {'充足' if goals['g_roi'] else '未達'} · "
        f"**G-YEAR**: {'充足' if goals['g_year'] else '未達'} · "
        f"**G-PR**: {'充足' if goals['g_pr_product_order'] else '未達'} · "
        f"**G-BAND**: {'充足' if goals['g_band_met'] else '未達'} · "
        f"**G-CORR**: {'充足' if goals['g_corr'] else '未達'}",
        "- **本番 TOML 自動反映**: 禁止",
        "",
    ]
    review_path.write_text(text.rstrip() + "\n".join(appendix), encoding="utf-8")


def run_l4_fpa015_audit(
    *,
    l4_cache_root: Path = DEFAULT_L4_CACHE_ROOT,
    l4_gate_output_root: Path = DEFAULT_L4_GATE_OUTPUT_ROOT,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    review_id: str = FPA015_REVIEW_ID,
    skip_audit_export: bool = False,
    objective_mode: ObjectiveMode = "v3_g_band",
) -> dict[str, Any]:
    """FPA015+: L4 MILP キャッシュ + PG-L4-4 ゲートの 3 系性能監査を実行する."""
    gate_configs, gate_meta = load_l4_postpurchase_best_gate_bundle(l4_gate_output_root)
    purchased_by_key = load_l4_milp_purchased_cache(l4_cache_root)

    milp_meta_path = l4_cache_root / "l4_milp_purchased_cache_meta.json"
    milp_meta: dict[str, Any] = {}
    if milp_meta_path.is_file():
        milp_meta = cast(dict[str, Any], json.loads(milp_meta_path.read_text(encoding="utf-8")))

    scoring_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode=objective_mode,
        scoring_baseline=scoring_baseline,
    )
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    goals = _goal_assessment(metrics_by_preset, pairwise)
    gated_frames = apply_postpurchase_gates_to_frames(purchased_by_key, gate_configs)

    output_root.mkdir(parents=True, exist_ok=True)
    single_preset_tiers = cast(dict[str, Any], gate_meta.get("single_preset_tiers", {}))
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": review_id,
        "lane_id": "PG-L4-5",
        "method": "fpa015_l4_milp_postpurchase_gates_audit",
        "milp_cache_root": str(l4_cache_root),
        "milp_reference": milp_meta.get("reference_trials", {}),
        "gate_bundle_meta": gate_meta,
        "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
        "objective_mode": objective_mode,
        "adoption_tier": tier,
        "objective_score": score,
        "goal_assessment": goals,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "scoring_baseline": scoring_baseline,
        "single_preset_tiers": single_preset_tiers,
        "fpa009_baseline": FPA009_BASELINE,
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
    }

    review_dir = review_output_root / review_id
    if skip_audit_export:
        json_path = output_root / "fpa015_l4_milp_gates_audit.json"
        json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
        manifest["json_path"] = str(json_path)
        logger.info("fpa015_audit_manifest_only", json_path=str(json_path), tier=tier)
        return manifest

    audit_cfg = PerformanceAuditConfig(
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        params_toml=params_toml,
        oof_path=oof_path,
        normalize_budget_jpy=3000,
        lineup_mode="u4_production",
        remediation_config_path=remediation_config_path,
    )
    command = format_fpa015_audit_command(review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg, purchased_frames=gated_frames)
    enriched_artifact: dict[str, Any] = dict(artifact)
    enriched_artifact["fpa015"] = {
        "adoption_tier": tier,
        "goal_assessment": goals,
        "gate_configs": manifest["gate_configs"],
        "pairwise_stats": pairwise,
        "milp_reference": manifest["milp_reference"],
        "gate_bundle_meta": gate_meta,
        "single_preset_tiers": single_preset_tiers,
    }
    export_performance_audit_package(
        artifact=cast(Any, enriched_artifact),
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )

    comparison_path = write_fpa015_comparison_md(
        review_dir=review_dir,
        review_id=review_id,
        tier=tier,
        metrics=metrics_dict,
        goals=goals,
        milp_meta=milp_meta,
        gate_meta=gate_meta,
        gate_configs=gate_configs,
        single_preset_tiers=single_preset_tiers,
    )
    append_fpa015_tier_section(
        review_dir / "review.md",
        tier=tier,
        goals=goals,
        gate_meta=gate_meta,
        comparison_path=comparison_path,
    )

    json_path = output_root / "fpa015_l4_milp_gates_audit.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    manifest["json_path"] = str(json_path)
    manifest["review_dir"] = str(review_dir)
    manifest["comparison_md"] = str(comparison_path)
    logger.info("fpa015_audit_complete", review_dir=str(review_dir), tier=tier)
    return manifest
