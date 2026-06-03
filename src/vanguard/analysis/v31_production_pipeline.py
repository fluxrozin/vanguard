"""v3.1 本番パイプライン写像と experiment ↔ production parity 検証."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
    resolve_oof_window_paths,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
from vanguard.analysis.standard_v3_ablation import (
    build_ablation_run_metrics,
    collect_v3_ablation_audit_frames,
    collect_v3_ablation_tickets,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig, count_oof_races_in_path
from vanguard.analysis.v31_production_preset import (
    V31_FILTER_PIPELINE_STAGES,
    V31ProductionPresetKey,
    build_v31_experiment_reference_spec,
    build_v31_production_spec,
    describe_v31_tuning,
    get_v31_production_preset,
    resolve_v31_profile,
)

logger = structlog.get_logger()

APPROACH_VERSION = "v31_production_parity_v1"


class ParityTolerance(TypedDict):
    purchase_rate_abs: float
    roi_abs: float
    total_profit_jpy: int


DEFAULT_PARITY_TOLERANCE: ParityTolerance = {
    "purchase_rate_abs": 0.001,
    "roi_abs": 0.003,
    "total_profit_jpy": 100,
}


class V31ParityArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    note: str
    preset_key: str
    phase_d_profile_id: str
    filter_pipeline_stages: list[str]
    tuning_summary: dict[str, int | float | str | bool | list[str]]
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    tolerance: ParityTolerance
    experiment_lane: dict[str, object]
    production_lane: dict[str, object]
    parity_checks: list[dict[str, object]]
    parity_passed: bool
    spec_equivalent: bool


@dataclass(frozen=True)
class V31LaneResult:
    lane_id: str
    tickets: pd.DataFrame
    purchased_audit: pd.DataFrame
    skipped_audit: pd.DataFrame
    metrics: dict[str, object]
    audit_counters: dict[str, int]


def _audit_counters_from_frames(
    *,
    purchased: pd.DataFrame,
    skipped: pd.DataFrame,
    params: PortfolioParams,
) -> dict[str, int]:
    return {
        "n_purchased_bets": len(purchased),
        "n_skipped_executable_bets": len(skipped),
        "configured_selector_mode": 1 if params.single_race_selector_mode == "milp" else 0,
    }


def _bet_type_purchase_counts(tickets: pd.DataFrame) -> dict[str, int]:
    if tickets.empty or "bet_type" not in tickets.columns:
        return {}
    counts = tickets.groupby("bet_type", observed=True).size()
    return {str(k): int(as_float(v)) for k, v in counts.items()}


def _skip_reason_signature(skipped: pd.DataFrame) -> list[str]:
    if skipped.empty:
        return []
    cols = ["race_id", "bet_type", "expected_return_index", "ev_band", "odds_band"]
    present = [c for c in cols if c in skipped.columns]
    if not present:
        return []
    rows: list[str] = []
    for _, row in skipped[present].iterrows():
        parts = [f"{col}={row[col]}" for col in present]
        rows.append("|".join(parts))
    return sorted(rows)


def run_v31_lane(
    *,
    lane_id: str,
    preset_key: V31ProductionPresetKey,
    spec_builder: Literal["experiment_reference", "production"],
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> V31LaneResult:
    """1 レーン (experiment 参照 or production 写像) を実行する."""
    profile = resolve_v31_profile(preset_key)
    if spec_builder == "experiment_reference":
        spec = build_v31_experiment_reference_spec(preset_key)
    else:
        spec = build_v31_production_spec(preset_key)

    params = spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

        params = sync_candidate_from_budget(params, spec.candidate_tuning)

    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in window_to_path.items()}
    oof_total = sum(oof_counts.values())

    logger.info(
        "v3.1 lane 開始",
        lane_id=lane_id,
        preset_key=preset_key,
        spec_key=spec.key,
        selector_mode=params.single_race_selector_mode,
        enforce_tactic_gates=spec.enforce_tactic_gates,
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
    audit_counters = _audit_counters_from_frames(
        purchased=purchased_audit,
        skipped=skipped_audit,
        params=params,
    )
    logger.info(
        "v3.1 lane 完了",
        lane_id=lane_id,
        roi=metrics.get("roi"),
        n_bet_races=metrics.get("n_bet_races"),
        purchase_rate=metrics.get("purchase_rate"),
    )
    return V31LaneResult(
        lane_id=lane_id,
        tickets=tickets,
        purchased_audit=purchased_audit,
        skipped_audit=skipped_audit,
        metrics=metrics,
        audit_counters=audit_counters,
    )


def _lane_summary(lane: V31LaneResult) -> dict[str, object]:
    metrics = lane.metrics
    summary = _summarize_simulation_tickets(lane.tickets) if not lane.tickets.empty else {}
    return {
        "lane_id": lane.lane_id,
        "spec_key": metrics.get("key"),
        "roi": metrics.get("roi"),
        "total_profit": metrics.get("total_profit"),
        "purchase_rate": metrics.get("purchase_rate"),
        "n_bet_races": metrics.get("n_bet_races"),
        "n_bets": metrics.get("n_bets"),
        "total_bet": summary.get("total_bet", metrics.get("total_bet")),
        "total_return": summary.get("total_return", metrics.get("total_return")),
        "mean_tickets_per_bet_race": metrics.get("mean_tickets_per_bet_race"),
        "mean_budget_utilization": metrics.get("mean_budget_utilization"),
        "bet_type_purchase_counts": _bet_type_purchase_counts(lane.tickets),
        "skip_reason_signature_count": len(_skip_reason_signature(lane.skipped_audit)),
        "audit_counters": lane.audit_counters,
        "selector_mode": metrics.get("selector_mode"),
    }


def _compare_parity_value(
    *,
    metric: str,
    experiment_value: object,
    production_value: object,
    tolerance: ParityTolerance,
) -> dict[str, object]:
    if metric == "n_bet_races":
        exp_i = int(as_float(experiment_value))
        prod_i = int(as_float(production_value))
        passed = exp_i == prod_i
        delta = prod_i - exp_i
    elif metric == "purchase_rate":
        exp_f = float(as_float(experiment_value))
        prod_f = float(as_float(production_value))
        delta = prod_f - exp_f
        passed = abs(delta) <= tolerance["purchase_rate_abs"]
    elif metric in ("total_bet", "total_return"):
        exp_i = int(as_float(experiment_value))
        prod_i = int(as_float(production_value))
        passed = exp_i == prod_i
        delta = prod_i - exp_i
    elif metric == "roi":
        exp_f = float(as_float(experiment_value))
        prod_f = float(as_float(production_value))
        delta = prod_f - exp_f
        passed = abs(delta) <= tolerance["roi_abs"]
    elif metric == "total_profit":
        exp_i = int(as_float(experiment_value))
        prod_i = int(as_float(production_value))
        delta = prod_i - exp_i
        passed = abs(delta) <= tolerance["total_profit_jpy"]
    elif metric == "mean_tickets_per_bet_race":
        exp_f = float(as_float(experiment_value))
        prod_f = float(as_float(production_value))
        delta = prod_f - exp_f
        passed = abs(delta) <= 0.01
    elif metric == "bet_type_purchase_counts":
        exp_d_raw = experiment_value if isinstance(experiment_value, dict) else {}
        prod_d_raw = production_value if isinstance(production_value, dict) else {}
        exp_d: dict[str, int] = {str(k): int(as_float(v)) for k, v in exp_d_raw.items()}
        prod_d: dict[str, int] = {str(k): int(as_float(v)) for k, v in prod_d_raw.items()}
        passed = exp_d == prod_d
        delta = {k: prod_d.get(k, 0) - exp_d.get(k, 0) for k in set(exp_d) | set(prod_d)}
    elif metric == "skip_reason_signature":
        exp_list = experiment_value if isinstance(experiment_value, list) else []
        prod_list = production_value if isinstance(production_value, list) else []
        passed = exp_list == prod_list
        delta = len(prod_list) - len(exp_list)
    else:
        passed = experiment_value == production_value
        delta = None

    return {
        "metric": metric,
        "experiment": experiment_value,
        "production": production_value,
        "delta": delta,
        "passed": passed,
    }


def evaluate_v31_parity(
    *,
    experiment_lane: V31LaneResult,
    production_lane: V31LaneResult,
    tolerance: ParityTolerance | None = None,
) -> tuple[list[dict[str, object]], bool]:
    """experiment ↔ production の parity チェック一覧と総合判定."""
    tol = tolerance or DEFAULT_PARITY_TOLERANCE
    exp_summary = _lane_summary(experiment_lane)
    prod_summary = _lane_summary(production_lane)

    checks: list[dict[str, object]] = []
    for metric in (
        "n_bet_races",
        "purchase_rate",
        "total_bet",
        "total_return",
        "roi",
        "total_profit",
        "mean_tickets_per_bet_race",
        "bet_type_purchase_counts",
    ):
        checks.append(
            _compare_parity_value(
                metric=metric,
                experiment_value=exp_summary.get(metric),
                production_value=prod_summary.get(metric),
                tolerance=tol,
            )
        )

    checks.append(
        _compare_parity_value(
            metric="skip_reason_signature",
            experiment_value=_skip_reason_signature(experiment_lane.skipped_audit),
            production_value=_skip_reason_signature(production_lane.skipped_audit),
            tolerance=tol,
        )
    )

    passed = all(bool(c.get("passed")) for c in checks)
    return checks, passed


def _specs_equivalent(preset_key: V31ProductionPresetKey) -> bool:
    exp = build_v31_experiment_reference_spec(preset_key)
    prod = build_v31_production_spec(preset_key)
    return (
        exp.enforce_tactic_gates == prod.enforce_tactic_gates
        and exp.scale_stakes_to_budget == prod.scale_stakes_to_budget
        and exp.candidate_tuning == prod.candidate_tuning
        and exp.pro_race_tactic == prod.pro_race_tactic
    )


def build_v31_parity_artifact(
    *,
    preset_key: V31ProductionPresetKey,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    tolerance: ParityTolerance | None = None,
) -> V31ParityArtifact:
    """D6/D3 の experiment 参照 vs production 写像 parity artifact."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    preset = get_v31_production_preset(preset_key)
    spec_equivalent = _specs_equivalent(preset_key)

    experiment_lane = run_v31_lane(
        lane_id="experiment_reference",
        preset_key=preset_key,
        spec_builder="experiment_reference",
        window_to_path=resolved,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
    )
    production_lane = run_v31_lane(
        lane_id="production_mapped",
        preset_key=preset_key,
        spec_builder="production",
        window_to_path=resolved,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        cfg=cfg,
    )
    checks, parity_passed = evaluate_v31_parity(
        experiment_lane=experiment_lane,
        production_lane=production_lane,
        tolerance=tolerance,
    )

    return cast(
        V31ParityArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": "v31_production_parity",
            "approach_version": APPROACH_VERSION,
            "note": (
                "v3.1 本番写像 parity: experiment_reference (Phase D MILP spec) vs production_mapped "
                f"({preset.key})。フィルタは MILP 前に適用。"
            ),
            "preset_key": preset.key,
            "phase_d_profile_id": preset.phase_d_profile_id,
            "filter_pipeline_stages": list(V31_FILTER_PIPELINE_STAGES),
            "tuning_summary": describe_v31_tuning(preset.key),
            "params_toml": str(params_toml),
            "predictions": {k: str(v) for k, v in resolved.items()},
            "normalize_budget_jpy": cfg.normalize_budget_jpy,
            "tolerance": tolerance or DEFAULT_PARITY_TOLERANCE,
            "spec_equivalent": spec_equivalent,
            "experiment_lane": _lane_summary(experiment_lane),
            "production_lane": _lane_summary(production_lane),
            "parity_checks": checks,
            "parity_passed": parity_passed and spec_equivalent,
        },
    )


def save_v31_parity_artifact(artifact: V31ParityArtifact, path: Path) -> None:
    import json

    payload = dict(artifact)
    stages = payload.get("filter_pipeline_stages")
    if isinstance(stages, tuple):
        payload["filter_pipeline_stages"] = list(stages)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
