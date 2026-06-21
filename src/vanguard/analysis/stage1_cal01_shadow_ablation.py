"""EXP-CAL-01 — deploy 校正 shadow ablation (baseline v2c vs +deploy_cal)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.stage1_deploy_calibration import (
    DEFAULT_COMPARISON_END,
    DEFAULT_COMPARISON_START,
    DEPLOY_CALIBRATED_COLUMN,
    evaluate_deploy_score_column,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DEFAULT_CALIBRATED_V3_OOF,
    DeployRemediationConfig,
    load_deploy_remediation_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

METHOD = "exp_cal01_shadow_ablation"
DEFAULT_BASE_REMEDIATION = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_CALIBRATION_JSON = Path("artifacts/monitoring/stage1_deploy_calibration_20260614.json")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_cal01_shadow_ablation")
DEFAULT_JSON = DEFAULT_OUTPUT_ROOT / "exp_cal01_shadow_ablation_20260620.json"
DEFAULT_MD = Path("docs/analysis/evidence/exp_cal01_shadow_ablation_closure_20260620.md")

ECE_SUCCESS_PT = 2.5
ROI_TOLERANCE_PP = 5.0
V2C_SCORE_COL = "pred_proba"
DEPLOY_SCORE_COL = DEPLOY_CALIBRATED_COLUMN


@dataclass(frozen=True, slots=True)
class Cal01ShadowAblationConfig:
    """CAL-01 shadow ablation 実行設定."""

    baseline_oof: Path = V2C_CALIBRATED_OOF
    deploy_oof: Path = DEFAULT_CALIBRATED_V3_OOF
    base_remediation: Path = DEFAULT_BASE_REMEDIATION
    calibration_json: Path = DEFAULT_CALIBRATION_JSON
    comparison_start: str = DEFAULT_COMPARISON_START
    comparison_end: str = DEFAULT_COMPARISON_END
    psych_profile: StandardPsychProfile = "v2"
    json_path: Path = DEFAULT_JSON
    md_path: Path = DEFAULT_MD
    work_root: Path = Path("artifacts/monitoring/_work_cal01_shadow_ablation")


def _filter_by_date(frame: pd.DataFrame, *, start: str, end: str) -> pd.DataFrame:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
    return frame.loc[mask].copy()


def _ece_on_oof(oof_path: Path, score_col: str, *, start: str, end: str) -> float | None:
    if not oof_path.is_file():
        return None
    frame = pd.read_csv(oof_path)
    if score_col not in frame.columns:
        return None
    subset = _filter_by_date(frame, start=start, end=end)
    metrics = evaluate_deploy_score_column(subset, score_col=score_col)
    raw = metrics.get("ece_pt")
    return float(raw) if isinstance(raw, (int, float)) else None


def _remediation_for_oof(base: DeployRemediationConfig, oof_path: Path) -> DeployRemediationConfig:
    return DeployRemediationConfig(
        focus=base.focus,
        standard=base.standard,
        defensive=base.defensive,
        calibrated_oof_path=oof_path,
        generated_at=base.generated_at,
        notes=base.notes,
    )


def _standard_shadow_metrics(
    *,
    oof_path: Path,
    remediation: DeployRemediationConfig,
    psych_profile: StandardPsychProfile,
    work_root: Path,
    run_suffix: str,
) -> dict[str, Any]:
    cfg = PerformanceAuditConfig(
        oof_path=oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, coverage = load_performance_audit_oof(cfg)
    eval_paths = write_eval_set_oof_window(
        oof_df,
        output_root=work_root / run_suffix,
        eval_key=EVAL_WINDOW_KEY,
    )
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=work_root / run_suffix / "settlement",
    )
    standard_slot = next(s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key == "standard")
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=LongtermRunConfig(normalize_budget_jpy=3000),
        slots=[standard_slot],
        remediation=remediation,
        standard_psych_profile=psych_profile,
        standard_force_milp=False,
    )
    m = run.presets_out[0]
    return {
        "oof_path": str(oof_path),
        "coverage": coverage,
        "purchase_rate": as_float(m.get("purchase_rate")),
        "roi_pct": as_float(m.get("roi")) * 100.0,
        "n_bets": as_int(m.get("n_bets")),
        "total_profit_jpy": as_int(m.get("total_profit")),
    }


def _verdict(
    *,
    baseline_roi: float,
    deploy_roi: float,
    deploy_ece: float | None,
    baseline_ece: float | None,
) -> dict[str, Any]:
    roi_delta_pp = deploy_roi - baseline_roi
    ece_improve_pt = None
    if baseline_ece is not None and deploy_ece is not None:
        ece_improve_pt = baseline_ece - deploy_ece
    ece_ok = deploy_ece is not None and deploy_ece < ECE_SUCCESS_PT
    roi_ok = abs(roi_delta_pp) <= ROI_TOLERANCE_PP
    adopt = ece_ok and roi_ok and (ece_improve_pt is None or ece_improve_pt >= 1.0)
    if not ece_ok or (ece_improve_pt is not None and ece_improve_pt < 1.0):
        recommendation = "reject_calibration_adoption"
    elif not roi_ok:
        recommendation = "reject_roi_degradation"
    else:
        recommendation = "continue_shadow_review"
    return {
        "ece_ok": ece_ok,
        "roi_ok": roi_ok,
        "roi_delta_pp": roi_delta_pp,
        "ece_improve_pt": ece_improve_pt,
        "adopt_for_shadow": adopt,
        "recommendation": recommendation,
    }


def _write_evidence_md(path: Path, artifact: dict[str, Any]) -> None:
    baseline = cast(dict[str, Any], artifact["baseline"])
    deploy = cast(dict[str, Any], artifact["deploy_cal"])
    verdict = cast(dict[str, Any], artifact["verdict"])
    plan_path = "../plans/exp_cal01_calibration_lane_design_20260620.md"
    lines = [
        "# EXP-CAL-01 — 校正 shadow ablation — クローズ — 2026-06-20",
        "",
        f"- generated_at: `{artifact['generated_at']}`",
        f"- 設計: [`exp_cal01_calibration_lane_design_20260620.md`]({plan_path})",
        "",
        "## 要点",
        "",
        "- **目的**: deploy 専用校正を shadow BT に載せたとき、ECE と標準スロット ROI が許容内か確認する。",
        f"- **結論**: **{verdict['recommendation']}**",
        "- **本番 TOML 変更**: **なし**",
        "",
        "## 1. 対照実験",
        "",
        "| 腕 | OOF | ROI | 購入率 | ECE(pt) |",
        "| -- | --- | --: | -----: | ------: |",
        f"| baseline (v2c) | `{baseline['oof_path']}` | **{baseline['roi_pct']:.1f}%** | "
        f"**{float(baseline['purchase_rate']) * 100:.2f}%** | {baseline.get('ece_pt')} |",
        f"| +deploy_cal | `{deploy['oof_path']}` | **{deploy['roi_pct']:.1f}%** | "
        f"**{float(deploy['purchase_rate']) * 100:.2f}%** | {deploy.get('ece_pt')} |",
        "",
        "## 2. 判定",
        "",
        "| 指標 | 値 | 基準 |",
        "| ---- | -- | ---- |",
        f"| ROI 差分 | **{verdict['roi_delta_pp']:+.1f}pp** | ±{ROI_TOLERANCE_PP}pp 以内 |",
        f"| ECE 改善 | {verdict.get('ece_improve_pt')} pt | ≥1pt 改善 · deploy ECE <{ECE_SUCCESS_PT}pt |",
        f"| 推奨 | **{verdict['recommendation']}** | 層 A Gate 非代替 |",
        "",
        f"JSON 正本: `{artifact['json_path']}`",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_cal01_shadow_ablation(
    *,
    cfg: Cal01ShadowAblationConfig | None = None,
) -> dict[str, Any]:
    """CAL-01 baseline / +deploy_cal の shadow BT 2 本を実行する."""
    config = cfg or Cal01ShadowAblationConfig()
    base_remediation = load_deploy_remediation_config(config.base_remediation)

    baseline_ece = _ece_on_oof(
        config.baseline_oof,
        V2C_SCORE_COL,
        start=config.comparison_start,
        end=config.comparison_end,
    )
    deploy_ece = _ece_on_oof(
        config.deploy_oof,
        DEPLOY_SCORE_COL,
        start=config.comparison_start,
        end=config.comparison_end,
    )

    baseline_metrics = _standard_shadow_metrics(
        oof_path=config.baseline_oof,
        remediation=_remediation_for_oof(base_remediation, config.baseline_oof),
        psych_profile=config.psych_profile,
        work_root=config.work_root,
        run_suffix="baseline_v2c",
    )
    deploy_metrics = _standard_shadow_metrics(
        oof_path=config.deploy_oof,
        remediation=_remediation_for_oof(base_remediation, config.deploy_oof),
        psych_profile=config.psych_profile,
        work_root=config.work_root,
        run_suffix="deploy_cal",
    )
    baseline_metrics["ece_pt"] = baseline_ece
    deploy_metrics["ece_pt"] = deploy_ece

    verdict = _verdict(
        baseline_roi=float(baseline_metrics["roi_pct"]),
        deploy_roi=float(deploy_metrics["roi_pct"]),
        deploy_ece=deploy_ece,
        baseline_ece=baseline_ece,
    )

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": METHOD,
        "experiment_id": "EXP-CAL-01",
        "evaluation_contract": "u4_production standard slot · 4961R · psy_v2_participation remediation",
        "comparison_period": {"start": config.comparison_start, "end": config.comparison_end},
        "base_remediation_config": str(config.base_remediation),
        "calibration_json": str(config.calibration_json),
        "psych_profile": config.psych_profile,
        "baseline": baseline_metrics,
        "deploy_cal": deploy_metrics,
        "verdict": verdict,
        "success_criteria": {
            "ece_max_pt": ECE_SUCCESS_PT,
            "roi_tolerance_pp": ROI_TOLERANCE_PP,
            "ece_improve_min_pt": 1.0,
        },
    }

    config.json_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n"
    config.json_path.write_text(payload, encoding="utf-8")
    artifact["json_path"] = str(config.json_path)
    _write_evidence_md(config.md_path, artifact)
    artifact["md_path"] = str(config.md_path)
    logger.info("cal01_shadow_ablation_complete", recommendation=verdict["recommendation"])
    return artifact
