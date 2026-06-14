"""FPA014: PG-9 標準新設計 (trial #7) 性能監査."""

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
from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import (
    FPA009_REVIEW_ID,
    FPA012_REVIEW_ID,
    apply_postpurchase_gates_to_frames,
)
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    FPA013_REVIEW_ID,
    FPA013B_REVIEW_ID,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    FPA009_BASELINE,
    PRESET_PR_REFERENCE_BANDS,
    AdoptionTier,
    PresetGateConfig,
    PresetGatedMetrics,
    _find_trial_record,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PresetKey
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
)
from vanguard.analysis.stage1_deploy_standard_redesign_goals import (
    STANDARD_REDESIGN_ROI_MAX_PCT,
    STANDARD_REDESIGN_ROI_MIN_PCT,
    standard_redesign_roi_band_met,
)
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import (
    _IDENTITY_GATE,
    DEFAULT_COMBINED_CACHE_ROOT,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import (
    DEFAULT_REMEDIATION_CONFIG,
    collect_standard_volume_v2_purchased,
    volume_v2_knobs_from_dict,
)
from vanguard.analysis.stage1_deploy_volume_v2_gates_joint_optuna import (
    load_fixed_focus_defensive_purchased,
)

logger = structlog.get_logger()

FPA014_REVIEW_ID = "20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7"
DEFAULT_PG9_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_standard_redesign_fullwindow_hard/standard_redesign_optuna.json"
)
DEFAULT_PG9_TRIAL_NUMBER = 7
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_fpa014_pg9_standard_redesign_audit")
DEFAULT_REVIEW_ROOT = Path("docs/review")
PG9_STANDARD_CACHE_FILENAME = "standard_purchased_pg9_t7_cache.csv"
PG9_PR_TARGET_BAND = (0.10, 0.14)


def format_fpa014_audit_command(*, review_id: str = FPA014_REVIEW_ID) -> str:
    """FPA014 監査の再現コマンド正本を返す."""
    return f"uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- --review-id {review_id}"


def load_pg9_trial_bundle(
    json_path: Path,
    *,
    trial_number: int | None = None,
) -> tuple[dict[str, object], PresetGateConfig, dict[str, Any]]:
    """PG-9 Optuna JSON から MILP ノブと標準ゲートを読み込む."""
    if not json_path.is_file():
        msg = f"PG-9 Optuna JSON が無い: {json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    if trial_number is None:
        best = payload.get("best_trial")
        if isinstance(best, dict) and "number" in best:
            trial_number = int(best["number"])
        else:
            msg = f"trial_number 未指定かつ best_trial が無い: {json_path}"
            raise ValueError(msg)

    summaries = payload.get("trial_summaries")
    record: dict[str, Any] | None = None
    if isinstance(summaries, list):
        for row in summaries:
            if isinstance(row, dict) and row.get("trial") == trial_number:
                record = row
                break
    if record is None:
        record = _find_trial_record(payload, trial_number)

    knobs_raw = record.get("volume_v2_knobs")
    gate_raw = record.get("standard_gate_config")
    if not isinstance(knobs_raw, dict) or not isinstance(gate_raw, dict):
        best = payload.get("best_trial")
        if isinstance(best, dict) and int(best.get("number", -1)) == trial_number:
            knobs_raw = best.get("volume_v2_knobs")
            gate_raw = best.get("standard_gate_config")
    if not isinstance(knobs_raw, dict) or not isinstance(gate_raw, dict):
        msg = f"trial #{trial_number} に volume_v2_knobs / standard_gate_config が無い"
        raise ValueError(msg)

    meta = {
        "trial_number": trial_number,
        "source_json": str(json_path),
        "scoring_mode": payload.get("scoring_mode"),
        "max_races_per_window": payload.get("max_races_per_window"),
    }
    return cast(dict[str, object], knobs_raw), PresetGateConfig.from_dict(cast(dict[str, Any], gate_raw)), meta


def _monthly_bet_counts(purchased: pd.DataFrame) -> dict[int, int]:
    """月別購入件数を返す."""
    if purchased.empty or "race_date" not in purchased.columns:
        return {}
    months = pd.to_datetime(purchased["race_date"], errors="coerce").dt.month
    counts: dict[int, int] = {}
    for month in range(1, 13):
        counts[month] = int((months == month).sum())
    return counts


def assess_pg9_goals(
    metrics: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
) -> dict[str, Any]:
    """PG-9 固有ゴールと §0.6 ゴールの充足状況を返す."""
    std = metrics["standard"]
    std_roi = std.recovery_pct("overall")
    pr_std = std.purchase_rate
    pr_foc = metrics["focus"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate

    pg9_roi_band = std_roi is not None and standard_redesign_roi_band_met(float(std_roi))
    pg9_pr_low, pg9_pr_high = PG9_PR_TARGET_BAND
    pg9_pr_band = pg9_pr_low <= pr_std <= pg9_pr_high
    guide_std_low, guide_std_high = PRESET_PR_REFERENCE_BANDS["standard"]

    g_roi_classic = (std_roi or 0.0) >= 100.0
    g_year_std = (std.recovery_pct("year_2025") or 0.0) >= 100.0 and (std.recovery_pct("year_2026_ytd") or 0.0) >= 100.0

    g_corr = True
    for row in pairwise:
        corr = row.get("return_correlation")
        if isinstance(corr, (int, float)) and abs(float(corr)) >= 0.4:
            g_corr = False
        ov_a = row.get("overlap_pct_of_a")
        if isinstance(ov_a, (int, float)) and float(ov_a) >= 0.4:
            g_corr = False

    return {
        "pg9_roi_band_met": pg9_roi_band,
        "pg9_pr_target_band_met": pg9_pr_band,
        "pg9_pr_target_band_pct": [pg9_pr_low * 100.0, pg9_pr_high * 100.0],
        "guidebook_g_band_standard": guide_std_low <= pr_std <= guide_std_high,
        "guidebook_g_band_all": g_band_met(metrics),
        "g_roi_standard_ge_100": g_roi_classic,
        "g_year_standard": g_year_std,
        "g_pr_product_order": g_pr_product_order(pr_foc, pr_std, pr_def),
        "g_pr_relaxed_standard_above_defensive": pr_std > pr_def,
        "g_corr": g_corr,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
        "standard_roi_pct": {
            "overall": std_roi,
            "year_2025": std.recovery_pct("year_2025"),
            "year_2026_ytd": std.recovery_pct("year_2026_ytd"),
        },
    }


def assign_pg9_standard_tier(
    metrics: dict[PresetKey, PresetGatedMetrics],
    goals: dict[str, Any],
    *,
    system_tier: AdoptionTier,
) -> AdoptionTier:
    """標準 PG-9 レーン向け Tier (3 系 Tier と併記)."""
    if goals["pg9_roi_band_met"] and goals["pg9_pr_target_band_met"] and goals["g_year_standard"]:
        return "B"
    if goals["pg9_roi_band_met"] and goals["pg9_pr_target_band_met"]:
        return "C"
    if goals["pg9_roi_band_met"] and system_tier in ("B", "C"):
        return system_tier
    if goals["g_roi_standard_ge_100"] and goals["pg9_pr_target_band_met"]:
        return "C"
    return "—"


def collect_pg9_standard_purchased(
    knobs_dict: dict[str, object],
    *,
    oof_path: Path,
    params_toml: Path,
    work_root: Path,
) -> pd.DataFrame:
    """PG-9 trial の MILP ノブで標準購入行を全窓収集する."""
    volume_knobs = volume_v2_knobs_from_dict(knobs_dict)
    eval_paths, supplements, _ = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )
    return collect_standard_volume_v2_purchased(
        volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=0,
    )


def write_fpa014_comparison_md(
    *,
    review_dir: Path,
    review_id: str,
    tier_system: AdoptionTier,
    tier_pg9: AdoptionTier,
    metrics: dict[str, Any],
    goals: dict[str, Any],
    pg9_meta: dict[str, Any],
    gate_config: PresetGateConfig,
    monthly_bets: dict[int, int],
) -> Path:
    """FPA009 / FPA013 / PG-9 対照表を review 配下に書き出す."""
    path = review_dir / "fpa009_fpa013_pg9_comparison.md"
    std_row = cast(dict[str, Any], metrics.get("standard", {}))
    std_roi = std_row.get("overall_recovery_rate_pct")
    std_pr = float(std_row.get("purchase_rate", 0.0))
    roi_line = (
        f"| 全体回収率 | {FPA009_BASELINE['standard']['overall_recovery_rate_pct']:.2f}% | {float(std_roi):.2f}% |"
        if isinstance(std_roi, (int, float))
        else "| 全体回収率 | — | — |"
    )
    lines = [
        "# FPA009 ↔ FPA013 ↔ FPA014 (PG-9 標準新設計 trial #7)",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| FPA009 review | [`{FPA009_REVIEW_ID}`](../{FPA009_REVIEW_ID}/review.md) |",
        f"| FPA012 review | [`{FPA012_REVIEW_ID}`](../{FPA012_REVIEW_ID}/review.md) |",
        f"| FPA013 review | [`{FPA013_REVIEW_ID}`](../{FPA013_REVIEW_ID}/review.md) |",
        f"| FPA013b review | [`{FPA013B_REVIEW_ID}`](../{FPA013B_REVIEW_ID}/review.md) |",
        f"| FPA014 review | [`{review_id}`](./review.md) |",
        f"| PG-9 trial | **#{pg9_meta.get('trial_number')}** |",
        f"| PG-9 Optuna JSON | `{pg9_meta.get('source_json')}` |",
        "",
        "## 1. 標準プリセット (PG-9 #7)",
        "",
        "| 指標 | FPA009 | FPA014 (PG-9) |",
        "| --- | ---: | ---: |",
        f"| 購入率 | {FPA009_BASELINE['standard']['purchase_rate'] * 100:.2f}% | {std_pr * 100:.2f}% |",
        roi_line,
        "",
        "## 2. PG-9 ゴール",
        "",
        "| ゴール | 充足 | 備考 |",
        "| --- | --- | --- |",
        f"| PG-9 ROI 帯 ({STANDARD_REDESIGN_ROI_MIN_PCT:.0f}-{STANDARD_REDESIGN_ROI_MAX_PCT:.0f}%) | "
        f"{'✅' if goals['pg9_roi_band_met'] else '❌'} | 標準のみ |",
        f"| PG-9 参戦目標 ({goals['pg9_pr_target_band_pct'][0]:.0f}-"
        f"{goals['pg9_pr_target_band_pct'][1]:.0f}%) | "
        f"{'✅' if goals['pg9_pr_target_band_met'] else '❌'} | 標準のみ |",
        f"| 指南書 G-BAND (標準 14-20%) | {'✅' if goals['guidebook_g_band_standard'] else '❌'} | "
        f"3 系全体: {'✅' if goals['guidebook_g_band_all'] else '❌'} |",
        f"| G-YEAR (標準) | {'✅' if goals['g_year_standard'] else '❌'} | 2025 + 2026 YTD |",
        f"| G-PR (利益最大 > 標準 > 別券種) | {'✅' if goals['g_pr_product_order'] else '❌'} | 製品デフォルト |",
        (
            f"| G-PR 緩和 (標準 > 別券種) | "
            f"{'✅' if goals['g_pr_relaxed_standard_above_defensive'] else '❌'} | PG-9 lane |"
        ),
        f"| G-CORR | {'✅' if goals['g_corr'] else '❌'} | §11 参照 |",
        f"| **3 系 Tier** | **{tier_system}** | assign_adoption_tier |",
        f"| **PG-9 標準 Tier** | **{tier_pg9}** | 標準 pilot 候補 |",
        "",
        "## 3. 月別購入件数 (標準 · ゲート後)",
        "",
        "| 月 | 件数 |",
        "| --- | ---: |",
    ]
    for month in range(1, 13):
        lines.append(f"| {month} 月 | {monthly_bets.get(month, 0)} |")
    lines.extend(
        [
            "",
            "## 4. 標準ゲート設定",
            "",
            "```json",
            json.dumps(gate_config.to_dict(), ensure_ascii=False, indent=2),
            "```",
            "",
            "## 5. 再現",
            "",
            "```bash",
            format_fpa014_audit_command(review_id=review_id),
            "```",
            "",
            "**本番 TOML 自動反映**: 禁止",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def append_fpa014_tier_section(
    review_path: Path,
    *,
    tier_system: AdoptionTier,
    tier_pg9: AdoptionTier,
    goals: dict[str, Any],
    pg9_meta: dict[str, Any],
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
        "## 18.4 FPA014 PG-9 標準新設計 · Tier 判定",
        "",
        f"- **PG-9 trial**: **#{pg9_meta.get('trial_number')}** — hard scoring · 全窓 4961",
        f"- **3 系 Tier**: **{tier_system}** · **PG-9 標準 Tier**: **{tier_pg9}** — "
        f"[`{comparison_path.name}`](./{comparison_path.name})",
        f"- **PG-9 ROI 帯**: {'充足' if goals['pg9_roi_band_met'] else '未達'} · "
        f"**PG-9 参戦帯**: {'充足' if goals['pg9_pr_target_band_met'] else '未達'} · "
        f"**G-YEAR (標準)**: {'充足' if goals['g_year_standard'] else '未達'}",
        "- **本番 TOML 自動反映**: 禁止 — shadow / pilot 監査のみ",
        "",
    ]
    review_path.write_text(text.rstrip() + "\n".join(appendix), encoding="utf-8")


def run_fpa014_pg9_standard_redesign_audit(
    *,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    pg9_trial_number: int = DEFAULT_PG9_TRIAL_NUMBER,
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    review_id: str = FPA014_REVIEW_ID,
    skip_milp_recollect: bool = True,
    skip_audit_export: bool = False,
) -> dict[str, Any]:
    """FPA014: PG-9 trial #7 標準新設計の 3 系性能監査を実行する."""
    knobs_dict, standard_gate, pg9_meta = load_pg9_trial_bundle(
        pg9_optuna_json,
        trial_number=pg9_trial_number,
    )
    pg9_meta["trial_number"] = pg9_trial_number

    focus_raw, defensive_raw, fixed_source = load_fixed_focus_defensive_purchased(combined_cache_root)
    cache_root = output_root / "pg9_purchased_cache"
    standard_cache = cache_root / PG9_STANDARD_CACHE_FILENAME

    if skip_milp_recollect and standard_cache.is_file():
        logger.info("fpa014_standard_cache_hit", path=str(standard_cache))
        standard_raw = pd.read_csv(standard_cache)
    else:
        logger.info("fpa014_standard_milp_recollect_start", trial=pg9_trial_number)
        work_root = output_root / "_work_fpa014"
        standard_raw = collect_pg9_standard_purchased(
            knobs_dict,
            oof_path=oof_path,
            params_toml=params_toml,
            work_root=work_root,
        )
        cache_root.mkdir(parents=True, exist_ok=True)
        standard_raw.to_csv(standard_cache, index=False)

    purchased_by_key: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_raw,
        "focus": focus_raw.copy(),
        "defensive": defensive_raw.copy(),
    }

    gate_configs: dict[PresetKey, PresetGateConfig] = {
        "standard": standard_gate,
        "focus": _IDENTITY_GATE,
        "defensive": _IDENTITY_GATE,
    }

    scoring_baseline = compute_no_gate_baseline_from_cache(purchased_by_key)
    metrics_by_preset, pairwise, score, tier_system = evaluate_trial_gate_bundle(
        purchased_by_key,
        gate_configs,
        objective_mode="v3_g_band",
        scoring_baseline=scoring_baseline,
    )
    metrics_dict = _metrics_to_dict(metrics_by_preset)
    goals = assess_pg9_goals(metrics_by_preset, pairwise)
    tier_pg9 = assign_pg9_standard_tier(metrics_by_preset, goals, system_tier=tier_system)
    gated_frames = apply_postpurchase_gates_to_frames(purchased_by_key, gate_configs)
    monthly_bets = _monthly_bet_counts(gated_frames["standard"])

    output_root.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": review_id,
        "method": "fpa014_pg9_standard_redesign_performance_audit",
        "pg9_meta": pg9_meta,
        "pg9_volume_v2_knobs": knobs_dict,
        "standard_gate_config": standard_gate.to_dict(),
        "fixed_focus_defensive_source": fixed_source,
        "combined_cache_root": str(combined_cache_root),
        "adoption_tier_system": tier_system,
        "adoption_tier_pg9_standard": tier_pg9,
        "objective_score": score,
        "goal_assessment": goals,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "monthly_bet_counts_standard_gated": monthly_bets,
        "milp_recollected": not (skip_milp_recollect and standard_cache.is_file()),
        "oof_path": str(oof_path),
        "production_toml_auto_apply": False,
    }

    review_dir = review_output_root / review_id
    if skip_audit_export:
        json_path = output_root / "fpa014_pg9_standard_redesign_audit.json"
        json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["json_path"] = str(json_path)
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
    command = format_fpa014_audit_command(review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg, purchased_frames=gated_frames)
    enriched_artifact: dict[str, Any] = dict(artifact)
    enriched_artifact["fpa014"] = {
        "adoption_tier_system": tier_system,
        "adoption_tier_pg9_standard": tier_pg9,
        "goal_assessment": goals,
        "pg9_meta": pg9_meta,
        "standard_gate_config": standard_gate.to_dict(),
        "pairwise_stats": pairwise,
        "monthly_bet_counts_standard_gated": monthly_bets,
    }
    export_performance_audit_package(
        artifact=cast(Any, enriched_artifact),
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )

    comparison_path = write_fpa014_comparison_md(
        review_dir=review_dir,
        review_id=review_id,
        tier_system=tier_system,
        tier_pg9=tier_pg9,
        metrics=metrics_dict,
        goals=goals,
        pg9_meta=pg9_meta,
        gate_config=standard_gate,
        monthly_bets=monthly_bets,
    )
    append_fpa014_tier_section(
        review_dir / "review.md",
        tier_system=tier_system,
        tier_pg9=tier_pg9,
        goals=goals,
        pg9_meta=pg9_meta,
        comparison_path=comparison_path,
    )

    json_path = output_root / "fpa014_pg9_standard_redesign_audit.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["json_path"] = str(json_path)
    manifest["review_dir"] = str(review_dir)
    manifest["comparison_md"] = str(comparison_path)
    logger.info(
        "fpa014_audit_complete",
        review_dir=str(review_dir),
        tier_system=tier_system,
        tier_pg9=tier_pg9,
        pg9_roi_band=goals["pg9_roi_band_met"],
    )
    return manifest
