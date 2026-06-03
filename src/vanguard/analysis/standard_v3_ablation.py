"""候補 v3 の券種・帯別アブレーション (A0-A6) と KPI 集計."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.experimental_preset_candidate import (
    CANDIDATE_STANDARD_V3,
    CANDIDATE_V3_TUNING,
    CandidateTuningParams,
    make_apply_candidate_resolver,
    sync_candidate_from_budget,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _apply_cover_pass_if_enabled,
    _apply_stake_policy_for_preset_backtest,
    _build_runners_for_race,
    _load_oof_predictions,
    _select_tickets_for_preset_backtest,
    _ticket_rows_from_settled_race,
)
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    ExperimentPresetRunSpec,
    _apply_normalize_budget,
    _select_for_experiment,
)
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    build_single_race_result_from_tickets,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
    scale_single_race_selected_stakes_to_util_target,
)
from vanguard.analysis.standard_v3_audit_collect import assign_ev_band
from vanguard.analysis.standard_v3_longterm_comparison import (
    LongtermRunConfig,
    build_extended_preset_metrics,
    count_oof_races_in_path,
)
from vanguard.models.prediction import BetType, PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri
from vanguard.services.tactic_profile import is_pro_tactic_profile_key, is_tactic_profile_v2_enabled

logger = structlog.get_logger()

APPROACH_VERSION = "standard_v3_ablation_v1"
AblationId = Literal["A0", "A1", "A2", "A3", "A4", "A5", "A6"]
PhaseDId = Literal["D0", "D1", "D2", "D3", "D4", "D5", "D6"]
ExperimentProfileId = AblationId | PhaseDId
AblationPriority = Literal["必須", "高"]


class AblationBatchArtifact(TypedDict, total=False):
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
    runs: list[dict[str, object]]
    a0_reproduction_check: dict[str, object]


@dataclass(frozen=True)
class V3AblationProfile:
    """v3 券種・帯別アブレーション 1 ランの定義."""

    ablation_id: str
    label: str
    description: str
    priority: AblationPriority | None = "必須"
    allowed_bet_types: frozenset[str] | None = None
    excluded_bet_types: frozenset[str] | None = None
    excluded_odds_bands: frozenset[str] | None = None
    excluded_ev_bands: frozenset[str] | None = None
    bet_type_min_eri: dict[str, float] | None = None
    tuning_override: CandidateTuningParams | None = None

    def resolve_tuning(self) -> CandidateTuningParams:
        """アブレーション用チューニング (A1 は gate 緩和)."""
        base = CANDIDATE_STANDARD_V3.tuning or CANDIDATE_V3_TUNING
        if self.tuning_override is not None:
            return self.tuning_override
        return base

    def filter_tickets(self, tickets: list[PredictionTicket]) -> list[PredictionTicket]:
        """候補チケットをアブレーション条件で絞る."""
        if not self._has_filters():
            return tickets
        filtered: list[PredictionTicket] = []
        for ticket in tickets:
            bet_type = str(ticket.bet_type)
            if self.allowed_bet_types is not None and bet_type not in self.allowed_bet_types:
                continue
            if self.excluded_bet_types is not None and bet_type in self.excluded_bet_types:
                continue
            implied_odds = _implied_odds(ticket)
            if self.excluded_odds_bands is not None and _assign_odds_band(implied_odds) in self.excluded_odds_bands:
                continue
            eri_band = assign_ev_band(float(ticket.expected_return_index))
            if self.excluded_ev_bands is not None and eri_band in self.excluded_ev_bands:
                continue
            if self.bet_type_min_eri is not None:
                min_eri = self.bet_type_min_eri.get(bet_type)
                if min_eri is not None and float(ticket.expected_return_index) < min_eri:
                    continue
            filtered.append(ticket)
        return filtered

    def _has_filters(self) -> bool:
        return (
            self.allowed_bet_types is not None
            or self.excluded_bet_types is not None
            or self.excluded_odds_bands is not None
            or self.excluded_ev_bands is not None
            or self.bet_type_min_eri is not None
        )


def _implied_odds(ticket: PredictionTicket) -> float:
    if ticket.confidence > 1e-9:
        return float(min(ticket.expected_return_index / ticket.confidence, 9999.0))
    return 0.0


V3_ABLATION_PROFILES: tuple[V3AblationProfile, ...] = (
    V3AblationProfile(
        ablation_id="A0",
        label="v3 全券種再現",
        description="現行 v3_defaults (gate4 + profit800 + or480 + util0.82) の再現確認",
        priority="必須",
    ),
    V3AblationProfile(
        ablation_id="A1",
        label="馬単のみ",
        description="利益源が馬単単独で成立するか (gate 緩和: min_tickets=1)",
        priority="必須",
        allowed_bet_types=frozenset({"exacta"}),
        tuning_override=replace(
            CandidateTuningParams.v3_defaults(),
            min_tickets_gate=1,
            min_total_expected_profit_jpy=0.0,
        ),
    ),
    V3AblationProfile(
        ablation_id="A2",
        label="馬単 + 単勝",
        description="単勝が DD 抑制・補助利益に効くか",
        priority="高",
        allowed_bet_types=frozenset({"exacta", "win"}),
    ),
    V3AblationProfile(
        ablation_id="A3",
        label="馬単 + ワイド",
        description="ワイドが DD 抑制に効くか",
        priority="高",
        allowed_bet_types=frozenset({"exacta", "wide"}),
    ),
    V3AblationProfile(
        ablation_id="A4",
        label="ワイド除外",
        description="ROI 改善と DD 悪化のトレードオフ",
        priority="必須",
        excluded_bet_types=frozenset({"wide"}),
    ),
    V3AblationProfile(
        ablation_id="A5",
        label="低オッズ除外",
        description="〜3.0 / 3.0〜5.0 帯の赤字除去",
        priority="必須",
        excluded_odds_bands=frozenset({"〜3.0", "3.0〜5.0"}),
    ),
    V3AblationProfile(
        ablation_id="A6",
        label="EV 1.10-1.25 除外",
        description="弱い EV 帯の除去 (低オッズ帯とは独立)",
        priority="高",
        excluded_ev_bands=frozenset({"1.10-1.25"}),
    ),
)


def get_ablation_profile(ablation_id: AblationId | str) -> V3AblationProfile:
    for profile in V3_ABLATION_PROFILES:
        if profile.ablation_id == ablation_id:
            return profile
    msg = f"未知のアブレーション ID: {ablation_id}"
    raise KeyError(msg)


def build_v3_ablation_spec(
    *,
    profile: V3AblationProfile,
    selector_mode: Literal["greedy", "milp"] = "greedy",
    enforce_tactic_gates: bool = True,
) -> ExperimentPresetRunSpec:
    """v3 ベースの実験 spec (フィルタ profile + selector 設定)."""
    v3_tuning = profile.resolve_tuning()
    return ExperimentPresetRunSpec(
        key=f"candidate_standard_v3_{profile.ablation_id.lower()}_{selector_mode}",
        label=f"候補 v3 {profile.ablation_id} ({selector_mode})",
        pro_race_tactic="standard",
        resolve_params=make_apply_candidate_resolver(v3_tuning, selector_mode=selector_mode),
        candidate_tuning=v3_tuning,
        enforce_tactic_gates=enforce_tactic_gates,
        scale_stakes_to_budget=True,
    )


def _select_filtered_tickets(
    *,
    executable: list[PredictionTicket],
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
) -> SingleRaceOptimizationResult:
    if spec.enforce_tactic_gates:
        return _select_for_experiment(executable=executable, params=params, spec=spec)
    return _select_tickets_for_preset_backtest(
        executable=executable,
        params=params,
        pro_race_tactic=spec.pro_race_tactic,
    )


def _finalize_selected_like_pipeline(
    *,
    selected: SingleRaceOptimizationResult,
    candidates: list[PredictionTicket],
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
    ev_thresholds: dict[BetType, float],
) -> SingleRaceOptimizationResult:
    if not selected.tickets:
        return selected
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

    return _apply_cover_pass_if_enabled(
        selected=selected,
        candidates=candidates,
        ev_thresholds=ev_thresholds,
        params=params,
        pro_race_tactic=spec.pro_race_tactic,
    )


def simulate_v3_ablation_on_dataframe(
    *,
    df: pd.DataFrame,
    params: PortfolioParams,
    spec: ExperimentPresetRunSpec,
    profile: V3AblationProfile,
    supplement_payout_rows: list[PayoutRow] | None = None,
    max_races: int = 0,
) -> pd.DataFrame:
    """v3 + アブレーションフィルタで単レース選抜 + 決済."""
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
            reason_suffix=f"v3_ablation/{profile.ablation_id}",
            params=params,
        )
        executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
        executable = profile.filter_tickets(executable)
        selected = _select_filtered_tickets(executable=executable, params=params, spec=spec)
        if not selected.tickets:
            continue
        final = _finalize_selected_like_pipeline(
            selected=selected,
            candidates=candidates,
            params=params,
            spec=spec,
            ev_thresholds=ev_thresholds,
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


def collect_v3_ablation_tickets(
    *,
    profile: V3AblationProfile,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
    spec: ExperimentPresetRunSpec | None = None,
) -> pd.DataFrame:
    """1 アブレーションを全窓で実行し決済済みチケットを返す."""
    resolved_spec = spec or build_v3_ablation_spec(profile=profile)
    params = resolved_spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if resolved_spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, resolved_spec.candidate_tuning)

    supplements = settlement_supplements or {}
    frames: list[pd.DataFrame] = []
    for window_key, pred_path in window_to_path.items():
        df_pred = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        window_tickets = simulate_v3_ablation_on_dataframe(
            df=df_pred,
            params=params,
            spec=resolved_spec,
            profile=profile,
            supplement_payout_rows=supplement_rows,
            max_races=max_races_per_window,
        )
        if window_tickets.empty:
            continue
        tagged = window_tickets.copy()
        tagged["window"] = window_key
        frames.append(tagged)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def _recovery_by_band(tickets: pd.DataFrame, band_column: str) -> list[dict[str, object]]:
    if tickets.empty or band_column not in tickets.columns:
        return []
    rows: list[dict[str, object]] = []
    for band, grp in tickets.groupby(band_column, observed=True):
        summary = _summarize_simulation_tickets(grp)
        rows.append(
            {
                "band": str(band),
                "n_bets": int(summary["n_bets"]),
                "recovery_rate_pct": float(summary["roi"] * 100.0),
                "hit_rate": float(summary["hit_rate"]),
                "total_profit": int(summary["total_profit"]),
            }
        )
    return rows


def _enrich_purchased_for_bands(tickets: pd.DataFrame) -> pd.DataFrame:
    if tickets.empty:
        return tickets
    work = tickets.copy()
    if "expected_return_index" not in work.columns:
        return work
    work["ev_band"] = work["expected_return_index"].astype(float).map(assign_ev_band)
    if "implied_odds" in work.columns:
        work["odds_band"] = (
            work["implied_odds"]
            .astype(float)
            .map(lambda value: _assign_odds_band(float(value)) if pd.notna(value) and float(value) > 0 else "不明")
        )
    elif "odds" in work.columns:
        work["odds_band"] = (
            work["odds"]
            .astype(float)
            .map(lambda value: _assign_odds_band(float(value)) if pd.notna(value) and float(value) > 0 else "不明")
        )
    return work


def _virtual_recovery_from_skipped(skipped: pd.DataFrame) -> dict[str, object]:
    if skipped.empty:
        return {"available": False, "n_bets": 0, "recovery_rate_pct": None}
    summary = _summarize_simulation_tickets(skipped)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "total_bet": int(summary["total_bet"]),
        "total_return": int(summary["total_return"]),
        "total_profit": int(summary["total_profit"]),
        "recovery_rate_pct": float(summary["roi"] * 100.0),
        "roi": float(summary["roi"]),
    }


def collect_v3_ablation_audit_frames(
    *,
    profile: V3AblationProfile,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    max_races_per_window: int,
    normalize_budget_jpy: int | None,
    spec: ExperimentPresetRunSpec | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """購入済み・EV 通過未購入候補 (アブレーション適用後) を返す."""
    resolved_spec = spec or build_v3_ablation_spec(profile=profile)
    params = resolved_spec.resolve_params(base_params)
    if normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, normalize_budget_jpy)
    if resolved_spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, resolved_spec.candidate_tuning)
    ev_thresholds = _ev_threshold_eri(params)
    purchased_rows: list[dict[str, object]] = []
    skipped_rows: list[dict[str, object]] = []
    supplements = settlement_supplements or {}

    for window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

            supplement_rows = load_payout_supplement_csv(supplement_path)
        grouped = df.groupby("race_id", sort=False)
        for idx, (race_id, race_df) in enumerate(grouped):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            runners = _build_runners_for_race(race_df)
            if not runners:
                continue
            race_date_raw = race_df["race_date"].iloc[0]
            race_date = str(race_date_raw)[:10] if race_date_raw is not None else ""
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix=f"v3_ablation_audit/{profile.ablation_id}",
                params=params,
            )
            executable = [
                ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]
            ]
            executable = profile.filter_tickets(executable)
            selected = _select_filtered_tickets(executable=executable, params=params, spec=resolved_spec)
            final = _finalize_selected_like_pipeline(
                selected=selected,
                candidates=candidates,
                params=params,
                spec=resolved_spec,
                ev_thresholds=ev_thresholds,
            )
            purchased_keys = {_ticket_identity(t) for t in final.tickets} if final.tickets else set()
            if final.tickets:
                settled = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=list(final.tickets),
                    race_df=race_df,
                    supplement_payout_rows=supplement_rows,
                )
                for row, ticket in zip(settled, final.tickets, strict=True):
                    enriched = {
                        **row,
                        "expected_return_index": float(ticket.expected_return_index),
                        "implied_odds": _implied_odds(ticket),
                        "ev_band": assign_ev_band(float(ticket.expected_return_index)),
                        "odds_band": _assign_odds_band(_implied_odds(ticket)),
                        "window": window_key,
                    }
                    purchased_rows.append(enriched)
            skipped_tickets = [t for t in executable if _ticket_identity(t) not in purchased_keys]
            if skipped_tickets:
                settled_skip = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=skipped_tickets,
                    race_df=race_df,
                    supplement_payout_rows=supplement_rows,
                )
                for row, ticket in zip(settled_skip, skipped_tickets, strict=True):
                    skipped_rows.append(
                        {
                            **row,
                            "expected_return_index": float(ticket.expected_return_index),
                            "implied_odds": _implied_odds(ticket),
                            "ev_band": assign_ev_band(float(ticket.expected_return_index)),
                            "odds_band": _assign_odds_band(_implied_odds(ticket)),
                            "window": window_key,
                        }
                    )

    purchased_df = pd.DataFrame(purchased_rows) if purchased_rows else pd.DataFrame()
    skipped_df = pd.DataFrame(skipped_rows) if skipped_rows else pd.DataFrame()
    return purchased_df, skipped_df


def _ticket_identity(ticket: PredictionTicket) -> tuple[str, int, int, int]:
    return (
        str(ticket.bet_type),
        int(ticket.horse_number),
        int(ticket.horse_number_2 or 0),
        int(ticket.horse_number_3 or 0),
    )


def build_ablation_run_metrics(
    *,
    profile: V3AblationProfile,
    tickets: pd.DataFrame,
    purchased_audit: pd.DataFrame,
    skipped_audit: pd.DataFrame,
    spec: ExperimentPresetRunSpec,
    race_budget_jpy: int,
    oof_race_count_total: int,
    oof_race_counts: dict[str, int],
    selector_mode: str,
    cfg: LongtermRunConfig,
) -> dict[str, object]:
    """1 アブレーションランの KPI を指南書形式でまとめる."""
    metrics = build_extended_preset_metrics(
        spec=spec,
        tickets=tickets,
        race_budget_jpy=race_budget_jpy,
        target_tickets_min=cfg.target_tickets_min,
        target_tickets_max=cfg.target_tickets_max,
        oof_race_count_total=oof_race_count_total,
        oof_race_counts=oof_race_counts,
        selector_mode=selector_mode,
    )
    n_bet_races = int(as_float(metrics.get("n_bet_races"))) if metrics.get("available") else 0
    skipped_races = max(oof_race_count_total - n_bet_races, 0)
    virtual = _virtual_recovery_from_skipped(skipped_audit)
    purchased_bands = _enrich_purchased_for_bands(purchased_audit if not purchased_audit.empty else tickets)
    return {
        **metrics,
        "ablation_id": profile.ablation_id,
        "ablation_label": profile.label,
        "ablation_description": profile.description,
        "ablation_priority": profile.priority,
        "ablation_filters": {
            "allowed_bet_types": sorted(profile.allowed_bet_types) if profile.allowed_bet_types else None,
            "excluded_bet_types": sorted(profile.excluded_bet_types) if profile.excluded_bet_types else None,
            "excluded_odds_bands": sorted(profile.excluded_odds_bands) if profile.excluded_odds_bands else None,
            "excluded_ev_bands": sorted(profile.excluded_ev_bands) if profile.excluded_ev_bands else None,
            "bet_type_min_eri": profile.bet_type_min_eri,
        },
        "skip_metrics": {
            "skipped_races": skipped_races,
            "skip_rate": float(skipped_races / oof_race_count_total) if oof_race_count_total > 0 else 0.0,
            "virtual_skipped_executable": virtual,
        },
        "guide_bands": {
            "ev_band_purchased": _recovery_by_band(purchased_bands, "ev_band"),
            "odds_band_purchased": _recovery_by_band(purchased_bands, "odds_band"),
            "ev_band_skipped_executable": _recovery_by_band(skipped_audit, "ev_band"),
        },
    }


def run_ablation_profile(
    *,
    profile: V3AblationProfile,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None,
    cfg: LongtermRunConfig,
) -> dict[str, object]:
    """1 アブレーション (A0-A6) を実行する."""
    spec = build_v3_ablation_spec(profile=profile)
    params = spec.resolve_params(base_params)
    if cfg.normalize_budget_jpy is not None:
        params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
    if spec.candidate_tuning is not None:
        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    race_budget = max(int(params.single_race_max_bet_per_race), 100)
    oof_counts = {k: count_oof_races_in_path(p) for k, p in window_to_path.items()}
    oof_total = sum(oof_counts.values())

    logger.info("v3 アブレーション開始", ablation_id=profile.ablation_id, label=profile.label)
    tickets = collect_v3_ablation_tickets(
        profile=profile,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
    )
    purchased_audit, skipped_audit = collect_v3_ablation_audit_frames(
        profile=profile,
        window_to_path=window_to_path,
        base_params=base_params,
        settlement_supplements=settlement_supplements,
        max_races_per_window=cfg.max_races_per_window,
        normalize_budget_jpy=cfg.normalize_budget_jpy,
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
    logger.info(
        "v3 アブレーション完了",
        ablation_id=profile.ablation_id,
        roi=metrics.get("roi"),
        total_profit=metrics.get("total_profit"),
        purchase_rate=metrics.get("purchase_rate"),
    )
    return metrics


def build_ablation_batch_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
    ablation_ids: tuple[AblationId, ...] | None = None,
) -> AblationBatchArtifact:
    """A0-A6 (または指定 ID) のアブレーションバッチ artifact を生成する."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    ids = ablation_ids or tuple(p.ablation_id for p in V3_ABLATION_PROFILES)
    runs: list[dict[str, object]] = []
    for ablation_id in ids:
        profile = get_ablation_profile(ablation_id)
        runs.append(
            run_ablation_profile(
                profile=profile,
                window_to_path=resolved,
                base_params=base_params,
                settlement_supplements=settlement_supplements,
                cfg=cfg,
            )
        )

    a0 = next((r for r in runs if r.get("ablation_id") == "A0"), {})
    baseline_ref = resolve_v3_baseline_reference()
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v3_ablation",
        "approach_version": APPROACH_VERSION,
        "note": (
            "候補 v3 (v3_defaults) の券種・帯別アブレーション。"
            "selector=greedy + enforce_tactic_gates=True。本番 MILP 経路とは別。"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": {k: count_oof_races_in_path(p) for k, p in resolved.items()},
        "oof_race_count_total": sum(count_oof_races_in_path(p) for p in resolved.values()),
        "baseline_v3_reference": {
            **baseline_ref,
            "note": "standard_v3_longterm_comparison_20260602.json 正本 (無ければ固定値)",
        },
        "runs": runs,
        "a0_reproduction_check": _a0_reproduction_check(a0, baseline_ref),
    }


def _a0_reproduction_check(
    a0: Mapping[str, object],
    baseline_ref: Mapping[str, float | int],
) -> dict[str, object]:
    ref_roi = as_float(baseline_ref.get("roi", 1.0371))
    ref_profit = int(as_float(baseline_ref.get("total_profit", 22770)))
    ref_rate = as_float(baseline_ref.get("purchase_rate", 0.0596))
    roi = as_float(a0.get("roi"))
    profit = int(as_float(a0.get("total_profit")))
    rate = as_float(a0.get("purchase_rate"))
    within = abs(roi - ref_roi) <= 0.02 and abs(profit - ref_profit) <= 5000 and abs(rate - ref_rate) <= 0.01
    return {
        "roi_delta_vs_reference": roi - ref_roi,
        "profit_delta_vs_reference": profit - ref_profit,
        "purchase_rate_delta_vs_reference": rate - ref_rate,
        "within_tolerance": within,
    }


def save_ablation_batch_artifact(artifact: AblationBatchArtifact, path: Path) -> None:
    import json

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_v3_baseline_reference() -> dict[str, float | int]:
    """既存 longterm JSON から A0 参照 KPI を読む (無ければ固定値)."""
    path = Path("artifacts/monitoring/standard_v3_longterm_comparison_20260602.json")
    if not path.is_file():
        return {"roi": 1.0371, "total_profit": 22770, "purchase_rate": 0.0596}
    import json

    data = json.loads(path.read_text(encoding="utf-8"))
    for preset_obj in as_list(data.get("presets")):
        preset = as_dict(preset_obj)
        if preset.get("key") == "candidate_standard_v3":
            return {
                "roi": as_float(preset.get("roi")),
                "total_profit": int(as_float(preset.get("total_profit"))),
                "purchase_rate": as_float(preset.get("purchase_rate")),
            }
    return {"roi": 1.0371, "total_profit": 22770, "purchase_rate": 0.0596}
