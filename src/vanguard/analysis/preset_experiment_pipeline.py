"""4 戦術 + 候補標準の実験比較パイプライン.

``preset_backtest_milp`` と同型の決済 BT に、構造指標 (平均点数・予算消化率) を付与する。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_STANDARD_V1,
    CANDIDATE_STANDARD_V2,
    CANDIDATE_STANDARD_V3,
    CANDIDATE_V2_SLOT_JPY,
    CANDIDATE_V3_TUNING,
    CandidatePresetKey,
    CandidateTuningParams,
    apply_candidate_standard_v1,
    apply_candidate_standard_v2,
    make_apply_candidate_resolver,
    resolve_candidate_max_tickets,
    resolve_candidate_v2_max_tickets,
    sync_candidate_from_budget,
    sync_candidate_v2_from_budget,
)
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DASHBOARD_PRESET_TO_TACTIC,
    DEFAULT_PARAMS_TOML,
    PresetMetrics,
    _preset_metrics_from_summary,
    _summarize_simulation_tickets,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _apply_cover_pass_if_enabled,
    _apply_stake_policy_for_preset_backtest,
    _bracket_by_horse_for_race,
    _build_runners_for_race,
    _load_oof_predictions,
    _select_tickets_for_preset_backtest,
    _ticket_rows_from_settled_race,
    portfolio_params_for_preset_milp,
    resolve_settlement_supplements,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    build_single_race_result_from_tickets,
    optimize_single_race_tickets,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
    scale_single_race_selected_stakes_to_util_target,
)
from vanguard.models.prediction import PredictionTicket, ProRaceTactic
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri
from vanguard.services.tactic_profile import is_pro_tactic_profile_key, is_tactic_profile_v2_enabled

logger = structlog.get_logger()

EXPERIMENT_APPROACH_VERSION = "preset_experiment_v1"
DEFAULT_ARTIFACT_PATH = Path("artifacts/monitoring/preset_experiment_comparison.json")


class PresetExperimentMetrics(PresetMetrics, total=False):
    """PresetMetrics に構造指標を追加."""

    race_budget_jpy: int
    mean_tickets_per_bet_race: float
    median_tickets_per_bet_race: float
    mean_stake_per_bet_race_jpy: float
    mean_budget_utilization: float
    pct_races_in_target_tickets: float
    selector_mode: str
    experiment_flags: dict[str, bool | str | int | float]


class PresetExperimentArtifact(TypedDict, total=False):
    generated_at: str
    approach: Literal["preset_experiment"]
    approach_version: str
    note: str
    params_toml: str
    predictions: dict[str, str]
    normalize_budget_jpy: int | None
    candidate_versions: list[str]
    candidate_v2_slot_jpy: int
    candidate: dict[str, int | float | str]
    presets: list[PresetExperimentMetrics]


@dataclass(frozen=True)
class ExperimentPresetRunSpec:
    """1 プリセット分の実行仕様."""

    key: str
    label: str
    pro_race_tactic: ProRaceTactic
    resolve_params: Callable[[PortfolioParams], PortfolioParams]
    candidate_tuning: CandidateTuningParams | None = None
    enforce_tactic_gates: bool = False
    scale_stakes_to_budget: bool = False
    force_milp: bool = False


def _apply_normalize_budget(params: PortfolioParams, budget_jpy: int) -> PortfolioParams:
    cap = max(100, int(budget_jpy))
    race_cap = params.single_race_max_bet_per_race
    race_cap = cap if race_cap <= 0 else min(cap, race_cap)
    return params.model_copy(
        update={
            "max_bet_per_race": cap,
            "single_race_max_bet_per_race": race_cap,
        }
    )


def _preset_params_resolver(preset_key: str, *, force_milp: bool) -> Callable[[PortfolioParams], PortfolioParams]:
    def _resolve(base: PortfolioParams) -> PortfolioParams:
        return portfolio_params_for_preset_milp(base, preset_key, force_milp=force_milp)

    return _resolve


def build_experiment_preset_specs(
    *,
    include_candidate: bool = True,
    candidate_versions: tuple[CandidatePresetKey, ...] = ("candidate_standard_v2",),
) -> list[ExperimentPresetRunSpec]:
    """4 戦術 + 候補標準 (v1/v2) の実行仕様列を返す."""
    specs: list[ExperimentPresetRunSpec] = []
    for preset_key, label in BACKTEST_PRESET_KEYS:
        tactic = DASHBOARD_PRESET_TO_TACTIC[preset_key]
        specs.append(
            ExperimentPresetRunSpec(
                key=preset_key,
                label=label,
                pro_race_tactic=tactic,
                resolve_params=_preset_params_resolver(preset_key, force_milp=False),
            )
        )
    if include_candidate:
        if "candidate_standard_v1" in candidate_versions:
            specs.append(
                ExperimentPresetRunSpec(
                    key=CANDIDATE_STANDARD_V1.key,
                    label=CANDIDATE_STANDARD_V1.label,
                    pro_race_tactic="standard",
                    resolve_params=apply_candidate_standard_v1,
                    enforce_tactic_gates=True,
                    scale_stakes_to_budget=True,
                )
            )
        if "candidate_standard_v2" in candidate_versions:
            v2_tuning = CANDIDATE_STANDARD_V2.tuning or CandidateTuningParams.v2_defaults()
            specs.append(
                ExperimentPresetRunSpec(
                    key=CANDIDATE_STANDARD_V2.key,
                    label=CANDIDATE_STANDARD_V2.label,
                    pro_race_tactic="standard",
                    resolve_params=apply_candidate_standard_v2,
                    candidate_tuning=v2_tuning,
                    enforce_tactic_gates=True,
                    scale_stakes_to_budget=True,
                )
            )
        if "candidate_standard_v3" in candidate_versions:
            v3_tuning = CANDIDATE_STANDARD_V3.tuning or CANDIDATE_V3_TUNING
            specs.append(
                ExperimentPresetRunSpec(
                    key=CANDIDATE_STANDARD_V3.key,
                    label=CANDIDATE_STANDARD_V3.label,
                    pro_race_tactic="standard",
                    resolve_params=make_apply_candidate_resolver(v3_tuning),
                    candidate_tuning=v3_tuning,
                    enforce_tactic_gates=True,
                    scale_stakes_to_budget=True,
                )
            )
    return specs


def _pandas_float_stat(value: object) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _summarize_structure_metrics(
    tickets: pd.DataFrame,
    *,
    race_budget_jpy: int,
    target_tickets_min: int,
    target_tickets_max: int,
) -> dict[str, float | int]:
    if tickets.empty or "race_id" not in tickets.columns:
        return {
            "mean_tickets_per_bet_race": 0.0,
            "median_tickets_per_bet_race": 0.0,
            "mean_stake_per_bet_race_jpy": 0.0,
            "mean_budget_utilization": 0.0,
            "pct_races_in_target_tickets": 0.0,
        }
    stake_col = "bet_amount" if "bet_amount" in tickets.columns else None
    per_race = tickets.groupby("race_id", observed=True)
    ticket_counts = per_race.size()
    stakes = per_race[stake_col].sum() if stake_col else pd.Series(0.0, index=ticket_counts.index)
    budget = max(race_budget_jpy, 100)
    util = (stakes / float(budget)).clip(upper=2.0)
    in_target = ticket_counts.between(target_tickets_min, target_tickets_max)
    return {
        "mean_tickets_per_bet_race": _pandas_float_stat(ticket_counts.mean()),
        "median_tickets_per_bet_race": _pandas_float_stat(ticket_counts.median()),
        "mean_stake_per_bet_race_jpy": _pandas_float_stat(stakes.mean()),
        "mean_budget_utilization": _pandas_float_stat(util.mean()),
        "pct_races_in_target_tickets": _pandas_float_stat(in_target.mean()),
    }


def _select_for_experiment(
    *,
    executable: list[PredictionTicket],
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
) -> SingleRaceOptimizationResult:
    if spec.enforce_tactic_gates:
        return optimize_single_race_tickets(
            candidates=executable,
            params=params,
            enforce_distinct_horse_limits=True,
        )
    return _select_tickets_for_preset_backtest(
        executable=executable,
        params=params,
        pro_race_tactic=spec.pro_race_tactic,
    )


def simulate_experiment_preset_on_dataframe(
    *,
    df: pd.DataFrame,
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
    supplement_payout_rows: list[PayoutRow] | None = None,
    max_races: int = 0,
) -> pd.DataFrame:
    """1 プリセット分の単レース選抜 + 決済 (実験用フラグ付き)."""
    ev_thresholds = _ev_threshold_eri(params)
    ticket_rows: list[dict[str, object]] = []
    grouped = df.groupby("race_id", sort=False)
    for idx, (race_id, race_df) in enumerate(grouped):
        if max_races > 0 and idx >= max_races:
            break
        runners = _build_runners_for_race(race_df)
        if not runners:
            continue
        race_date_raw = race_df["race_date"].iloc[0]
        race_date = str(race_date_raw)[:10] if race_date_raw is not None else ""
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix=f"preset_experiment/{spec.key}",
            params=params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
        )
        executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
        selected = _select_for_experiment(executable=executable, params=params, spec=spec)
        if not selected.tickets:
            continue
        staked = list(selected.tickets)
        if spec.scale_stakes_to_budget:
            budget_cap = resolve_single_race_budget(params=params)
            tuning = spec.candidate_tuning
            if tuning is not None and tuning.scale_stakes_to_util_target and tuning.budget_util_target > 0.0:
                staked = scale_single_race_selected_stakes_to_util_target(
                    staked,
                    params=params,
                    budget_cap=budget_cap,
                    util_target=tuning.budget_util_target,
                )
            else:
                staked = scale_single_race_selected_stakes(staked, params=params, budget_cap=budget_cap)
            selected = build_single_race_result_from_tickets(selected=staked, params=params)
        elif is_tactic_profile_v2_enabled() and is_pro_tactic_profile_key(spec.pro_race_tactic):
            staked = _apply_stake_policy_for_preset_backtest(
                tickets=staked,
                params=params,
                pro_race_tactic=spec.pro_race_tactic,
            )
            selected = build_single_race_result_from_tickets(selected=staked, params=params)
        elif spec.pro_race_tactic == "standard":
            budget_cap = resolve_single_race_budget(params=params)
            staked = scale_single_race_selected_stakes(staked, params=params, budget_cap=budget_cap)
            selected = build_single_race_result_from_tickets(selected=staked, params=params)

        final = _apply_cover_pass_if_enabled(
            selected=selected,
            candidates=candidates,
            ev_thresholds=ev_thresholds,
            params=params,
            pro_race_tactic=spec.pro_race_tactic,
        )
        if not final.tickets:
            continue
        ticket_rows.extend(
            _ticket_rows_from_settled_race(
                race_id=str(race_id),
                race_date=race_date,
                tickets=list(final.tickets),
                race_df=race_df,
                supplement_payout_rows=supplement_payout_rows,
            )
        )
    if not ticket_rows:
        return pd.DataFrame()
    return pd.DataFrame(ticket_rows)


def run_experiment_preset(
    *,
    spec: ExperimentPresetRunSpec,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = None,
    target_tickets_min: int = 0,
    target_tickets_max: int = 0,
) -> PresetExperimentMetrics:
    """1 プリセットを全窓で実行し、構造指標付きメトリクスを返す."""
    params = spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    elif spec.key == CANDIDATE_STANDARD_V2.key:
        params = sync_candidate_v2_from_budget(params)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    all_tickets: list[pd.DataFrame] = []
    supplements = settlement_supplements or {}

    for _window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(_window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        window_tickets = simulate_experiment_preset_on_dataframe(
            df=df,
            params=params,
            spec=spec,
            supplement_payout_rows=supplement_rows,
            max_races=max_races_per_window,
        )
        if not window_tickets.empty:
            all_tickets.append(window_tickets)

    combined = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    summary = _summarize_simulation_tickets(combined)
    t_min = target_tickets_min if target_tickets_min > 0 else CANDIDATE_STANDARD_V1.target_tickets_min
    t_max = target_tickets_max if target_tickets_max > 0 else CANDIDATE_STANDARD_V1.target_tickets_max
    structure = _summarize_structure_metrics(
        combined,
        race_budget_jpy=race_budget,
        target_tickets_min=t_min,
        target_tickets_max=t_max,
    )
    base_metrics = _preset_metrics_from_summary(key=spec.key, label=spec.label, summary=summary)
    selector_mode = str(params.single_race_selector_mode)
    return {
        **base_metrics,
        "race_budget_jpy": race_budget,
        **structure,
        "selector_mode": selector_mode,
        "experiment_flags": {
            "enforce_tactic_gates": spec.enforce_tactic_gates,
            "scale_stakes_to_budget": spec.scale_stakes_to_budget,
            "force_milp": spec.force_milp,
        },
    }


def build_preset_experiment_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = None,
    include_candidate: bool = True,
    candidate_versions: tuple[CandidatePresetKey, ...] = ("candidate_standard_v2",),
) -> PresetExperimentArtifact:
    """4 戦術 + 候補の比較 artifact を生成する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    specs = build_experiment_preset_specs(
        include_candidate=include_candidate,
        candidate_versions=candidate_versions,
    )
    presets: list[PresetExperimentMetrics] = []
    for spec in specs:
        logger.info("プリセット実験 BT 開始", preset=spec.key)
        metrics = run_experiment_preset(
            spec=spec,
            window_to_path=resolved_windows,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            normalize_budget_jpy=normalize_budget_jpy,
        )
        presets.append(metrics)
        logger.info(
            "プリセット実験 BT 完了",
            preset=spec.key,
            available=metrics.get("available"),
            roi=metrics.get("roi"),
            mean_tickets=metrics.get("mean_tickets_per_bet_race"),
            budget_util=metrics.get("mean_budget_utilization"),
        )

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "preset_experiment",
        "approach_version": EXPERIMENT_APPROACH_VERSION,
        "note": (
            "4 戦術 + 候補標準 v2 (B//slot) の single_race 決済 BT。"
            "候補 v2 は予算に応じて max_tickets をスライド (slot=400円)。"
            "採用前に ROI/DD と構造指標 (点数・予算消化) を併記する。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved_windows.items()},
        "normalize_budget_jpy": normalize_budget_jpy,
        "candidate_versions": list(candidate_versions),
        "candidate_v2_slot_jpy": int(CANDIDATE_STANDARD_V2.ticket_slot_jpy or CANDIDATE_V2_SLOT_JPY),
        "candidate": {
            "v2_key": CANDIDATE_STANDARD_V2.key,
            "race_budget_jpy_default": CANDIDATE_STANDARD_V2.race_budget_jpy,
            "target_tickets_min": CANDIDATE_STANDARD_V2.target_tickets_min,
            "target_tickets_max": CANDIDATE_STANDARD_V2.target_tickets_max,
            "budget_util_target": CANDIDATE_STANDARD_V2.budget_util_target,
            "max_tickets_at_3000": resolve_candidate_v2_max_tickets(3000),
            "max_tickets_at_5000": resolve_candidate_v2_max_tickets(5000),
            "v3_slot_jpy": CANDIDATE_V3_TUNING.ticket_slot_jpy,
            "v3_max_tickets_at_3000": resolve_candidate_max_tickets(3000, tuning=CANDIDATE_V3_TUNING),
        },
        "presets": presets,
    }


def run_and_save_preset_experiment(
    *,
    params_toml: Path,
    window_to_path: dict[str, Path],
    output_path: Path = DEFAULT_ARTIFACT_PATH,
    settlement_dir: Path | None = None,
    export_settlement: bool = False,
    force_settlement_export: bool = False,
    max_races_per_window: int = 0,
    normalize_budget_jpy: int | None = None,
    include_candidate: bool = True,
    candidate_versions: tuple[CandidatePresetKey, ...] = ("candidate_standard_v2",),
) -> PresetExperimentArtifact:
    """決済 supplement を解決し artifact を保存する."""
    supplements: dict[str, Path] | None = None
    if settlement_dir is not None:
        supplements = resolve_settlement_supplements(
            window_to_path=window_to_path,
            settlement_dir=settlement_dir,
            export_missing=export_settlement,
            force_export=force_settlement_export,
        )
    artifact = build_preset_experiment_artifact(
        params_toml=params_toml,
        window_to_path=window_to_path,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        normalize_budget_jpy=normalize_budget_jpy,
        include_candidate=include_candidate,
        candidate_versions=candidate_versions,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    import json

    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("プリセット実験 artifact を出力", path=str(output_path))
    return artifact
