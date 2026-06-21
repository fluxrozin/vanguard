"""H-GYEAR-01 — 年次スライス G-YEAR pilot Optuna (標準 2026 · 別券種 2025)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    load_performance_audit_oof,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PresetGateConfig,
    evaluate_preset_gated_metrics,
)
from vanguard.analysis.stage1_deploy_remediation import (
    DeployDefensiveParticipation,
    DeployRemediationConfig,
    DeployStandardParticipation,
    load_deploy_remediation_config,
)
from vanguard.analysis.stage1_l4_tier_s_goals import ROI_TARGET_PCT
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRODUCTION_LINEUP_SLOTS,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import StandardPsychProfile

logger = structlog.get_logger()

METHOD = "stage1_gyear_pilot_optuna"
DEFAULT_BASE_CONFIG = Path(
    "artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_psy_v2_participation.json"
)
DEFAULT_OOF = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_gyear_pilot")
DEFAULT_JSON = DEFAULT_OUTPUT_ROOT / "gyear_pilot_optuna_20260620.json"
DEFAULT_MD = Path("docs/analysis/evidence/stage1_gyear_pilot_closure_20260620.md")
DEFAULT_WORK_ROOT = Path("artifacts/monitoring/_work_gyear_pilot_optuna")
DEFAULT_TRIALS = 40
DEFAULT_SEED = 42
GYEAR_MIN_PCT = 100.0
STANDARD_SLICE = "year_2026_ytd"
DEFENSIVE_SLICE = "year_2025"
_IDENTITY_GATE = PresetGateConfig()


@dataclass(frozen=True, slots=True)
class GyearPilotOptunaConfig:
    """G-YEAR pilot Optuna 設定."""

    oof_path: Path = DEFAULT_OOF
    base_config: Path = DEFAULT_BASE_CONFIG
    output_json: Path = DEFAULT_JSON
    md_path: Path = DEFAULT_MD
    work_root: Path = DEFAULT_WORK_ROOT
    psych_profile: StandardPsychProfile = "v2"
    n_trials: int = DEFAULT_TRIALS
    seed: int = DEFAULT_SEED


def _evaluate_trial(
    *,
    std_eri: float,
    std_ev: float,
    std_max_tickets: int,
    std_gate_min: int,
    def_meri: float,
    def_max_tickets: int,
    def_min_odds: float,
    base_remediation: DeployRemediationConfig,
    eval_paths: dict[str, Path],
    supplements: dict[str, Path],
    psych_profile: StandardPsychProfile,
) -> dict[str, Any]:
    std = DeployStandardParticipation(
        min_eri_delta=std_eri,
        ev_threshold_relief=std_ev,
        max_tickets_total=std_max_tickets,
        gate_min_ticket_count=std_gate_min,
    )
    defensive = DeployDefensiveParticipation(
        min_expected_return_index=def_meri,
        max_tickets_total=def_max_tickets,
        min_odds_wide=def_min_odds,
    )
    remediation = DeployRemediationConfig(
        focus=base_remediation.focus,
        standard=std,
        defensive=defensive,
        calibrated_oof_path=base_remediation.calibrated_oof_path,
        generated_at=base_remediation.generated_at,
        notes=base_remediation.notes,
    )
    slots = [s for s in U4_PRODUCTION_LINEUP_SLOTS if s.key in ("standard", "defensive")]
    run = collect_u4_production_audit_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=LongtermRunConfig(normalize_budget_jpy=3000),
        slots=slots,
        remediation=remediation,
        standard_psych_profile=psych_profile,
        standard_force_milp=False,
    )
    std_metrics = evaluate_preset_gated_metrics(
        run.purchased_frames["standard"],
        _IDENTITY_GATE,
        preset_key="standard",
    )
    def_metrics = evaluate_preset_gated_metrics(
        run.purchased_frames["defensive"],
        _IDENTITY_GATE,
        preset_key="defensive",
    )
    std_year = std_metrics.recovery_pct(STANDARD_SLICE)
    def_year = def_metrics.recovery_pct(DEFENSIVE_SLICE)
    std_year_val = float(std_year) if std_year is not None else 0.0
    def_year_val = float(def_year) if def_year is not None else 0.0
    both_met = std_year_val >= GYEAR_MIN_PCT and def_year_val >= GYEAR_MIN_PCT
    utility = min(std_year_val, def_year_val)
    if not both_met:
        utility -= (GYEAR_MIN_PCT - std_year_val) ** 2 * 0.05 + (GYEAR_MIN_PCT - def_year_val) ** 2 * 0.05
    return {
        "std_min_eri_delta": std_eri,
        "std_ev_threshold_relief": std_ev,
        "std_max_tickets_total": std_max_tickets,
        "std_gate_min_ticket_count": std_gate_min,
        "def_min_expected_return_index": def_meri,
        "def_max_tickets_total": def_max_tickets,
        "def_min_odds_wide": def_min_odds,
        "standard_year_2026_ytd_roi_pct": std_year_val,
        "defensive_year_2025_roi_pct": def_year_val,
        "standard_purchase_rate": std_metrics.purchase_rate,
        "defensive_purchase_rate": def_metrics.purchase_rate,
        "g_year_both_met": both_met,
        "utility_min_slice_roi": utility,
    }


def _pilot_verdict(best: dict[str, Any], *, n_trials: int) -> dict[str, Any]:
    std_roi = float(best["standard_year_2026_ytd_roi_pct"])
    def_roi = float(best["defensive_year_2025_roi_pct"])
    both_met = bool(best.get("g_year_both_met"))
    if both_met:
        outcome = "pilot_success"
        recommendation = "continue_slice_remediation_review"
    elif std_roi < GYEAR_MIN_PCT and def_roi < GYEAR_MIN_PCT:
        outcome = "pilot_abort"
        recommendation = "halt_full_l4_escalation"
    else:
        outcome = "pilot_partial"
        recommendation = "continue_shadow_only"
    return {
        "outcome": outcome,
        "recommendation": recommendation,
        "standard_slice_met": std_roi >= GYEAR_MIN_PCT,
        "defensive_slice_met": def_roi >= GYEAR_MIN_PCT,
        "n_trials": n_trials,
        "abort_rule": "40 trial 後も両 slice <100% → pilot 中止",
    }


def _write_evidence_md(path: Path, artifact: dict[str, Any]) -> None:
    best = cast(dict[str, Any], artifact["best_pick"])
    verdict = cast(dict[str, Any], artifact["pilot_verdict"])
    council_path = "./stage1_tier_s_l4_gyear_council_minutes_20260620.md"
    lines = [
        "# H-GYEAR-01 — G-YEAR pilot — クローズ — 2026-06-20",
        "",
        f"- generated_at: `{artifact['generated_at']}`",
        f"- 合議: [`stage1_tier_s_l4_gyear_council_minutes_20260620.md`]({council_path})",
        "",
        "## 要点",
        "",
        "- **目的**: 標準 2026 · 別券種 2025 の年次スライス回収を PG-8 緩和探索で改善できるか pilot 検証する。",
        f"- **結論**: **{verdict['outcome']}** — {verdict['recommendation']}",
        "- **本番 TOML 変更**: **なし**",
        "",
        "## 1. 最良 trial",
        "",
        "| スライス | ROI | 目標 |",
        "| -------- | --: | ---- |",
        f"| 標準 {STANDARD_SLICE} | **{best['standard_year_2026_ytd_roi_pct']:.1f}%** | ≥{GYEAR_MIN_PCT}% |",
        f"| 別券種 {DEFENSIVE_SLICE} | **{best['defensive_year_2025_roi_pct']:.1f}%** | ≥{GYEAR_MIN_PCT}% |",
        "",
        "## 2. pilot 判定",
        "",
        "| 項目 | 値 |",
        "| ---- | -- |",
        f"| trials | **{artifact['n_trials']}** |",
        f"| 両 slice ≥100% | **{best.get('g_year_both_met')}** |",
        f"| 推奨 | **{verdict['recommendation']}** |",
        "",
        f"JSON 正本: `{artifact['json_path']}`",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_gyear_pilot_optuna(
    *,
    cfg: GyearPilotOptunaConfig | None = None,
) -> dict[str, Any]:
    """H-GYEAR-01: 40 trial shadow Optuna を実行する."""
    import optuna

    config = cfg or GyearPilotOptunaConfig()
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    audit_cfg = PerformanceAuditConfig(
        oof_path=config.oof_path,
        performance_test_start=PERFORMANCE_TEST_START,
        performance_test_end=PERFORMANCE_TEST_END,
    )
    oof_df, coverage = load_performance_audit_oof(audit_cfg)
    eval_paths = write_eval_set_oof_window(oof_df, output_root=config.work_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=config.work_root / "settlement",
    )
    base_remediation = load_deploy_remediation_config(config.base_config)
    trial_summaries: list[dict[str, Any]] = []

    def objective(trial: optuna.Trial) -> float:
        row = _evaluate_trial(
            std_eri=trial.suggest_float("std_min_eri_delta", -0.40, -0.05),
            std_ev=trial.suggest_float("std_ev_threshold_relief", 0.05, 0.40),
            std_max_tickets=trial.suggest_int("std_max_tickets_total", 6, 36, step=2),
            std_gate_min=trial.suggest_int("std_gate_min_ticket_count", 1, 2),
            def_meri=trial.suggest_float("def_min_expected_return_index", 1.02, 1.12),
            def_max_tickets=trial.suggest_int("def_max_tickets_total", 2, 6),
            def_min_odds=trial.suggest_float("def_min_odds_wide", 3.0, 8.0),
            base_remediation=base_remediation,
            eval_paths=eval_paths,
            supplements=supplements,
            psych_profile=config.psych_profile,
        )
        trial.set_user_attr("standard_year_2026_ytd_roi_pct", row["standard_year_2026_ytd_roi_pct"])
        trial.set_user_attr("defensive_year_2025_roi_pct", row["defensive_year_2025_roi_pct"])
        trial.set_user_attr("g_year_both_met", row["g_year_both_met"])
        trial_summaries.append({"trial": trial.number, "params": dict(trial.params), **row})
        return float(row["utility_min_slice_roi"])

    sampler = optuna.samplers.TPESampler(seed=config.seed)
    study = optuna.create_study(
        direction="maximize",
        study_name="gyear_pilot_h_gyear_01",
        sampler=sampler,
    )
    study.optimize(objective, n_trials=config.n_trials)

    best_row = max(trial_summaries, key=lambda r: float(r["utility_min_slice_roi"]))
    verdict = _pilot_verdict(best_row, n_trials=config.n_trials)

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "method": METHOD,
        "hypothesis_id": "H-GYEAR-01",
        "evaluation_contract": (
            f"u4_production standard+defensive · slice ROI only · {STANDARD_SLICE} + {DEFENSIVE_SLICE}"
        ),
        "oof_path": str(config.oof_path),
        "base_remediation_config": str(config.base_config),
        "psych_profile": config.psych_profile,
        "coverage": coverage,
        "g_year_target_pct": GYEAR_MIN_PCT,
        "n_trials": config.n_trials,
        "seed": config.seed,
        "best_trial": study.best_trial.number,
        "best_pick": best_row,
        "pilot_verdict": verdict,
        "trial_summaries": trial_summaries,
        "roi_target_pct": ROI_TARGET_PCT,
    }

    config.output_json.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n"
    config.output_json.write_text(payload, encoding="utf-8")
    artifact["json_path"] = str(config.output_json)
    _write_evidence_md(config.md_path, artifact)
    artifact["md_path"] = str(config.md_path)
    logger.info("gyear_pilot_complete", outcome=verdict["outcome"])
    return artifact
