"""U4 本番 3 戦術 + 試験 2 戦術 (堅実 · 機会最大) の長期性能監査."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import (
    COMPARISON_TYPE,
    EVAL_WINDOW_KEY,
    PerformanceAuditConfig,
    PerformanceAuditResult,
    _ensure_fresh_settlement_supplements,
    build_period_breakdown,
    export_performance_audit_package,
    load_performance_audit_oof,
)
from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.guide_comparison_statistics import HOLDOUT_PROXY_WINDOW_DEFAULT
from vanguard.analysis.object_coercion import as_dict, as_int, as_list
from vanguard.analysis.performance_dashboard_perf4 import compute_model_metrics_from_oof
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.portfolio_simulator import PortfolioParams
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec
from vanguard.analysis.pro_preset_quint_backtest_review import (
    REPORTING_GUIDE_PATH,
    REVIEW_APPROACH_VERSION,
)
from vanguard.analysis.stage1_deploy_preset_participation_alignment import PRESET_UI_LABELS
from vanguard.analysis.standard_preset_candidate_comparison_audit import _append_slot_metrics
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
    _multi_preset_comparison,
    build_unified_longterm_artifact,
)
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRESET_VERSION_BY_KEY,
    U4_PRODUCTION_LINEUP_SLOTS,
    AuditLineupSlot,
    _collect_u4_slot_frames,
)

if TYPE_CHECKING:
    from vanguard.analysis.stage1_deploy_remediation import DeployRemediationConfig

logger = structlog.get_logger()

APPROACH = "u4_plus_trial_presets_performance_audit"
APPROACH_VERSION = "u4_plus_trial_presets_v1"
PACKAGE_VERSION = "pro_tactic_u4_plus_trial_v1"
PROMOTION_REFERENCE = "stage1_preset_trial_manifest"
HOLDOUT_PROXY_WINDOW = HOLDOUT_PROXY_WINDOW_DEFAULT

# 封印テストは未開封。性能監査後に確保する未使用期間の設計正本。
SEALED_TEST_DESIGN: dict[str, object] = {
    "status": "not_opened",
    "configured_period": None,
    "planned_period": "2026-07-01--TBD",
    "prerequisite": "全候補系・設定 hash・採用候補の固定後に 1 回だけ開封",
    "rationale": ("本監査は performance_test 期間の eval 窓を比較に使用済み。真の封印は未開封データ確保後に実施する。"),
    "holdout_proxy_note": f"{HOLDOUT_PROXY_WINDOW} は感度参考のみ(封印代替禁止)",
}

U4_PLUS_TRIAL_PRESET_VERSION_BY_KEY: dict[str, str] = {
    **U4_PRESET_VERSION_BY_KEY,
    "steady": "steady_trial_v1",
    "l4_participation": "l4_gate7d_focus69_hybrid_v1",
}

U4_PLUS_TRIAL_SLOTS: tuple[AuditLineupSlot, ...] = (
    *U4_PRODUCTION_LINEUP_SLOTS,
    AuditLineupSlot(
        key="steady",
        label="堅実",
        preset_version=U4_PLUS_TRIAL_PRESET_VERSION_BY_KEY["steady"],
        pro_race_tactic="steady",
        selector_id="milp_portfolio_selector",
    ),
    AuditLineupSlot(
        key="l4_participation",
        label=PRESET_UI_LABELS["l4_participation"],
        preset_version=U4_PLUS_TRIAL_PRESET_VERSION_BY_KEY["l4_participation"],
        pro_race_tactic="l4_participation",
        selector_id="milp_portfolio_selector",
    ),
)


def _collect_steady_slot_frames(
    *,
    window_to_path: dict[str, Path],
    params_toml: Path,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
    remediation: DeployRemediationConfig | None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """堅実試験スロットの購入 DataFrame を返す."""
    from vanguard.analysis.phase_t_u4_focus_design_v31 import RACE_BUDGET_JPY
    from vanguard.analysis.stage1_deploy_preset_participation_alignment import (
        collect_standard_purchased_with_participation,
        standard_spec_with_participation,
    )
    from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config
    from vanguard.analysis.stage1_preset_trial_observation import steady_trial_bt_psych_profile
    from vanguard.services.preset_trial_runtime import load_trial_manifest

    manifest = load_trial_manifest()
    trial_presets = cast(dict[str, object], manifest["trial_presets"])
    steady_block = cast(dict[str, object], trial_presets["steady"])
    remediation_path = Path(str(steady_block["milp_remediation_path"]))
    remediation_cfg = remediation or load_deploy_remediation_config(remediation_path)
    if remediation_cfg.standard is None:
        msg = f"堅実 remediation.standard が無い: {remediation_path}"
        raise ValueError(msg)
    psych = steady_trial_bt_psych_profile(steady_block)
    spec = standard_spec_with_participation(
        remediation_cfg.standard,
        standard_psych_profile=psych,
        force_milp=False,
    )
    normalize = cfg.normalize_budget_jpy if cfg.normalize_budget_jpy is not None else RACE_BUDGET_JPY
    supplements = settlement_supplements or {}
    purchased = collect_standard_purchased_with_participation(
        remediation_cfg.standard,
        eval_paths=window_to_path,
        supplements=supplements,
        params_toml=params_toml,
        normalize_budget_jpy=normalize,
        max_races_per_window=cfg.max_races_per_window,
        standard_psych_profile=psych,
        force_milp=False,
    )
    return purchased, pd.DataFrame(), {}, spec


def resolve_holdout_proxy_oof_path(*, oof_path: Path = V2C_CALIBRATED_OOF) -> Path:
    """v2c 正本と同ディレクトリの後半窓 OOF を返す."""
    candidate = oof_path.parent / f"oof_predictions_eval_{HOLDOUT_PROXY_WINDOW}.csv"
    if not candidate.is_file():
        msg = f"後半窓 OOF が無い: {candidate}"
        raise FileNotFoundError(msg)
    return candidate


def _normalize_l4_window_column(purchased: pd.DataFrame) -> pd.DataFrame:
    """L4 MILP キャッシュの window 名を性能監査窓キーへ揃える."""
    if purchased.empty or "window" not in purchased.columns:
        return purchased
    out = purchased.copy()
    out["window"] = out["window"].astype(str).replace({"performance_audit": EVAL_WINDOW_KEY})
    return out


def _merge_orphan_performance_audit_window(
    by_window_out: dict[str, list[dict[str, object]]],
) -> None:
    """旧 window キー performance_audit を正本窓へ統合する."""
    orphan = by_window_out.pop("performance_audit", None)
    if not orphan:
        return
    by_window_out.setdefault(EVAL_WINDOW_KEY, []).extend(orphan)


def _collect_l4_participation_slot_frames(
    *,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """参戦 L4 試験スロットの購入 DataFrame を返す."""
    del window_to_path, base_params, settlement_supplements, cfg
    from vanguard.analysis.stage1_preset_trial_observation import _collect_l4_hybrid_gated_standard
    from vanguard.services.preset_trial_runtime import resolve_l4_participation_hybrid_json

    purchased = _normalize_l4_window_column(
        _collect_l4_hybrid_gated_standard(
            l4_hybrid_json=resolve_l4_participation_hybrid_json(),
        ),
    )
    spec = ExperimentPresetRunSpec(
        key="l4_participation",
        label=PRESET_UI_LABELS["l4_participation"],
        pro_race_tactic="l4_participation",
        resolve_params=lambda params: params,
    )
    return purchased, pd.DataFrame(), {}, spec


def _collect_u4_plus_trial_slot_frames(
    slot: AuditLineupSlot,
    *,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
    remediation: DeployRemediationConfig | None,
    params_toml: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int], ExperimentPresetRunSpec]:
    """U4 本番 3 + 試験 2 のスロット 1 件分を収集する."""
    if slot.key == "standard":
        return _collect_steady_slot_frames(
            window_to_path=window_to_path,
            params_toml=params_toml,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
            remediation=remediation,
        )
    if slot.key == "steady":
        return _collect_steady_slot_frames(
            window_to_path=window_to_path,
            params_toml=params_toml,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
            remediation=remediation,
        )
    if slot.key == "l4_participation":
        return _collect_l4_participation_slot_frames(
            window_to_path=window_to_path,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
        )
    return _collect_u4_slot_frames(
        slot,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
        remediation=remediation,
    )


def append_holdout_proxy_window_metrics(
    *,
    slots: Sequence[AuditLineupSlot],
    by_window_out: dict[str, list[dict[str, object]]],
    params_toml: Path,
    base_params: PortfolioParams,
    cfg: LongtermRunConfig,
    remediation: DeployRemediationConfig | None,
    holdout_oof_path: Path | None = None,
) -> dict[str, object]:
    """後半窓 2024_2025 の感度参考メトリクスを by_window に追記する (封印代替ではない)."""
    from vanguard.analysis.standard_v3_longterm_comparison import count_oof_races_in_path

    holdout_path = holdout_oof_path or resolve_holdout_proxy_oof_path()
    holdout_windows = {HOLDOUT_PROXY_WINDOW: holdout_path}
    oof_count = count_oof_races_in_path(holdout_path)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=holdout_windows,
        settlement_dir=Path(f"artifacts/settlement_supplements/u4_plus_trial_holdout_{HOLDOUT_PROXY_WINDOW}"),
    )
    by_window_out.setdefault(HOLDOUT_PROXY_WINDOW, [])
    presets_stub: list[dict[str, object]] = []
    skip_stub: dict[str, dict[str, object]] = {}
    payout_stub: dict[str, dict[str, object]] = {}
    guide_stub: dict[str, dict[str, object]] = {}
    extended_stub: dict[str, dict[str, object]] = {}
    frames_stub: dict[str, pd.DataFrame] = {}
    l4_skipped = False

    for slot in slots:
        if slot.key == "l4_participation":
            by_window_out[HOLDOUT_PROXY_WINDOW].append(
                {
                    "key": slot.key,
                    "label": slot.label,
                    "available": False,
                    "reason": "L4 MILP キャッシュは性能監査窓のみ。後半窓 BT は未実施。",
                    "roi": None,
                    "total_profit": None,
                    "purchase_rate": None,
                    "n_bet_races": 0,
                    "oof_race_count": oof_count,
                },
            )
            l4_skipped = True
            continue
        logger.info("後半窓 BT 開始", preset=slot.key, window=HOLDOUT_PROXY_WINDOW)
        purchased, skipped, audit_counters, spec = _collect_u4_plus_trial_slot_frames(
            slot,
            window_to_path=holdout_windows,
            base_params=base_params,
            settlement_supplements=supplements,
            cfg=cfg,
            remediation=remediation,
            params_toml=params_toml,
        )
        _append_slot_metrics(
            slot_key=slot.key,
            slot_label=slot.label,
            profile_id=None,
            purchased=purchased,
            skipped=skipped,
            audit_counters=audit_counters,
            spec=spec,
            base_params=base_params,
            cfg=cfg,
            oof_total=oof_count,
            oof_counts={HOLDOUT_PROXY_WINDOW: oof_count},
            presets_out=presets_stub,
            by_window_out=by_window_out,
            skip_metrics=skip_stub,
            payout_concentration=payout_stub,
            preset_guide_analysis=guide_stub,
            preset_extended=extended_stub,
            purchased_frames=frames_stub,
        )

    return {
        "proxy_window": HOLDOUT_PROXY_WINDOW,
        "oof_race_count": oof_count,
        "oof_path": str(holdout_path),
        "preset_count": len(slots) - (1 if l4_skipped else 0),
        "l4_holdout_skipped": l4_skipped,
        "is_sealed_substitute": False,
    }


def collect_u4_plus_trial_audit_run(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    base_params: PortfolioParams | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    slots: Sequence[AuditLineupSlot] = U4_PLUS_TRIAL_SLOTS,
    remediation: DeployRemediationConfig | None = None,
) -> UnifiedQuadCollection:
    """U4 本番 3 + 試験 2 の購入・指標を 4961 窓で収集する."""
    from vanguard.analysis.guide_comparison_statistics import build_guide_comparison_statistics
    from vanguard.analysis.portfolio_simulator import load_params_from_toml
    from vanguard.analysis.standard_v3_longterm_comparison import count_oof_races_in_path
    from vanguard.analysis.u4_production_lineup_audit import resolve_oof_window_paths

    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if base_params is None:
        if not params_toml.is_file():
            msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
            raise FileNotFoundError(msg)
        base_params = load_params_from_toml(params_toml)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in resolved.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}
    skip_metrics: dict[str, dict[str, object]] = {}
    payout_concentration: dict[str, dict[str, object]] = {}
    preset_guide_analysis: dict[str, dict[str, object]] = {}
    preset_extended: dict[str, dict[str, object]] = {}
    purchased_frames: dict[str, pd.DataFrame] = {}

    for slot in slots:
        logger.info("U4+試験 BT 開始", preset=slot.key)
        purchased, skipped, audit_counters, spec = _collect_u4_plus_trial_slot_frames(
            slot,
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            cfg=cfg,
            remediation=remediation,
            params_toml=params_toml,
        )
        _append_slot_metrics(
            slot_key=slot.key,
            slot_label=slot.label,
            profile_id=None,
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

    _merge_orphan_performance_audit_window(by_window_out)
    append_holdout_proxy_window_metrics(
        slots=slots,
        by_window_out=by_window_out,
        params_toml=params_toml,
        base_params=base_params,
        cfg=cfg,
        remediation=remediation,
    )
    slot_labels = {s.key: s.label for s in slots}
    guide_comparison_stats = dict(
        build_guide_comparison_statistics(
            purchased_frames,
            slot_labels=slot_labels,
            by_window=by_window_out,
        )
    )
    sealed_block = as_dict(guide_comparison_stats.get("sealed_test"))
    sealed_block["design"] = dict(SEALED_TEST_DESIGN)
    guide_comparison_stats["sealed_test"] = sealed_block
    return UnifiedQuadCollection(
        resolved=resolved,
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


def build_u4_plus_trial_backtest_review_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    remediation: DeployRemediationConfig | None = None,
) -> BacktestReviewArtifact:
    """U4 本番 3 + 試験 2 の指南書拡張 artifact を構築する."""
    cfg = config or LongtermRunConfig()
    unified_slots = tuple(UnifiedPresetSlot(key=s.key, label=s.label, kind="experiment") for s in U4_PLUS_TRIAL_SLOTS)
    run = collect_u4_plus_trial_audit_run(
        window_to_path=window_to_path,
        params_toml=params_toml,
        settlement_supplements=settlement_supplements,
        config=cfg,
        remediation=remediation,
    )
    longterm = build_unified_longterm_artifact(
        collection=run,
        params_toml=params_toml,
        config=cfg,
        slots=unified_slots,
        note=(
            "U4 本番 3 + 試験 2: 標準 · 利益最大 · 別券種 · 堅実 · "
            f"{PRESET_UI_LABELS['l4_participation']}。"
            "同一 v2c OOF · 4961 レース · 予算正規化 3000 円。"
            "堅実は trial_presets.steady (psych off · participation MILP)。"
            f"{PRESET_UI_LABELS['l4_participation']} は gate7d focus69 hybrid combo + 購入後ゲート。"
            "比較設計 F: 系全体比較。試験 2 枠は本番採用対象外。"
        ),
    )
    longterm["approach"] = APPROACH
    longterm["approach_version"] = APPROACH_VERSION
    longterm["comparison"] = _multi_preset_comparison(run.presets_out)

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
            "column_order": [[slot.key, slot.label] for slot in U4_PLUS_TRIAL_SLOTS],
            "comparison_design": "F",
            "comparison_purpose": "U4 本番 3 + 試験 2 性能監査",
            "lineup_mode": "u4_plus_trial",
        },
    )


def format_u4_plus_trial_audit_command(*, review_id: str) -> str:
    """5 戦術比較監査の再現コマンド正本を返す."""
    return f"uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id {review_id}"


def build_u4_plus_trial_performance_audit_artifact(
    *,
    cfg: PerformanceAuditConfig | None = None,
) -> tuple[BacktestReviewArtifact, dict[str, object]]:
    """5 戦術比較の性能監査 artifact と coverage を返す."""
    audit_cfg = cfg or PerformanceAuditConfig(lineup_mode="u4_plus_trial")
    oof_df, coverage = load_performance_audit_oof(audit_cfg)

    remediation = None
    if audit_cfg.remediation_config_path is not None:
        from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config

        remediation = load_deploy_remediation_config(audit_cfg.remediation_config_path)

    tmp_root = Path(f"artifacts/baseline_phase_t/u4_plus_trial_performance_audit_{EVAL_WINDOW_KEY}")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/u4_plus_trial_performance_audit_{EVAL_WINDOW_KEY}"),
    )
    run_cfg = LongtermRunConfig(
        params_toml=audit_cfg.params_toml,
        normalize_budget_jpy=audit_cfg.normalize_budget_jpy,
        max_races_per_window=audit_cfg.max_races_per_window,
    )
    artifact_out = build_u4_plus_trial_backtest_review_artifact(
        window_to_path=eval_paths,
        params_toml=audit_cfg.params_toml,
        settlement_supplements=supplements,
        config=run_cfg,
        remediation=remediation,
    )
    artifact: dict[str, object] = dict(artifact_out)
    artifact["comparison_design"] = "F"
    artifact["comparison_type"] = COMPARISON_TYPE
    artifact["lineup_mode"] = "u4_plus_trial"
    artifact["performance_audit"] = {
        "purpose": "u4_plus_trial_preset_performance_test",
        "comparison_type": COMPARISON_TYPE,
        "lineup_mode": "u4_plus_trial",
        "performance_test_period": f"{audit_cfg.performance_test_start}--{audit_cfg.performance_test_end}",
        "sealed_test_period": audit_cfg.sealed_test_period,
        "sealed_test_design": dict(SEALED_TEST_DESIGN),
        "post_result_config_change_forbidden": True,
        "coverage": coverage,
        "trial_presets_note": f"堅実 · {PRESET_UI_LABELS['l4_participation']} は trial_presets · 本番採用対象外",
    }
    run = collect_u4_plus_trial_audit_run(
        window_to_path=eval_paths,
        params_toml=audit_cfg.params_toml,
        settlement_supplements=supplements,
        config=run_cfg,
        remediation=remediation,
    )
    race_count = as_int(coverage.get("race_count")) or 0
    artifact["period_breakdown"] = build_period_breakdown(
        run.purchased_frames,
        oof_race_count=race_count,
        slots=U4_PLUS_TRIAL_SLOTS,
    )
    return cast(BacktestReviewArtifact, artifact), coverage


def run_u4_plus_trial_presets_performance_audit(
    *,
    cfg: PerformanceAuditConfig | None = None,
    output_root: Path = Path("docs/review"),
    review_id: str | None = None,
) -> PerformanceAuditResult:
    """5 戦術比較性能監査を実行し vNext-2 パッケージを出力する."""
    audit_cfg = cfg or PerformanceAuditConfig(lineup_mode="u4_plus_trial")
    date_part = audit_cfg.review_date or datetime.now(tz=UTC).strftime("%Y%m%d")
    run_suffix = audit_cfg.run_id or "fpa005"
    resolved_review_id = review_id or f"{date_part}_u4_plus_trial_presets_performance_audit_{run_suffix}"
    command = format_u4_plus_trial_audit_command(review_id=resolved_review_id)
    artifact, coverage = build_u4_plus_trial_performance_audit_artifact(cfg=audit_cfg)
    review_dir = output_root / resolved_review_id
    enriched = export_performance_audit_package(
        artifact=artifact,
        coverage=coverage,
        cfg=audit_cfg,
        review_dir=review_dir,
        review_id=resolved_review_id,
        command=command,
    )
    logger.info(
        "u4_plus_trial_presets_audit_complete",
        review_id=resolved_review_id,
        review_dir=str(review_dir),
    )
    return PerformanceAuditResult(
        review_id=resolved_review_id,
        review_dir=review_dir,
        artifact=enriched,
        stdout="",
        stderr="",
        command=command,
    )
