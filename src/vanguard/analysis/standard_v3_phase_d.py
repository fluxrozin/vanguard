"""Phase D: v3.1 統合プロファイル (A5+A6) 長期 BT と採用ゲート評価."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import structlog

from vanguard.analysis.experimental_preset_candidate import CandidateTuningParams, sync_candidate_from_budget
from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML, resolve_oof_window_paths
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
from vanguard.analysis.standard_v3_ablation import (
    PhaseDId,
    V3AblationProfile,
    _a0_reproduction_check,
    _enrich_purchased_for_bands,
    _recovery_by_band,
    _virtual_recovery_from_skipped,
    build_ablation_run_metrics,
    build_v3_ablation_spec,
    collect_v3_ablation_audit_frames,
    collect_v3_ablation_tickets,
    resolve_v3_baseline_reference,
    run_ablation_profile,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig, count_oof_races_in_path

logger = structlog.get_logger()

APPROACH_VERSION = "standard_v3_phase_d_v1"

_D3_LOW_ODDS = frozenset({"〜3.0", "3.0〜5.0"})
_D3_WEAK_EV = frozenset({"1.10-1.25"})
DEFAULT_PHASE_D_IDS: tuple[PhaseDId, ...] = ("D0", "D1", "D2", "D3", "D4", "D5", "D6")

_D6_GATE_RELAX = replace(
    CandidateTuningParams.v3_defaults(),
    min_tickets_gate=3,
    min_total_expected_profit_jpy=400.0,
    objective_or_hit_weight=450.0,
)

PHASE_D_PROFILES: tuple[V3AblationProfile, ...] = (
    V3AblationProfile(
        ablation_id="D0",
        label="v3 現行再現",
        description="A0 と同一 (v3_defaults ベースライン)",
        priority="必須",
    ),
    V3AblationProfile(
        ablation_id="D1",
        label="低オッズ除外",
        description="A5 と同一 (〜3.0 / 3.0〜5.0 帯除外)",
        priority="必須",
        excluded_odds_bands=_D3_LOW_ODDS,
    ),
    V3AblationProfile(
        ablation_id="D2",
        label="EV 1.10-1.25 除外",
        description="A6 と同一 (弱 EV 帯除外)",
        priority="必須",
        excluded_ev_bands=_D3_WEAK_EV,
    ),
    V3AblationProfile(
        ablation_id="D3",
        label="v3.1 本命 (A5+A6)",
        description="低オッズ除外 + 弱 EV 帯除外の統合",
        priority="必須",
        excluded_odds_bands=_D3_LOW_ODDS,
        excluded_ev_bands=_D3_WEAK_EV,
    ),
    V3AblationProfile(
        ablation_id="D4",
        label="D3 + ワイド条件強化",
        description="統合フィルタ + ワイド min ERI 1.25",
        priority="高",
        bet_type_min_eri={"wide": 1.25},
        excluded_odds_bands=_D3_LOW_ODDS,
        excluded_ev_bands=_D3_WEAK_EV,
    ),
    V3AblationProfile(
        ablation_id="D5",
        label="D3 + 馬単維持優先",
        description="統合フィルタ + ワイド除外 (馬単/単勝/馬連のみ)",
        priority="高",
        allowed_bet_types=frozenset({"exacta", "win", "quinella"}),
        excluded_odds_bands=_D3_LOW_ODDS,
        excluded_ev_bands=_D3_WEAK_EV,
    ),
    V3AblationProfile(
        ablation_id="D6",
        label="D3 + gate 微緩和",
        description="統合フィルタ + min_tickets=3 / profit=400 / or_hit=450",
        priority="必須",
        tuning_override=_D6_GATE_RELAX,
        excluded_odds_bands=_D3_LOW_ODDS,
        excluded_ev_bands=_D3_WEAK_EV,
    ),
)


class PhaseDBatchArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    oof_race_counts: dict[str, int]
    oof_race_count_total: int
    baseline_v3_reference: dict[str, float | int | str]
    phase_a_reference: dict[str, object]
    runs: list[dict[str, object]]
    d0_reproduction_check: dict[str, object]
    adoption_gates: dict[str, object]
    recommended_v31_profile_id: str | None


def get_phase_d_profile(profile_id: PhaseDId | str) -> V3AblationProfile:
    for profile in PHASE_D_PROFILES:
        if profile.ablation_id == profile_id:
            return profile
    msg = f"未知の Phase D ID: {profile_id}"
    raise KeyError(msg)


def _metric_float(run: dict[str, object], key: str) -> float | None:
    value = run.get(key)
    if value is None:
        return None
    return float(as_float(value))


def evaluate_v31_adoption_gates(
    *,
    runs: list[dict[str, object]],
    a0_run: dict[str, object],
    a5_reference: dict[str, object] | None = None,
) -> dict[str, object]:
    """v3.1 候補の採用ゲートを評価する."""
    a0_roi = _metric_float(a0_run, "roi")
    a0_profit = _metric_float(a0_run, "total_profit")
    a0_dd = _metric_float(a0_run, "max_drawdown")
    a0_purchase = _metric_float(a0_run, "purchase_rate")
    a5_roi = _metric_float(a5_reference or {}, "roi") if a5_reference else None
    a5_profit = _metric_float(a5_reference or {}, "total_profit") if a5_reference else None

    evaluations: list[dict[str, object]] = []
    for run in runs:
        profile_id = str(run.get("ablation_id", ""))
        if not profile_id.startswith("D"):
            continue
        roi = _metric_float(run, "roi")
        profit = _metric_float(run, "total_profit")
        purchase = _metric_float(run, "purchase_rate")
        dd = _metric_float(run, "max_drawdown")
        roi_pct = (roi or 0.0) * 100.0 if roi is not None else None

        beats_a0_roi = roi is not None and a0_roi is not None and roi > a0_roi
        beats_a0_profit = profit is not None and a0_profit is not None and profit > a0_profit
        dd_ok = dd is not None and a0_dd is not None and dd >= a0_dd
        roi_min_105 = roi_pct is not None and roi_pct >= 105.0
        purchase_ok = purchase is not None and purchase >= 0.03
        purchase_strict = purchase is not None and purchase < 0.03
        beats_a5 = (
            a5_roi is not None
            and a5_profit is not None
            and roi is not None
            and profit is not None
            and roi >= a5_roi
            and profit >= a5_profit
        )

        standard_candidate = bool(beats_a0_roi and beats_a0_profit and dd_ok and purchase_ok)
        ideal_candidate = bool(standard_candidate and roi_min_105 and beats_a5)

        evaluations.append(
            {
                "profile_id": profile_id,
                "roi_pct": roi_pct,
                "total_profit": profit,
                "purchase_rate": purchase,
                "max_drawdown": dd,
                "beats_a0_roi": beats_a0_roi,
                "beats_a0_profit": beats_a0_profit,
                "dd_not_worse_than_a0": dd_ok,
                "roi_at_least_105pct": roi_min_105,
                "purchase_rate_at_least_3pct": purchase_ok,
                "strict_select_only": purchase_strict,
                "beats_a5_reference": beats_a5 if a5_reference else None,
                "v31_standard_candidate": standard_candidate,
                "v31_ideal_candidate": ideal_candidate,
            }
        )

    ranked = sorted(
        [e for e in evaluations if e.get("v31_standard_candidate")],
        key=lambda item: (
            float(item.get("total_profit") or 0.0),
            float(item.get("roi_pct") or 0.0),
        ),
        reverse=True,
    )
    recommended = str(ranked[0]["profile_id"]) if ranked else None

    return {
        "a0_baseline": {
            "roi_pct": (a0_roi or 0.0) * 100.0 if a0_roi is not None else None,
            "total_profit": a0_profit,
            "purchase_rate": a0_purchase,
            "max_drawdown": a0_dd,
        },
        "a5_reference": a5_reference,
        "profile_evaluations": evaluations,
        "recommended_v31_profile_id": recommended,
        "note": (
            "v31_standard_candidate: A0 超え (ROI/利益) + DD 悪化なし + 購入率>=3%。"
            "strict_select_only は購入率<3% の厳選候補。"
        ),
    }


def build_phase_d_batch_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    profile_ids: tuple[PhaseDId, ...] | None = None,
    a5_reference: dict[str, object] | None = None,
) -> PhaseDBatchArtifact:
    """Phase D (D0-D6) 長期 BT バッチ artifact を生成する."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    ids = profile_ids or DEFAULT_PHASE_D_IDS
    runs: list[dict[str, object]] = []
    for profile_id in ids:
        profile = get_phase_d_profile(profile_id)
        runs.append(
            run_ablation_profile(
                profile=profile,
                window_to_path=resolved,
                base_params=base_params,
                settlement_supplements=settlement_supplements,
                cfg=cfg,
            )
        )

    d0 = next((r for r in runs if r.get("ablation_id") == "D0"), {})
    baseline_ref = resolve_v3_baseline_reference()
    if a5_reference is None:
        a5_reference = {
            "ablation_id": "A5",
            "roi": 1.134,
            "total_profit": 46950,
            "purchase_rate": 0.034,
            "note": "Phase A batch 正本 (standard_v3_ablation_batch_20260602.json)",
        }

    gates = evaluate_v31_adoption_gates(runs=runs, a0_run=d0, a5_reference=a5_reference)
    recommended_raw = gates.get("recommended_v31_profile_id")
    recommended_id = str(recommended_raw) if recommended_raw else None

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v3_phase_d",
        "approach_version": APPROACH_VERSION,
        "note": (
            "Phase D: v3.1 統合プロファイル長期 BT。"
            "selector=greedy + enforce_tactic_gates=True。"
            "D3/D6 を本命候補として adoption_gates で評価。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": {k: count_oof_races_in_path(p) for k, p in resolved.items()},
        "oof_race_count_total": sum(count_oof_races_in_path(p) for p in resolved.values()),
        "baseline_v3_reference": {
            **baseline_ref,
            "note": "standard_v3_longterm_comparison_20260602.json 正本",
        },
        "phase_a_reference": {
            "artifact": "artifacts/monitoring/standard_v3_ablation_batch_20260602.json",
            "a5_roi_pct": 113.4,
            "a6_roi_pct": 106.6,
        },
        "runs": runs,
        "d0_reproduction_check": _a0_reproduction_check(d0, baseline_ref),
        "adoption_gates": gates,
        "recommended_v31_profile_id": recommended_id,
    }


def save_phase_d_batch_artifact(artifact: PhaseDBatchArtifact, path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_v31_filtered_matrix_cell(
    *,
    profile: V3AblationProfile,
    selector_mode: Literal["greedy", "milp"],
    enforce_tactic_gates: bool,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> dict[str, object]:
    """v3.1 プロファイル + selector 1 セルを実行する."""
    spec = build_v3_ablation_spec(
        profile=profile,
        selector_mode=selector_mode,
        enforce_tactic_gates=enforce_tactic_gates,
    )
    params = spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in window_to_path.items()}
    oof_total = sum(oof_counts.values())

    cell_id = f"v31_{selector_mode}"
    logger.info(
        "v3.1 selector セル開始",
        cell_id=cell_id,
        profile_id=profile.ablation_id,
        selector_mode=selector_mode,
        enforce_tactic_gates=enforce_tactic_gates,
    )
    tickets = collect_v3_ablation_tickets(
        profile=profile,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
        spec=spec,
    )
    purchased_audit, skipped_audit = collect_v3_ablation_audit_frames(
        profile=profile,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
        spec=spec,
    )
    metrics = build_ablation_run_metrics(
        profile=profile,
        tickets=tickets,
        purchased_audit=purchased_audit,
        skipped_audit=skipped_audit,
        spec=spec,
        race_budget_jpy=race_budget,
        oof_race_count_total=oof_total,
        oof_race_counts=oof_counts,
        selector_mode=str(params.single_race_selector_mode),
        cfg=cfg,
    )
    n_bet_races = int(as_float(metrics.get("n_bet_races"))) if metrics.get("available") else 0
    skipped_races = max(oof_total - n_bet_races, 0)
    virtual = _virtual_recovery_from_skipped(skipped_audit)
    purchased_bands = _enrich_purchased_for_bands(purchased_audit if not purchased_audit.empty else tickets)
    logger.info(
        "v3.1 selector セル完了",
        cell_id=cell_id,
        roi=metrics.get("roi"),
        purchase_rate=metrics.get("purchase_rate"),
    )
    return {
        **metrics,
        "matrix_cell_id": cell_id,
        "matrix_cell_label": f"v3.1 ({profile.ablation_id}) + {selector_mode}",
        "v31_profile_id": profile.ablation_id,
        "configured_selector_mode": selector_mode,
        "enforce_tactic_gates": enforce_tactic_gates,
        "skip_metrics": {
            "skipped_races": skipped_races,
            "skip_rate": float(skipped_races / oof_total) if oof_total > 0 else 0.0,
            "virtual_skipped_executable": virtual,
        },
        "guide_bands": {
            "ev_band_purchased": _recovery_by_band(purchased_bands, "ev_band"),
            "odds_band_purchased": _recovery_by_band(purchased_bands, "odds_band"),
            "ev_band_skipped_executable": _recovery_by_band(skipped_audit, "ev_band"),
        },
    }


V31MatrixCellId = Literal["std_milp", "std_greedy", "v31_greedy", "v31_milp"]


class V31SelectorMatrixArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    v31_profile_id: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    oof_race_counts: dict[str, int]
    oof_race_count_total: int
    cells: list[dict[str, object]]
    milp_adoption: dict[str, object]


def build_v31_selector_matrix_artifact(
    *,
    v31_profile: V3AblationProfile,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    cell_ids: tuple[V31MatrixCellId, ...] | None = None,
) -> V31SelectorMatrixArtifact:
    """v3.1 プロファイルの 4 セル selector 分解 artifact を生成する."""
    from vanguard.analysis.standard_v3_selector_matrix import get_matrix_cell, run_matrix_cell

    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    ids = cell_ids or ("std_milp", "std_greedy", "v31_greedy", "v31_milp")
    cells: list[dict[str, object]] = []
    for cell_id in ids:
        if cell_id in ("std_milp", "std_greedy"):
            cells.append(
                run_matrix_cell(
                    cell=get_matrix_cell(cell_id),
                    window_to_path=resolved,
                    base_params=base_params,
                    settlement_supplements=settlement_supplements,
                    cfg=cfg,
                )
            )
        elif cell_id == "v31_greedy":
            cells.append(
                run_v31_filtered_matrix_cell(
                    profile=v31_profile,
                    selector_mode="greedy",
                    enforce_tactic_gates=True,
                    window_to_path=resolved,
                    base_params=base_params,
                    settlement_supplements=settlement_supplements,
                    cfg=cfg,
                )
            )
        elif cell_id == "v31_milp":
            cells.append(
                run_v31_filtered_matrix_cell(
                    profile=v31_profile,
                    selector_mode="milp",
                    enforce_tactic_gates=False,
                    window_to_path=resolved,
                    base_params=base_params,
                    settlement_supplements=settlement_supplements,
                    cfg=cfg,
                )
            )

    v31_milp = next((c for c in cells if c.get("matrix_cell_id") == "v31_milp"), {})
    milp_roi = _metric_float(v31_milp, "roi")
    milp_profit = _metric_float(v31_milp, "total_profit")

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v31_selector_matrix",
        "approach_version": APPROACH_VERSION,
        "note": ("v3.1 統合プロファイルの 4 セル分解。v31_milp が ROI>=100% で初めて本番標準候補。"),
        "v31_profile_id": str(v31_profile.ablation_id),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": {k: count_oof_races_in_path(p) for k, p in resolved.items()},
        "oof_race_count_total": sum(count_oof_races_in_path(p) for p in resolved.values()),
        "cells": cells,
        "milp_adoption": {
            "v31_milp_roi_pct": (milp_roi or 0.0) * 100.0 if milp_roi is not None else None,
            "v31_milp_total_profit": milp_profit,
            "production_standard_candidate": milp_roi is not None and milp_roi >= 1.0,
            "production_standard_ideal": milp_roi is not None and milp_roi >= 1.05,
        },
    }


def save_v31_selector_matrix_artifact(artifact: V31SelectorMatrixArtifact, path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
