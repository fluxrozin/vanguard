"""PG-4: FPA012 3 系購入後ゲート性能監査."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    build_performance_audit_artifact,
    export_performance_audit_package,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    FPA009_BASELINE,
    PRESET_LABELS,
    AdoptionTier,
    PresetGateConfig,
    _metrics_to_dict,
    apply_preset_postpurchase_gate,
    evaluate_trial_gate_bundle,
    load_pg3_trial_gate_bundle,
    load_triple_preset_purchased_cache,
)
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    DEFAULT_OOF_PATH,
    DEFAULT_REMEDIATION_CONFIG,
    PresetKey,
    write_triple_preset_purchased_cache,
)
from vanguard.analysis.stage1_deploy_triple_preset_purchased_cache import (
    DEFAULT_OUTPUT_ROOT as DEFAULT_CACHE_ROOT,
)

logger = structlog.get_logger()

FPA012_REVIEW_ID = "20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates"
FPA009_REVIEW_ID = "20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026"
DEFAULT_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_postpurchase_gate_optuna/stage1_deploy_postpurchase_gate_optuna.json"
)
DEFAULT_TRIAL_NUMBER = 200
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_fpa012_postpurchase_gates_audit")
DEFAULT_REVIEW_ROOT = Path("docs/review")


def format_fpa012_audit_command(*, review_id: str = FPA012_REVIEW_ID) -> str:
    """FPA012 監査の再現コマンド正本を返す."""
    return f"uv run task analysis:fpa012-deploy-postpurchase-gates-audit -- --review-id {review_id}"


def apply_postpurchase_gates_to_frames(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    gate_configs: dict[PresetKey, PresetGateConfig],
) -> dict[str, pd.DataFrame]:
    """3 系購入行に PG-3 購入後ゲートを適用する."""
    return {
        key: apply_preset_postpurchase_gate(purchased_by_key[key], gate_configs[key])
        for key in ("standard", "focus", "defensive")
    }


def _load_or_refresh_baseline_purchased(
    *,
    cache_root: Path,
    oof_path: Path,
    remediation_config_path: Path,
    params_toml: Path,
    skip_milp_replay: bool,
) -> dict[PresetKey, pd.DataFrame]:
    """FPA009 パスで 3 系購入 CSV を読み込むか MILP 再収集する."""
    if not skip_milp_replay:
        logger.info("fpa012_milp_recollect_start", cache_root=str(cache_root))
        write_triple_preset_purchased_cache(
            oof_path=oof_path,
            remediation_config_path=remediation_config_path,
            params_toml=params_toml,
            output_root=cache_root,
        )
    cache_paths: dict[PresetKey, Path] = {
        "standard": cache_root / "standard_purchased_v3_cache.csv",
        "focus": cache_root / "focus_purchased_v3_cache.csv",
        "defensive": cache_root / "defensive_purchased_v3_cache.csv",
    }
    return load_triple_preset_purchased_cache(cache_paths)


def _goal_assessment(
    metrics: dict[str, Any],
    pairwise: list[dict[str, Any]],
) -> dict[str, Any]:
    """G-ROI / G-PR / G-CORR / G-YEAR の充足状況を返す."""
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")

    def _roi(key: PresetKey, slice_id: str) -> float | None:
        row = metrics.get(key)
        if not isinstance(row, dict):
            return None
        if slice_id == "overall":
            val = row.get("overall_recovery_rate_pct")
        elif slice_id == "year_2025":
            val = row.get("year_2025_recovery_rate_pct")
        else:
            val = row.get("year_2026_ytd_recovery_rate_pct")
        return float(val) if isinstance(val, (int, float)) else None

    g_roi = all((_roi(k, "overall") or 0.0) >= 100.0 for k in keys)
    g_year = all((_roi(k, "year_2025") or 0.0) >= 100.0 and (_roi(k, "year_2026_ytd") or 0.0) >= 100.0 for k in keys)
    pr_std = float(cast(dict[str, Any], metrics.get("standard", {})).get("purchase_rate", 0.0))
    pr_foc = float(cast(dict[str, Any], metrics.get("focus", {})).get("purchase_rate", 0.0))
    pr_def = float(cast(dict[str, Any], metrics.get("defensive", {})).get("purchase_rate", 0.0))
    g_pr = pr_std > pr_foc > pr_def

    g_corr = True
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= 0.4:
            g_corr = False
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= 0.4:
            g_corr = False

    return {
        "g_roi": g_roi,
        "g_year": g_year,
        "g_pr": g_pr,
        "g_corr": g_corr,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
    }


def write_fpa009_fpa012_comparison_md(
    *,
    review_dir: Path,
    tier: AdoptionTier,
    metrics: dict[str, Any],
    goals: dict[str, Any],
    gate_configs: dict[PresetKey, PresetGateConfig],
    trial_meta: dict[str, Any],
) -> Path:
    """FPA009 対照表を review 配下に書き出す."""
    path = review_dir / "fpa009_fpa012_comparison.md"
    lines = [
        "# FPA009 ↔ FPA012 対照 (購入後ゲート #200)",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| FPA009 review | [`{FPA009_REVIEW_ID}`](../{FPA009_REVIEW_ID}/review.md) |",
        f"| FPA012 review | [`{FPA012_REVIEW_ID}`](./review.md) |",
        f"| PG-3 trial | **#{trial_meta.get('number')}** (Tier **{tier}**) |",
        "| MILP | FPA009 同一 (v3 OOF · v4 是正 · ticket_gates=null) |",
        "| ゲート | **購入後のみ** — PG-3 best #200 |",
        "",
        "## 1. 全体回収率 · 購入率",
        "",
        "| プリセット | FPA009 回収率 | FPA012 回収率 | Δ pt | FPA009 購入率 | FPA012 購入率 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key in ("standard", "focus", "defensive"):
        label = PRESET_LABELS[key]
        base = FPA009_BASELINE[key]
        row = cast(dict[str, Any], metrics.get(key, {}))
        fpa012_roi = row.get("overall_recovery_rate_pct")
        fpa009_roi = base["overall_recovery_rate_pct"]
        delta = float(fpa012_roi) - float(fpa009_roi) if isinstance(fpa012_roi, (int, float)) else None
        delta_text = f"{delta:+.2f}" if delta is not None else "—"
        lines.append(
            f"| {label} | {fpa009_roi:.2f}% | "
            f"{fpa012_roi:.2f}% | {delta_text} | "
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
            f"| G-PR (標準 > 集中 > 守備) | {'✅' if goals['g_pr'] else '❌'} | "
            f"pr_std={goals['purchase_rates']['standard'] * 100:.2f}% · "
            f"pr_foc={goals['purchase_rates']['focus'] * 100:.2f}% · "
            f"pr_def={goals['purchase_rates']['defensive'] * 100:.2f}% |",
            f"| G-CORR (|相関| < 0.4) | {'✅' if goals['g_corr'] else '❌'} | §11 参照 |",
            f"| **Tier 判定** | **{tier}** | PG-3 Optuna と同一ロジック |",
            "",
            "## 3. ゲート設定 (#200)",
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
            "## 4. 再現",
            "",
            "```bash",
            format_fpa012_audit_command(),
            "```",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def append_fpa012_tier_section(
    review_path: Path,
    *,
    tier: AdoptionTier,
    goals: dict[str, Any],
    trial_meta: dict[str, Any],
    comparison_path: Path,
) -> None:
    """review.md 末尾に Tier 判定節を追記する."""
    if not review_path.is_file():
        return
    text = review_path.read_text(encoding="utf-8")
    appendix = [
        "",
        "---",
        "",
        "## 18.2 FPA012 購入後ゲート · Tier 判定 (PG-4)",
        "",
        f"- **PG-3 trial**: #{trial_meta.get('number')} · Optuna score **{trial_meta.get('score')}**",
        f"- **Tier 判定**: **{tier}** — [`fpa009_fpa012_comparison.md`](./{comparison_path.name})",
        f"- **G-ROI**: {'充足' if goals['g_roi'] else '未達'} · "
        f"**G-YEAR**: {'充足' if goals['g_year'] else '未達'} · "
        f"**G-PR**: {'充足' if goals['g_pr'] else '未達'} · "
        f"**G-CORR**: {'充足' if goals['g_corr'] else '未達'}",
        "- **MILP 前 ticket_gates**: null (FPA010 教訓どおり禁止)",
        "- **本番 TOML 自動反映**: 禁止 — Tier B は部分プリセット採用検討のみ",
        "",
    ]
    review_path.write_text(text.rstrip() + "\n".join(appendix), encoding="utf-8")


def run_fpa012_postpurchase_gates_audit(
    *,
    optuna_json_path: Path = DEFAULT_OPTUNA_JSON,
    trial_number: int = DEFAULT_TRIAL_NUMBER,
    oof_path: Path = DEFAULT_OOF_PATH,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    cache_root: Path = DEFAULT_CACHE_ROOT,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    review_id: str = FPA012_REVIEW_ID,
    skip_milp_replay: bool = True,
    skip_audit_export: bool = False,
) -> dict[str, Any]:
    """FPA012: PG-3 購入後ゲート適用の 3 系性能監査を実行する."""
    gate_configs, trial_meta = load_pg3_trial_gate_bundle(optuna_json_path, trial_number=trial_number)
    purchased_by_key = _load_or_refresh_baseline_purchased(
        cache_root=cache_root,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        params_toml=params_toml,
        skip_milp_replay=skip_milp_replay,
    )
    metrics_by_preset, pairwise, score, tier = evaluate_trial_gate_bundle(purchased_by_key, gate_configs)
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    goals = _goal_assessment(metrics_dict, pairwise)
    gated_frames = apply_postpurchase_gates_to_frames(purchased_by_key, gate_configs)

    output_root.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": review_id,
        "method": "fpa012_postpurchase_gates_performance_audit",
        "pg3_optuna_json": str(optuna_json_path),
        "pg3_trial_number": trial_number,
        "pg3_trial_score": score,
        "adoption_tier": tier,
        "goal_assessment": goals,
        "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "fpa009_baseline": FPA009_BASELINE,
        "milp_replayed": not skip_milp_replay,
        "cache_root": str(cache_root),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
    }

    review_dir = review_output_root / review_id
    if skip_audit_export:
        json_path = output_root / "fpa012_postpurchase_gates_audit.json"
        json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["json_path"] = str(json_path)
        logger.info("fpa012_audit_manifest_only", json_path=str(json_path))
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
    command = format_fpa012_audit_command(review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg, purchased_frames=gated_frames)
    enriched_artifact: dict[str, Any] = dict(artifact)
    enriched_artifact["fpa012"] = {
        "pg3_trial_number": trial_number,
        "adoption_tier": tier,
        "goal_assessment": goals,
        "gate_configs": manifest["gate_configs"],
        "pairwise_stats": pairwise,
        "pg3_optuna_json": str(optuna_json_path),
    }
    export_performance_audit_package(
        artifact=cast(Any, enriched_artifact),
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )

    comparison_path = write_fpa009_fpa012_comparison_md(
        review_dir=review_dir,
        tier=tier,
        metrics=metrics_dict,
        goals=goals,
        gate_configs=gate_configs,
        trial_meta=trial_meta,
    )
    append_fpa012_tier_section(
        review_dir / "review.md",
        tier=tier,
        goals=goals,
        trial_meta=trial_meta,
        comparison_path=comparison_path,
    )

    json_path = output_root / "fpa012_postpurchase_gates_audit.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["json_path"] = str(json_path)
    manifest["review_dir"] = str(review_dir)
    manifest["comparison_md"] = str(comparison_path)
    logger.info("fpa012_audit_complete", review_dir=str(review_dir), tier=tier)
    return manifest
