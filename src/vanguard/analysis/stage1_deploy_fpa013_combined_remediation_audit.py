"""FPA013: PG-7 + volume_v2 + ゲート組み合わせ性能監査."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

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
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DECOUPLE_CACHE_FILENAMES,
    DEFAULT_FOCUS_CONFIG,
    DEFAULT_REMEDIATION_CONFIG,
    load_defensive_decouple_best_knobs,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_OPTUNA_JSON as DEFAULT_PG7_OPTUNA_JSON,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_full_window_eval import (
    DEFAULT_TRIAL_NUMBER as DEFAULT_PG7_TRIAL_NUMBER,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    DEFAULT_OUTPUT_ROOT as PG7_OUTPUT_ROOT,
)
from vanguard.analysis.stage1_deploy_defensive_decouple_optuna import (
    collect_defensive_decouple_purchased,
)
from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import (
    FPA009_REVIEW_ID,
    FPA012_REVIEW_ID,
    apply_postpurchase_gates_to_frames,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import (
    DEFAULT_OUTPUT_JSON as PG7_GATE_RECOVERY_JSON,
)
from vanguard.analysis.stage1_deploy_pg7_defensive_gate_recovery import (
    load_defensive_gate_recovery_best,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    FPA009_BASELINE,
    PRESET_LABELS,
    AdoptionTier,
    ObjectiveMode,
    PresetGateConfig,
    PresetGatedMetrics,
    _find_trial_record,
    _metrics_to_dict,
    compute_no_gate_baseline_from_cache,
    evaluate_trial_gate_bundle,
    g_band_met,
    g_pr_product_order,
    gate_config_from_trial_params,
    load_pg3_trial_gate_bundle,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
    PresetKey,
    collect_focus_purchased_with_throttle_knobs,
    focus_throttle_knobs_from_remediation_config,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    _prepare_audit_eval_paths,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_full_window_eval import (
    DEFAULT_VOLUME_V2_OPTUNA_JSON,
    DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    VOLUME_V2_CACHE_FILENAMES,
    load_volume_v2_best_knobs,
)
from vanguard.analysis.stage1_deploy_standard_volume_v2_optuna import collect_standard_volume_v2_purchased

logger = structlog.get_logger()

FPA013_REVIEW_ID = "20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation"
FPA013B_REVIEW_ID = "20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates"
GateSource = Literal["pg3_volume_v2", "joint_v2_gates"]
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_fpa013_combined_remediation_audit")
DEFAULT_JOINT_GATES_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_gates_joint_optuna.json"
)
DEFAULT_JOINT_GATES_TRIAL_NUMBER = 24
DEFAULT_REVIEW_ROOT = Path("docs/review")
DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_postpurchase_gate_optuna/"
    "stage1_deploy_postpurchase_gate_optuna_v3_gband_volume_v2.json"
)
DEFAULT_PG3_GATE_TRIAL_NUMBER = 89
DEFAULT_PG7_GATE_RECOVERY_JSON = PG7_OUTPUT_ROOT / PG7_GATE_RECOVERY_JSON

COMBINED_CACHE_FILENAMES: dict[PresetKey, str] = {
    "standard": "standard_purchased_combined_remediation_cache.csv",
    "focus": "focus_purchased_combined_remediation_cache.csv",
    "defensive": "defensive_purchased_combined_remediation_cache.csv",
}

DEFAULT_VOLUME_V2_CACHE_ROOT = Path("artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_purchased_cache")
DEFAULT_PG7_CACHE_ROOT = PG7_OUTPUT_ROOT / "defensive_decouple_purchased_cache"


def format_fpa013_audit_command(*, review_id: str = FPA013_REVIEW_ID) -> str:
    """FPA013 監査の再現コマンド正本を返す."""
    return f"uv run task analysis:fpa013-deploy-combined-remediation-audit -- --review-id {review_id}"


def collect_combined_remediation_purchased(
    *,
    volume_v2_optuna_json: Path = DEFAULT_VOLUME_V2_OPTUNA_JSON,
    volume_v2_trial_number: int = DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    work_root: Path,
    max_races_per_window: int = 0,
) -> dict[PresetKey, pd.DataFrame]:
    """volume_v2 標準 + PG-7 守備 + Stage1 固定集中で全窓購入行を 1 MILP パスで収集する."""
    volume_knobs, _ = load_volume_v2_best_knobs(volume_v2_optuna_json, trial_number=volume_v2_trial_number)
    pg7_knobs, _ = load_defensive_decouple_best_knobs(pg7_optuna_json, trial_number=pg7_trial_number)

    base_remediation = (
        load_deploy_remediation_config(remediation_config_path) if remediation_config_path.is_file() else None
    )
    focus_spec = (
        base_remediation.focus.focus_spec
        if base_remediation is not None and base_remediation.focus is not None
        else None
    )
    fixed_focus = focus_throttle_knobs_from_remediation_config(fixed_focus_config_path)

    eval_paths, supplements, oof_grouped = _prepare_audit_eval_paths(
        oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
        tmp_root=work_root,
    )

    standard = collect_standard_volume_v2_purchased(
        volume_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    defensive = collect_defensive_decouple_purchased(
        pg7_knobs,
        eval_paths=eval_paths,
        supplements=supplements,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    focus = collect_focus_purchased_with_throttle_knobs(
        fixed_focus,
        eval_paths=eval_paths,
        supplements=supplements,
        oof_grouped=oof_grouped,
        focus_spec=focus_spec,
        params_toml=params_toml,
        max_races_per_window=max_races_per_window,
    )
    return {"standard": standard, "focus": focus, "defensive": defensive}


def write_combined_remediation_purchased_cache(
    purchased_by_key: dict[PresetKey, pd.DataFrame],
    output_root: Path,
) -> dict[PresetKey, str]:
    """FPA013 全窓購入 CSV を output_root に書き出す."""
    output_root.mkdir(parents=True, exist_ok=True)
    paths: dict[PresetKey, str] = {}
    for key, frame in purchased_by_key.items():
        cache_path = output_root / COMBINED_CACHE_FILENAMES[key]
        frame.to_csv(cache_path, index=False)
        paths[key] = str(cache_path)
        logger.info("combined_remediation_cache_written", preset_key=key, n_bets=len(frame), path=str(cache_path))
    return paths


def resolve_combined_cache_paths(cache_root: Path) -> dict[PresetKey, Path]:
    """FPA013 購入 CSV パスを解決する."""
    return {key: cache_root / COMBINED_CACHE_FILENAMES[key] for key in COMBINED_CACHE_FILENAMES}


def load_combined_remediation_purchased_cache(cache_root: Path) -> dict[PresetKey, pd.DataFrame]:
    """FPA013 購入 CSV を読み込む."""
    paths = resolve_combined_cache_paths(cache_root)
    loaded: dict[PresetKey, pd.DataFrame] = {}
    for key, path in paths.items():
        if not path.is_file():
            msg = f"FPA013 キャッシュが無い: {path}"
            raise FileNotFoundError(msg)
        loaded[key] = pd.read_csv(path)
    return loaded


def assemble_combined_from_component_caches(
    *,
    volume_v2_cache_root: Path = DEFAULT_VOLUME_V2_CACHE_ROOT,
    pg7_cache_root: Path = DEFAULT_PG7_CACHE_ROOT,
) -> dict[PresetKey, pd.DataFrame] | None:
    """volume_v2 標準+集中 + PG-7 守備の既存 CSV を合成する (相関用の暫定読み込み)."""
    std_path = volume_v2_cache_root / VOLUME_V2_CACHE_FILENAMES["standard"]
    foc_path = volume_v2_cache_root / VOLUME_V2_CACHE_FILENAMES["focus"]
    def_path = pg7_cache_root / DECOUPLE_CACHE_FILENAMES["defensive"]
    if not (std_path.is_file() and foc_path.is_file() and def_path.is_file()):
        return None
    logger.info(
        "fpa013_assemble_component_caches",
        standard=str(std_path),
        focus=str(foc_path),
        defensive=str(def_path),
    )
    return {
        "standard": pd.read_csv(std_path),
        "focus": pd.read_csv(foc_path),
        "defensive": pd.read_csv(def_path),
    }


def load_joint_optuna_gate_bundle(
    json_path: Path,
    *,
    trial_number: int,
) -> tuple[dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """volume_v2+ゲート joint Optuna JSON から standard+focus ゲート束を読み込む."""
    if not json_path.is_file():
        msg = f"joint gates Optuna JSON が無い: {json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)

    gate_configs_raw = record.get("gate_configs")
    if isinstance(gate_configs_raw, dict):
        configs: dict[PresetKey, PresetGateConfig] = {}
        for key in ("standard", "focus"):
            row = gate_configs_raw.get(key)
            if not isinstance(row, dict):
                msg = f"trial #{trial_number} に {key} gate_configs が無い: {json_path}"
                raise ValueError(msg)
            configs[key] = PresetGateConfig.from_dict(cast(dict[str, Any], row))
    else:
        params_raw = record.get("params")
        params = cast(dict[str, Any], params_raw) if isinstance(params_raw, dict) else {}
        configs = cast(
            dict[PresetKey, PresetGateConfig],
            {
                "standard": gate_config_from_trial_params(params, "standard"),
                "focus": gate_config_from_trial_params(params, "focus"),
            },
        )

    meta = {
        "number": record.get("number", trial_number),
        "score": record.get("score", record.get("value")),
        "source_json": str(json_path),
    }
    return configs, meta


def build_fpa013_gate_bundle(
    *,
    pg7_gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    pg3_volume_v2_optuna_json: Path = DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
    pg3_gate_trial_number: int = DEFAULT_PG3_GATE_TRIAL_NUMBER,
    gate_source: GateSource = "pg3_volume_v2",
    joint_gates_optuna_json: Path = DEFAULT_JOINT_GATES_OPTUNA_JSON,
    joint_gates_trial_number: int = DEFAULT_JOINT_GATES_TRIAL_NUMBER,
    pg7_gate_trial_number: int | None = None,
) -> tuple[dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """守備=PG-7 gate recovery · 標準+集中=PG-3 #89 または joint #24 のゲート束を組み立てる."""
    defensive_gate, pg7_gate_meta = load_defensive_gate_recovery_best(
        pg7_gate_recovery_json,
        trial_number=pg7_gate_trial_number,
    )

    if gate_source == "joint_v2_gates":
        std_foc_gates, joint_meta = load_joint_optuna_gate_bundle(
            joint_gates_optuna_json,
            trial_number=joint_gates_trial_number,
        )
        meta = {
            "gate_source": gate_source,
            "pg7_gate_recovery_json": str(pg7_gate_recovery_json),
            "pg7_gate_trial": pg7_gate_meta.get("number"),
            "joint_gates_optuna_json": str(joint_gates_optuna_json),
            "joint_gates_trial": joint_meta.get("number"),
        }
    else:
        std_foc_gates, pg3_meta = load_pg3_trial_gate_bundle(
            pg3_volume_v2_optuna_json,
            trial_number=pg3_gate_trial_number,
        )
        meta = {
            "gate_source": gate_source,
            "pg7_gate_recovery_json": str(pg7_gate_recovery_json),
            "pg7_gate_trial": pg7_gate_meta.get("number"),
            "pg3_volume_v2_optuna_json": str(pg3_volume_v2_optuna_json),
            "pg3_gate_trial": pg3_meta.get("number"),
        }

    configs: dict[PresetKey, PresetGateConfig] = {
        "standard": std_foc_gates["standard"],
        "focus": std_foc_gates["focus"],
        "defensive": defensive_gate,
    }
    return configs, meta


def _goal_assessment(
    metrics: dict[PresetKey, PresetGatedMetrics],
    pairwise: list[dict[str, Any]],
) -> dict[str, Any]:
    """G-ROI / G-YEAR / G-PR / G-BAND / G-CORR の充足状況を返す."""
    keys: tuple[PresetKey, ...] = ("standard", "focus", "defensive")

    def _roi(key: PresetKey, slice_id: str) -> float | None:
        m = metrics[key]
        return m.recovery_pct(slice_id)

    g_roi = all((_roi(k, "overall") or 0.0) >= 100.0 for k in keys)
    g_year = all((_roi(k, "year_2025") or 0.0) >= 100.0 and (_roi(k, "year_2026_ytd") or 0.0) >= 100.0 for k in keys)
    pr_foc = metrics["focus"].purchase_rate
    pr_std = metrics["standard"].purchase_rate
    pr_def = metrics["defensive"].purchase_rate
    g_pr = g_pr_product_order(pr_foc, pr_std, pr_def)
    g_band = g_band_met(metrics)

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
        "g_pr_product_order": g_pr,
        "g_band_met": g_band,
        "g_corr": g_corr,
        "purchase_rates": {"standard": pr_std, "focus": pr_foc, "defensive": pr_def},
    }


def write_fpa009_fpa012_fpa013_comparison_md(
    *,
    review_dir: Path,
    review_id: str,
    tier: AdoptionTier,
    metrics: dict[str, Any],
    goals: dict[str, Any],
    gate_meta: dict[str, Any],
    gate_configs: dict[PresetKey, PresetGateConfig],
) -> Path:
    """FPA009 / FPA012 対照表を review 配下に書き出す."""
    path = review_dir / "fpa009_fpa012_fpa013_comparison.md"
    lines = [
        "# FPA009 ↔ FPA012 ↔ FPA013 対照 (組み合わせ是正)",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| FPA009 review | [`{FPA009_REVIEW_ID}`](../{FPA009_REVIEW_ID}/review.md) |",
        f"| FPA012 review | [`{FPA012_REVIEW_ID}`](../{FPA012_REVIEW_ID}/review.md) |",
        f"| FPA013 review | [`{review_id}`](./review.md) |",
        f"| MILP 標準 | volume_v2 **#{DEFAULT_VOLUME_V2_TRIAL_NUMBER}** |",
        f"| MILP 守備 | PG-7 **#{DEFAULT_PG7_TRIAL_NUMBER}** |",
        f"| ゲート源 | **{gate_meta.get('gate_source', 'pg3_volume_v2')}** |",
    ]
    if gate_meta.get("gate_source") == "joint_v2_gates":
        lines.append(f"| ゲート 標準+集中 | joint volume_v2 **#{gate_meta.get('joint_gates_trial')}** |")
        lines.append(f"| ゲート 守備 | PG-7 gate recovery **#{gate_meta.get('pg7_gate_trial')}** |")
    else:
        lines.append(f"| ゲート 標準+集中 | PG-3 volume_v2 **#{gate_meta.get('pg3_gate_trial')}** |")
        lines.append(f"| ゲート 守備 | PG-7 gate recovery **#{gate_meta.get('pg7_gate_trial')}** |")
    lines.extend(
        [
            "",
            "## 1. 全体回収率 · 購入率",
            "",
            "| プリセット | FPA009 回収率 | FPA013 回収率 | Δ pt | FPA009 購入率 | FPA013 購入率 |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for key in ("standard", "focus", "defensive"):
        label = PRESET_LABELS[key]
        base = FPA009_BASELINE[key]
        row = cast(dict[str, Any], metrics.get(key, {}))
        fpa013_roi = row.get("overall_recovery_rate_pct")
        fpa009_roi = base["overall_recovery_rate_pct"]
        delta = float(fpa013_roi) - float(fpa009_roi) if isinstance(fpa013_roi, (int, float)) else None
        delta_text = f"{delta:+.2f}" if delta is not None else "—"
        lines.append(
            f"| {label} | {fpa009_roi:.2f}% | "
            f"{fpa013_roi:.2f}% | {delta_text} | "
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
            f"| G-BAND (指南書帯) | {'✅' if goals['g_band_met'] else '❌'} | v3_g_band 参照帯 |",
            f"| G-CORR (相関の絶対値 < 0.4) | {'✅' if goals['g_corr'] else '❌'} | §11 参照 |",
            f"| **Tier 判定** | **{tier}** | assign_adoption_tier · v3_g_band baseline |",
            "",
            "## 3. ゲート設定",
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
            format_fpa013_audit_command(),
            "```",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def append_fpa013_tier_section(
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
    gate_std_foc_label = (
        f"joint #{gate_meta.get('joint_gates_trial')}"
        if gate_meta.get("gate_source") == "joint_v2_gates"
        else f"PG-3 #{gate_meta.get('pg3_gate_trial')}"
    )
    appendix = [
        "",
        "---",
        "",
        "## 18.3 FPA013 組み合わせ是正 · Tier 判定",
        "",
        f"- **MILP**: volume_v2 #{DEFAULT_VOLUME_V2_TRIAL_NUMBER} · PG-7 #{DEFAULT_PG7_TRIAL_NUMBER} · focus throttle",
        f"- **ゲート**: 源 **{gate_meta.get('gate_source', 'pg3_volume_v2')}** · "
        f"守備 PG-7 gate #{gate_meta.get('pg7_gate_trial')} · 標準+集中 {gate_std_foc_label}",
        f"- **Tier 判定**: **{tier}** — [`{comparison_path.name}`](./{comparison_path.name})",
        f"- **G-ROI**: {'充足' if goals['g_roi'] else '未達'} · "
        f"**G-YEAR**: {'充足' if goals['g_year'] else '未達'} · "
        f"**G-PR**: {'充足' if goals['g_pr_product_order'] else '未達'} · "
        f"**G-BAND**: {'充足' if goals['g_band_met'] else '未達'} · "
        f"**G-CORR**: {'充足' if goals['g_corr'] else '未達'}",
        "- **本番 TOML 自動反映**: 禁止",
        "",
    ]
    review_path.write_text(text.rstrip() + "\n".join(appendix), encoding="utf-8")


def _load_or_refresh_combined_purchased(
    *,
    cache_root: Path,
    oof_path: Path,
    remediation_config_path: Path,
    fixed_focus_config_path: Path,
    params_toml: Path,
    work_root: Path,
    volume_v2_optuna_json: Path,
    volume_v2_trial_number: int,
    pg7_optuna_json: Path,
    pg7_trial_number: int,
    skip_milp_recollect: bool,
) -> dict[PresetKey, pd.DataFrame]:
    """FPA013 購入 CSV を読み込むか 1 MILP パスで再収集する."""
    cache_paths = resolve_combined_cache_paths(cache_root)
    if skip_milp_recollect and all(path.is_file() for path in cache_paths.values()):
        logger.info("fpa013_combined_cache_hit", cache_root=str(cache_root))
        return load_combined_remediation_purchased_cache(cache_root)

    if skip_milp_recollect:
        assembled = assemble_combined_from_component_caches()
        if assembled is not None:
            write_combined_remediation_purchased_cache(assembled, cache_root)
            return assembled

    logger.info("fpa013_combined_milp_recollect_start")
    purchased = collect_combined_remediation_purchased(
        volume_v2_optuna_json=volume_v2_optuna_json,
        volume_v2_trial_number=volume_v2_trial_number,
        pg7_optuna_json=pg7_optuna_json,
        pg7_trial_number=pg7_trial_number,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        fixed_focus_config_path=fixed_focus_config_path,
        params_toml=params_toml,
        work_root=work_root,
    )
    write_combined_remediation_purchased_cache(purchased, cache_root)
    return purchased


def run_fpa013_combined_remediation_audit(
    *,
    volume_v2_optuna_json: Path = DEFAULT_VOLUME_V2_OPTUNA_JSON,
    volume_v2_trial_number: int = DEFAULT_VOLUME_V2_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    pg7_trial_number: int = DEFAULT_PG7_TRIAL_NUMBER,
    pg7_gate_recovery_json: Path = DEFAULT_PG7_GATE_RECOVERY_JSON,
    pg3_volume_v2_optuna_json: Path = DEFAULT_PG3_VOLUME_V2_OPTUNA_JSON,
    pg3_gate_trial_number: int = DEFAULT_PG3_GATE_TRIAL_NUMBER,
    gate_source: GateSource = "pg3_volume_v2",
    joint_gates_optuna_json: Path = DEFAULT_JOINT_GATES_OPTUNA_JSON,
    joint_gates_trial_number: int = DEFAULT_JOINT_GATES_TRIAL_NUMBER,
    pg7_gate_trial_number: int | None = None,
    oof_path: Path = DEFAULT_CALIBRATED_V3_OOF,
    remediation_config_path: Path = DEFAULT_REMEDIATION_CONFIG,
    fixed_focus_config_path: Path = DEFAULT_FOCUS_CONFIG,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    cache_root: Path | None = None,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    review_output_root: Path = DEFAULT_REVIEW_ROOT,
    review_id: str = FPA013_REVIEW_ID,
    skip_milp_recollect: bool = True,
    skip_audit_export: bool = False,
    objective_mode: ObjectiveMode = "v3_g_band",
) -> dict[str, Any]:
    """FPA013: 組み合わせ MILP + ゲート適用の 3 系性能監査を実行する."""
    resolved_cache_root = cache_root or (output_root / "combined_remediation_purchased_cache")
    work_root = output_root / "_work_fpa013_combined"

    gate_configs, gate_meta = build_fpa013_gate_bundle(
        pg7_gate_recovery_json=pg7_gate_recovery_json,
        pg3_volume_v2_optuna_json=pg3_volume_v2_optuna_json,
        pg3_gate_trial_number=pg3_gate_trial_number,
        gate_source=gate_source,
        joint_gates_optuna_json=joint_gates_optuna_json,
        joint_gates_trial_number=joint_gates_trial_number,
        pg7_gate_trial_number=pg7_gate_trial_number,
    )

    purchased_by_key = _load_or_refresh_combined_purchased(
        cache_root=resolved_cache_root,
        oof_path=oof_path,
        remediation_config_path=remediation_config_path,
        fixed_focus_config_path=fixed_focus_config_path,
        params_toml=params_toml,
        work_root=work_root,
        volume_v2_optuna_json=volume_v2_optuna_json,
        volume_v2_trial_number=volume_v2_trial_number,
        pg7_optuna_json=pg7_optuna_json,
        pg7_trial_number=pg7_trial_number,
        skip_milp_recollect=skip_milp_recollect,
    )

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
    manifest: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "review_id": review_id,
        "method": "fpa013_combined_remediation_performance_audit",
        "milp_stack": {
            "standard": {"source": "volume_v2", "trial_number": volume_v2_trial_number},
            "defensive": {"source": "pg7_decouple", "trial_number": pg7_trial_number},
            "focus": {"source": "pg8_focus_throttle"},
        },
        "gate_bundle_meta": gate_meta,
        "gate_configs": {key: gate_configs[key].to_dict() for key in gate_configs},
        "objective_mode": objective_mode,
        "adoption_tier": tier,
        "objective_score": score,
        "goal_assessment": goals,
        "per_preset_metrics": metrics_dict,
        "pairwise_stats": pairwise,
        "scoring_baseline": scoring_baseline,
        "fpa009_baseline": FPA009_BASELINE,
        "milp_recollected": not skip_milp_recollect,
        "cache_root": str(resolved_cache_root),
        "oof_path": str(oof_path),
        "remediation_config_path": str(remediation_config_path),
    }

    review_dir = review_output_root / review_id
    if skip_audit_export:
        json_path = output_root / "fpa013_combined_remediation_audit.json"
        json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["json_path"] = str(json_path)
        logger.info("fpa013_audit_manifest_only", json_path=str(json_path))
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
    command = format_fpa013_audit_command(review_id=review_id)
    artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg, purchased_frames=gated_frames)
    enriched_artifact: dict[str, Any] = dict(artifact)
    enriched_artifact["fpa013"] = {
        "adoption_tier": tier,
        "goal_assessment": goals,
        "gate_configs": manifest["gate_configs"],
        "pairwise_stats": pairwise,
        "milp_stack": manifest["milp_stack"],
        "gate_bundle_meta": gate_meta,
    }
    export_performance_audit_package(
        artifact=cast(Any, enriched_artifact),
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )

    comparison_path = write_fpa009_fpa012_fpa013_comparison_md(
        review_dir=review_dir,
        review_id=review_id,
        tier=tier,
        metrics=metrics_dict,
        goals=goals,
        gate_meta=gate_meta,
        gate_configs=gate_configs,
    )
    append_fpa013_tier_section(
        review_dir / "review.md",
        tier=tier,
        goals=goals,
        gate_meta=gate_meta,
        comparison_path=comparison_path,
    )

    json_path = output_root / "fpa013_combined_remediation_audit.json"
    json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["json_path"] = str(json_path)
    manifest["review_dir"] = str(review_dir)
    manifest["comparison_md"] = str(comparison_path)
    logger.info("fpa013_audit_complete", review_dir=str(review_dir), tier=tier, g_roi=goals["g_roi"])
    return manifest
