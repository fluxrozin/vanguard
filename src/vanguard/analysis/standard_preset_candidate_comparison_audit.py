"""標準プリセット候補 6 系 — 4961 窓統一性能監査."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    EVAL_WINDOW_KEY,
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
    PerformanceAuditConfig,
    _ensure_fresh_settlement_supplements,
    build_period_breakdown,
    export_performance_audit_package,
    load_performance_audit_oof,
)
from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_perf4 import compute_model_metrics_from_oof
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import portfolio_params_for_preset_milp
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u_production_promotion import DEFAULT_REOPT_ROOT
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.pro_preset_quint_backtest_review import (
    REPORTING_GUIDE_PATH,
    REVIEW_APPROACH_VERSION,
)
from vanguard.analysis.stage1_deploy_fpa014_pg9_standard_redesign_audit import (
    DEFAULT_PG9_OPTUNA_JSON,
    DEFAULT_PG9_TRIAL_NUMBER,
    collect_pg9_standard_purchased,
    load_pg9_trial_bundle,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import apply_preset_postpurchase_gate
from vanguard.analysis.standard_v3_ablation import collect_v3_ablation_audit_frames
from vanguard.analysis.standard_v3_audit_collect import collect_preset_audit_frames
from vanguard.analysis.standard_v3_backtest_review import (
    BacktestReviewArtifact,
    _compute_ece_from_calibration_bins,
    _guide_coverage_flags,
    compute_race_wise_auc_metrics,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    UnifiedPresetSlot,
    UnifiedQuadCollection,
    _collect_slot_frames,
    _multi_preset_comparison,
)
from vanguard.analysis.u4_production_lineup_audit import AuditLineupSlot
from vanguard.analysis.v31_production_preset import build_v31_production_spec

if TYPE_CHECKING:
    from vanguard.analysis.five_presets_performance_audit import PerformanceAuditResult

logger = structlog.get_logger()

APPROACH = "standard_preset_candidate_comparison_audit"
APPROACH_VERSION = "standard_preset_candidate_comparison_audit_v1"
PROMOTION_REFERENCE = "stage1_preset_design_council_20260620"
PACKAGE_VERSION = "standard_preset_candidate_v1"
DEFAULT_OUTPUT_JSON = Path("artifacts/monitoring/standard_preset_candidate_comparison_audit_202501_20260607.json")
DEFAULT_STANDARD_REOPT_TOML = DEFAULT_REOPT_ROOT / "best_portfolio_config.toml"

STANDARD_PRESET_CANDIDATE_SLOTS: tuple[AuditLineupSlot, ...] = (
    AuditLineupSlot(
        key="v31_d6",
        label="v3.1 D6 均衡",
        preset_version="standard_v31_balanced",
        pro_race_tactic="standard",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="conservative",
        label="保守 v1",
        preset_version="conservative_v1",
        pro_race_tactic="conservative",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="standard",
        label="Phase T U0 標準",
        preset_version="standard_aggressive_u0_v1",
        pro_race_tactic="standard",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="aggressive",
        label="Phase T U0 積極",
        preset_version="aggressive_v1",
        pro_race_tactic="aggressive",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="gamble",
        label="Phase T U0 勝負",
        preset_version="gamble_v1",
        pro_race_tactic="gamble",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="deploy_pg9_t7",
        label="deploy pilot #7",
        preset_version="pg9_standard_redesign_t7",
        pro_race_tactic="standard",
        selector_id="milp_portfolio_selector",
    ),
)

DEFAULT_WORK_ROOT = Path("artifacts/baseline_phase_t/standard_preset_candidate_comparison_audit_work")


def _u0_standard_spec() -> ExperimentPresetRunSpec:
    return ExperimentPresetRunSpec(
        key="standard",
        label="Phase T U0 標準",
        pro_race_tactic="standard",
        resolve_params=lambda params: portfolio_params_for_preset_milp(params, "standard", force_milp=True),
        force_milp=True,
    )


_UNIFIED_SLOTS: tuple[UnifiedPresetSlot, ...] = (
    UnifiedPresetSlot(key="conservative", label="保守 v1", kind="experiment"),
    UnifiedPresetSlot(key="aggressive", label="Phase T U0 積極", kind="experiment"),
    UnifiedPresetSlot(key="gamble", label="Phase T U0 勝負", kind="experiment"),
)


def _collect_v31_d6_frames(
    *,
    eval_paths: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """v3.1 D6 を本番写像 (MILP) で収集する."""
    from vanguard.analysis.v31_production_preset import resolve_v31_profile

    spec = build_v31_production_spec("standard_v31_balanced", selector_mode="milp", enforce_tactic_gates=False)
    profile = resolve_v31_profile("standard_v31_balanced")
    purchased, skipped = collect_v3_ablation_audit_frames(
        profile=profile,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
        spec=spec,
    )
    n_skip = len(skipped) if not skipped.empty else 0
    audit_counters = {
        "n_below_ev_threshold": 0,
        "n_executable_skipped": n_skip,
    }
    return purchased, skipped, audit_counters, spec


def _collect_u0_standard_frames(
    *,
    eval_paths: dict[str, Path],
    standard_params_toml: Path,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """Phase T U0 標準を reopt TOML + MILP で収集する."""
    if not standard_params_toml.is_file():
        msg = f"U0 標準 reopt TOML が無い: {standard_params_toml}"
        raise FileNotFoundError(msg)
    base_params = load_params_from_toml(standard_params_toml)
    spec = _u0_standard_spec()
    purchased, skipped, audit_counters = collect_preset_audit_frames(
        spec=spec,
        window_to_path=eval_paths,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    return purchased, skipped, audit_counters, spec


def format_standard_preset_candidate_audit_command(*, review_id: str) -> str:
    """6 候補比較監査の再現コマンド正本を返す."""
    return f"uv run task analysis:standard-preset-candidate-comparison-audit -- --review-id {review_id}"


def _deploy_pg9_spec() -> ExperimentPresetRunSpec:
    return ExperimentPresetRunSpec(
        key="deploy_pg9_t7",
        label="deploy pilot #7",
        pro_race_tactic="standard",
        resolve_params=lambda params: params,
    )


def _collect_deploy_pg9_purchased(
    *,
    oof_path: Path,
    params_toml: Path,
    pg9_optuna_json: Path,
    pg9_trial_number: int,
    work_root: Path,
) -> pd.DataFrame:
    """PG-9 trial #7 の MILP + 購入後ゲートで標準購入行を返す."""
    knobs_dict, standard_gate, _meta = load_pg9_trial_bundle(
        pg9_optuna_json,
        trial_number=pg9_trial_number,
    )
    raw = collect_pg9_standard_purchased(
        knobs_dict,
        oof_path=oof_path,
        params_toml=params_toml,
        work_root=work_root / "pg9_milp",
    )
    purchased = apply_preset_postpurchase_gate(raw, standard_gate)
    return purchased.copy()


def collect_standard_preset_candidate_run(
    *,
    eval_paths: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    standard_params_toml: Path = DEFAULT_STANDARD_REOPT_TOML,
    settlement_supplements: dict[str, Path] | None,
    config: LongtermRunConfig | None = None,
    oof_path: Path,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    pg9_trial_number: int = DEFAULT_PG9_TRIAL_NUMBER,
    work_root: Path = DEFAULT_WORK_ROOT,
) -> UnifiedQuadCollection:
    """6 候補の購入・指標を 4961 窓で収集する."""
    from vanguard.analysis.guide_comparison_statistics import build_guide_comparison_statistics
    from vanguard.analysis.standard_v3_longterm_comparison import count_oof_races_in_path

    cfg = config or LongtermRunConfig()
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)
    base_params = load_params_from_toml(params_toml)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in eval_paths.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}
    skip_metrics: dict[str, dict[str, object]] = {}
    payout_concentration: dict[str, dict[str, object]] = {}
    preset_guide_analysis: dict[str, dict[str, object]] = {}
    preset_extended: dict[str, dict[str, object]] = {}
    purchased_frames: dict[str, pd.DataFrame] = {}

    logger.info("standard_preset_candidate_collect_start", preset="v31_d6")
    v31_purchased, v31_skipped, v31_counters, v31_spec = _collect_v31_d6_frames(
        eval_paths=eval_paths,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
    )
    _append_slot_metrics(
        slot_key="v31_d6",
        slot_label="v3.1 D6 均衡",
        profile_id="D6",
        purchased=v31_purchased,
        skipped=v31_skipped,
        audit_counters=v31_counters,
        spec=v31_spec,
        base_params=base_params,
        cfg=cfg,
        oof_total=oof_total,
        oof_counts=oof_counts,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        purchased_frames=purchased_frames,
    )

    logger.info("standard_preset_candidate_collect_start", preset="standard")
    std_purchased, std_skipped, std_counters, std_spec = _collect_u0_standard_frames(
        eval_paths=eval_paths,
        standard_params_toml=standard_params_toml,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
    )
    std_base = load_params_from_toml(standard_params_toml)
    _append_slot_metrics(
        slot_key="standard",
        slot_label="Phase T U0 標準",
        profile_id=None,
        purchased=std_purchased,
        skipped=std_skipped,
        audit_counters=std_counters,
        spec=std_spec,
        base_params=std_base,
        cfg=cfg,
        oof_total=oof_total,
        oof_counts=oof_counts,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        purchased_frames=purchased_frames,
    )

    for slot in _UNIFIED_SLOTS:
        logger.info("standard_preset_candidate_collect_start", preset=slot.key)
        purchased, skipped, audit_counters, spec = _collect_slot_frames(
            slot,
            window_to_path=eval_paths,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
        )
        _append_slot_metrics(
            slot_key=slot.key,
            slot_label=slot.label,
            profile_id=slot.profile_id,
            purchased=purchased,
            skipped=skipped,
            audit_counters=audit_counters,
            spec=spec,
            base_params=base_params,
            cfg=cfg,
            oof_total=oof_total,
            oof_counts=oof_counts,
            presets_out=presets_out,
            by_window_out=by_window_out,
            skip_metrics=skip_metrics,
            payout_concentration=payout_concentration,
            preset_guide_analysis=preset_guide_analysis,
            preset_extended=preset_extended,
            purchased_frames=purchased_frames,
        )

    logger.info("standard_preset_candidate_deploy_pg9_start", trial=pg9_trial_number)
    pg9_purchased = _collect_deploy_pg9_purchased(
        oof_path=oof_path,
        params_toml=params_toml,
        pg9_optuna_json=pg9_optuna_json,
        pg9_trial_number=pg9_trial_number,
        work_root=work_root,
    )
    pg9_spec = _deploy_pg9_spec()
    _append_slot_metrics(
        slot_key="deploy_pg9_t7",
        slot_label="deploy pilot #7",
        profile_id=None,
        purchased=pg9_purchased,
        skipped=pd.DataFrame(),
        audit_counters={"n_below_ev_threshold": 0, "n_executable_skipped": 0},
        spec=pg9_spec,
        base_params=base_params,
        cfg=cfg,
        oof_total=oof_total,
        oof_counts=oof_counts,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        purchased_frames=purchased_frames,
    )

    slot_labels = {s.key: s.label for s in STANDARD_PRESET_CANDIDATE_SLOTS}
    guide_comparison_stats = dict(
        build_guide_comparison_statistics(
            purchased_frames,
            slot_labels=slot_labels,
            by_window=by_window_out,
        )
    )

    return UnifiedQuadCollection(
        resolved=eval_paths,
        oof_counts=oof_counts,
        oof_total=oof_total,
        presets_out=presets_out,
        by_window_out=by_window_out,
        skip_metrics=skip_metrics,
        payout_concentration=payout_concentration,
        preset_guide_analysis=preset_guide_analysis,
        preset_extended=preset_extended,
        guide_comparison_stats=guide_comparison_stats,
        purchased_frames=purchased_frames,
    )


def _append_slot_metrics(
    *,
    slot_key: str,
    slot_label: str,
    profile_id: str | None,
    purchased: pd.DataFrame,
    skipped: pd.DataFrame,
    audit_counters: dict[str, int],
    spec: ExperimentPresetRunSpec,
    base_params: PortfolioParams,
    cfg: LongtermRunConfig,
    oof_total: int,
    oof_counts: dict[str, int],
    presets_out: list[dict[str, object]],
    by_window_out: dict[str, list[dict[str, object]]],
    skip_metrics: dict[str, dict[str, object]],
    payout_concentration: dict[str, dict[str, object]],
    preset_guide_analysis: dict[str, dict[str, object]],
    preset_extended: dict[str, dict[str, object]],
    purchased_frames: dict[str, pd.DataFrame],
) -> None:
    from vanguard.analysis.guide_backtest_metrics import (
        build_equity_curve_jpy,
        compute_advanced_risk_metrics,
        compute_rolling_roi_metrics,
        summarize_skip_reason_roi,
    )
    from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
    from vanguard.analysis.standard_v3_backtest_review import (
        _payout_concentration,
        _preset_guide_analysis,
        _skip_metrics,
    )
    from vanguard.analysis.standard_v3_longterm_comparison import build_extended_preset_metrics

    params = spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    n_bet = int(purchased["race_id"].nunique()) if not purchased.empty and "race_id" in purchased.columns else 0
    skip_block = _skip_metrics(
        n_bet_races=n_bet,
        oof_race_count=oof_total,
        skipped_df=skipped,
        audit_counters=audit_counters,
    )
    skip_block["by_skip_reason"] = summarize_skip_reason_roi(skipped)
    skip_metrics[slot_key] = skip_block
    payout_concentration[slot_key] = _payout_concentration(purchased)
    preset_guide_analysis[slot_key] = _preset_guide_analysis(purchased=purchased, skipped=skipped)

    metrics = build_extended_preset_metrics(
        spec=spec,
        tickets=purchased,
        race_budget_jpy=race_budget,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_total,
        oof_race_counts=oof_counts,
        selector_mode=str(params.single_race_selector_mode),
    )
    metrics["key"] = slot_key
    metrics["label"] = slot_label
    if profile_id is not None:
        metrics["profile_id"] = profile_id
    presets_out.append(metrics)
    preset_extended[slot_key] = {
        "risk_advanced": compute_advanced_risk_metrics(
            purchased,
            total_profit=as_int(metrics.get("total_profit")),
            max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
        ),
        "rolling_roi": compute_rolling_roi_metrics(purchased),
        "equity_curve": build_equity_curve_jpy(purchased),
    }
    purchased_frames[slot_key] = purchased

    if isinstance(metrics.get("by_window"), dict):
        by_window_metrics = as_dict(metrics.get("by_window"))
        for wk, wm in by_window_metrics.items():
            if isinstance(wm, dict):
                row = as_dict(wm)
                row["key"] = slot_key
                row["label"] = slot_label
                by_window_out.setdefault(str(wk), []).append(row)

    logger.info(
        "standard_preset_candidate_collect_done",
        preset=slot_key,
        roi=metrics.get("roi"),
        purchase_rate=metrics.get("purchase_rate"),
    )


def build_standard_preset_candidate_review_artifact(
    *,
    run: UnifiedQuadCollection,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    config: LongtermRunConfig | None = None,
) -> BacktestReviewArtifact:
    """6 候補比較の指南書拡張 artifact を構築する."""
    cfg = config or LongtermRunConfig()
    slot_labels = {s.key: s.label for s in STANDARD_PRESET_CANDIDATE_SLOTS}
    longterm: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "note": (
            "標準プリセット候補 6 系比較: v3.1 D6 · 保守 v1 · U0 標準/積極/勝負 · deploy PG-9 #7。"
            "同一 v2c OOF · 4961 レース · 2025-01-01〜2026-06-07 · 予算正規化 3000 円。"
            "deploy #7 は PG-9 MILP + 購入後ゲート。FPA014 原典 OOF (v3 deploy) とは異なる。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in run.resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": run.oof_counts,
        "oof_race_count_total": run.oof_total,
        "target_tickets_min": cfg.target_tickets_min,
        "target_tickets_max": cfg.target_tickets_max,
        "preset_keys": [s.key for s in STANDARD_PRESET_CANDIDATE_SLOTS],
        "preset_labels": slot_labels,
        "presets": run.presets_out,
        "by_window": run.by_window_out,
        "comparison": _multi_preset_comparison(run.presets_out),
    }

    oof_paths = tuple(run.resolved.values())
    model_base = compute_model_metrics_from_oof(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=run.resolved)
    cal_bins = [
        as_dict(item)
        for item in as_list(model_base.get("calibration_bins"))
        if isinstance(model_base, dict) and isinstance(item, dict)
    ]
    ece = _compute_ece_from_calibration_bins(cal_bins)

    return cast(
        BacktestReviewArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach_version": REVIEW_APPROACH_VERSION,
            "guide_reference": REPORTING_GUIDE_PATH,
            "longterm": longterm,
            "model_metrics": {
                "horse_level": model_base,
                "race_wise_auc": race_wise,
                "calibration_ece": ece,
                "oof_ranking": compute_oof_ranking_metrics(oof_paths=oof_paths),
            },
            "skip_metrics": run.skip_metrics,
            "payout_concentration": run.payout_concentration,
            "preset_guide_analysis": run.preset_guide_analysis,
            "preset_extended": run.preset_extended,
            "guide_comparison_stats": run.guide_comparison_stats,
            "guide_coverage": _guide_coverage_flags(),
            "unified": True,
            "column_order": [[s.key, s.label] for s in STANDARD_PRESET_CANDIDATE_SLOTS],
            "comparison_design": "F",
            "comparison_purpose": "standard_preset_candidate_performance_test",
            "lineup_mode": "standard_preset_candidates",
        },
    )


@dataclass(frozen=True)
class StandardPresetCandidateAuditConfig:
    """6 候補比較監査の実行設定."""

    performance_test_start: str = PERFORMANCE_TEST_START
    performance_test_end: str = PERFORMANCE_TEST_END
    params_toml: Path = DEFAULT_PARAMS_TOML
    oof_path: Path = Path(
        "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
        "/oof_predictions_full.csv"
    )
    standard_params_toml: Path = DEFAULT_STANDARD_REOPT_TOML
    normalize_budget_jpy: int = 3000
    max_races_per_window: int = 0
    review_date: str | None = None
    run_id: str | None = None
    review_id: str | None = None
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON
    pg9_trial_number: int = DEFAULT_PG9_TRIAL_NUMBER
    work_root: Path = DEFAULT_WORK_ROOT
    output_json: Path = DEFAULT_OUTPUT_JSON


def _resolve_review_id(cfg: StandardPresetCandidateAuditConfig) -> str:
    if cfg.review_id:
        return cfg.review_id
    date_part = cfg.review_date or datetime.now(tz=UTC).strftime("%Y%m%d")
    run_id = cfg.run_id or "standard_preset_candidate_4961"
    return f"{date_part}_standard_preset_candidate_comparison_{run_id}"


def build_standard_preset_candidate_audit_artifact(
    *,
    cfg: StandardPresetCandidateAuditConfig | None = None,
) -> tuple[BacktestReviewArtifact, dict[str, object]]:
    """6 候補比較の性能監査 artifact と coverage を返す."""
    audit_cfg = cfg or StandardPresetCandidateAuditConfig()
    perf_cfg = PerformanceAuditConfig(
        performance_test_start=audit_cfg.performance_test_start,
        performance_test_end=audit_cfg.performance_test_end,
        params_toml=audit_cfg.params_toml,
        oof_path=audit_cfg.oof_path,
        normalize_budget_jpy=audit_cfg.normalize_budget_jpy,
        max_races_per_window=audit_cfg.max_races_per_window,
        lineup_mode="legacy_five",
    )
    _oof_df, coverage = load_performance_audit_oof(perf_cfg)
    tmp_root = Path(f"artifacts/baseline_phase_t/standard_preset_candidate_audit_{EVAL_WINDOW_KEY}")
    eval_paths = write_eval_set_oof_window(_oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/standard_preset_candidate_audit_{EVAL_WINDOW_KEY}"),
    )
    run_cfg = LongtermRunConfig(
        params_toml=audit_cfg.params_toml,
        normalize_budget_jpy=audit_cfg.normalize_budget_jpy,
        max_races_per_window=audit_cfg.max_races_per_window,
    )
    run = collect_standard_preset_candidate_run(
        eval_paths=eval_paths,
        params_toml=audit_cfg.params_toml,
        standard_params_toml=audit_cfg.standard_params_toml,
        settlement_supplements=supplements,
        config=run_cfg,
        oof_path=audit_cfg.oof_path,
        pg9_optuna_json=audit_cfg.pg9_optuna_json,
        pg9_trial_number=audit_cfg.pg9_trial_number,
        work_root=audit_cfg.work_root,
    )
    artifact = build_standard_preset_candidate_review_artifact(
        run=run,
        params_toml=audit_cfg.params_toml,
        config=run_cfg,
    )
    artifact_dict: dict[str, object] = dict(artifact)
    artifact_dict["comparison_type"] = "preset_performance_audit"
    artifact_dict["performance_audit"] = {
        "purpose": "standard_preset_candidate_performance_test",
        "comparison_type": "preset_performance_audit",
        "lineup_mode": "standard_preset_candidates",
        "performance_test_period": f"{audit_cfg.performance_test_start}--{audit_cfg.performance_test_end}",
        "sealed_test_period": None,
        "post_result_config_change_forbidden": True,
        "coverage": coverage,
        "oof_contract": "v2c_calibrated_unified",
        "deploy_pg9_note": (
            "deploy #7 は v2c OOF 上で PG-9 MILP+ゲート を再実行。"
            "FPA014 原典 (v3 deploy OOF) 数値とは一致しない場合がある。"
        ),
    }
    race_count = as_int(coverage.get("race_count")) or 0
    artifact_dict["period_breakdown"] = build_period_breakdown(
        run.purchased_frames,
        oof_race_count=race_count,
        slots=STANDARD_PRESET_CANDIDATE_SLOTS,
    )
    return cast(BacktestReviewArtifact, artifact_dict), coverage


def run_standard_preset_candidate_comparison_audit(
    *,
    cfg: StandardPresetCandidateAuditConfig | None = None,
    output_root: Path = Path("docs/review"),
    skip_audit_export: bool = False,
) -> PerformanceAuditResult:
    """6 候補比較監査を実行し vNext-2 パッケージを出力する."""
    from vanguard.analysis.five_presets_performance_audit import PerformanceAuditResult

    audit_cfg = cfg or StandardPresetCandidateAuditConfig()
    review_id = _resolve_review_id(audit_cfg)
    command = format_standard_preset_candidate_audit_command(review_id=review_id)
    artifact, coverage = build_standard_preset_candidate_audit_artifact(cfg=audit_cfg)

    audit_cfg.output_json.parent.mkdir(parents=True, exist_ok=True)
    audit_cfg.output_json.write_text(
        __import__("json").dumps(artifact, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    if skip_audit_export:
        return PerformanceAuditResult(
            review_id=review_id,
            review_dir=output_root / review_id,
            artifact=artifact,
            stdout="",
            stderr="",
            command=command,
        )

    review_dir = output_root / review_id
    perf_cfg = PerformanceAuditConfig(
        performance_test_start=audit_cfg.performance_test_start,
        performance_test_end=audit_cfg.performance_test_end,
        params_toml=audit_cfg.params_toml,
        oof_path=audit_cfg.oof_path,
        normalize_budget_jpy=audit_cfg.normalize_budget_jpy,
        lineup_mode="legacy_five",
    )
    enriched = export_performance_audit_package(
        artifact=artifact,
        coverage=coverage,
        cfg=perf_cfg,
        review_dir=review_dir,
        review_id=review_id,
        command=command,
    )
    logger.info(
        "standard_preset_candidate_audit_complete",
        review_id=review_id,
        review_dir=str(review_dir),
        json_path=str(audit_cfg.output_json),
    )
    return PerformanceAuditResult(
        review_id=review_id,
        review_dir=review_dir,
        artifact=enriched,
        stdout="",
        stderr="",
        command=command,
    )
