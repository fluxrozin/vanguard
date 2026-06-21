"""性能ダッシュボード用 4 プリセット single_race MILP フル BT.

固定 OOF 予測 CSV 上でレース単位 MILP + 決済をプリセット別に実行し、
``preset_backtest_milp.json`` を生成する。
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.meta_selection_weights import load_meta_softmax_temperature, resolve_oof_meta_weights_by_horse
from vanguard.analysis.oof_odds_contract import (
    PRE_RACE_ODDS_T6_COLUMN,
    OofOddsContractMode,
    resolve_purchase_odds_column,
    resolve_purchase_popularity_column,
    validate_t6_oof_contract,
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
from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.single_race_backtest_settlement import (
    evaluate_tickets_with_refund_handling,
    load_payout_supplement_csv,
    normalize_horse_numbers_for_settlement_csv,
    payout_rows_from_predictions_race_dataframe,
    try_settle_tickets_with_predictions_csv,
)
from vanguard.analysis.single_race_optimizer import (
    SingleRaceOptimizationResult,
    append_single_race_cover_pass,
    build_single_race_result_from_tickets,
    distinct_horse_numbers,
    optimize_single_race_tickets,
    optimize_single_race_tickets_milp,
    resolve_single_race_budget,
    scale_single_race_selected_stakes,
)
from vanguard.analysis.tactic_stake_policy import apply_tactic_stake_policy
from vanguard.models.prediction import BetType, PredictionTicket, ProRaceTactic
from vanguard.repositories.payout_repository import PayoutRow, fetch_payouts_for_races
from vanguard.services.prediction_service import (
    _apply_pro_race_tactic_preset,
    _build_ticket_candidates,
    _ev_threshold_eri,
)
from vanguard.services.tactic_profile import StandardPsychProfile, get_tactic_profile, is_pro_tactic_profile_key
from vanguard.services.tactical_policy import apply_standard_bt_doctrine_policy

logger = structlog.get_logger()

APPROACH_B_VERSION = "B"
DEFAULT_ARTIFACT_PATH = Path("artifacts/monitoring/preset_backtest_milp.json")
DEFAULT_LEGACY_ARTIFACT_PATH = Path("artifacts/monitoring/preset_backtest_milp_legacy_all_milp.json")
DEFAULT_SETTLEMENT_DIR = Path("artifacts/monitoring/preset_backtest_milp_settlement")


class PresetBacktestMilpArtifact(TypedDict, total=False):
    generated_at: str
    approach: Literal["single_race_milp"]
    approach_version: str
    note: str
    params_toml: str
    selector_mode: str
    selector_per_tactic: bool
    selector_by_preset: dict[str, str]
    tactic_profile_v2: bool
    windows: dict[str, str]
    settlement_supplements: dict[str, str]
    presets: list[PresetMetrics]


def _portfolio_selector_mode_for_tactic(tactic: ProRaceTactic) -> Literal["greedy", "milp"]:
    profile = get_tactic_profile(tactic)
    if profile is None:
        return "milp"
    return "milp" if profile.selector_mode == "milp" else "greedy"


def _resolve_standard_params_for_bt(
    base: PortfolioParams,
    *,
    standard_psych_profile: Literal["v1", "off"] = "v1",
) -> PortfolioParams:
    """標準 BT 用 params。v1=本番正本 (U0 積極) · off=legacy wide 除外のみ."""
    if standard_psych_profile == "v1":
        return _apply_pro_race_tactic_preset(params=base, pro_race_tactic="standard")
    from vanguard.services.tactic_profile import apply_standard_wide_exclude_u4, extract_standard_surface

    standard = apply_standard_wide_exclude_u4(extract_standard_surface(base))
    pro_cap = max(base.max_bet_per_race, 0)
    if pro_cap > 0:
        return standard.model_copy(update={"single_race_max_bet_per_race": pro_cap})
    return standard


def portfolio_params_for_preset_milp(
    base: PortfolioParams,
    dashboard_preset_key: str,
    *,
    force_milp: bool = False,
    standard_psych_profile: StandardPsychProfile = "v1",
) -> PortfolioParams:
    """Approach B: 戦術プリセットを single_race 向けに写像する (v2: profile selector_mode)."""
    tactic = DASHBOARD_PRESET_TO_TACTIC[dashboard_preset_key]
    if dashboard_preset_key == "standard":
        resolve_profile: StandardPsychProfile = "v1" if standard_psych_profile == "v1" else "off"
        params = _resolve_standard_params_for_bt(base, standard_psych_profile=resolve_profile)
        if standard_psych_profile in {"off", "v2"}:
            params = apply_standard_bt_doctrine_policy(params=params)
        if standard_psych_profile == "v2":
            from vanguard.services.tactic_profile import apply_standard_psych_v2_participation

            params = apply_standard_psych_v2_participation(params)
    else:
        params = _apply_pro_race_tactic_preset(params=base, pro_race_tactic=tactic)
    if force_milp:
        return params.model_copy(update={"single_race_selector_mode": "milp"})
    if is_pro_tactic_profile_key(tactic):
        mode = _portfolio_selector_mode_for_tactic(tactic)
        return params.model_copy(update={"single_race_selector_mode": mode})
    # standard / defensive: プリセット解決後の selector を維持 (psych v1 は greedy)
    return params


def _default_settlement_path(window_key: str) -> Path:
    return DEFAULT_SETTLEMENT_DIR / f"settlement_supplement_{window_key}.csv"


def export_settlement_supplement_for_predictions(
    *,
    predictions_path: Path,
    output_path: Path,
    force: bool = False,
) -> Path:
    """OOF predictions に対応する連系払戻 supplement CSV を DB から出力する."""
    if output_path.is_file() and not force:
        logger.info("settlement supplement を再利用", path=str(output_path))
        return output_path

    df = pd.read_csv(predictions_path)
    if "race_id" not in df.columns:
        msg = f"predictions に race_id 列が必要である: {predictions_path}"
        raise ValueError(msg)
    race_ids = sorted(df["race_id"].astype(str).str.strip().unique().tolist())
    logger.info(
        "settlement supplement を DB から出力",
        predictions_path=str(predictions_path),
        n_races=len(race_ids),
        output_path=str(output_path),
    )
    raw_rows = fetch_payouts_for_races(race_ids)
    skip = frozenset({"win", "place"})
    filtered = [row for row in raw_rows if (row["payout_type"] or "").strip().lower() not in skip]
    records = [
        {
            "race_id": row["race_id"],
            "payout_type": (row["payout_type"] or "").strip(),
            "horse_numbers": normalize_horse_numbers_for_settlement_csv(row["horse_numbers"]),
            "payout_amount": int(row["payout_amount"]),
        }
        for row in filtered
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out = pd.DataFrame.from_records(records)
    if not out.empty:
        out = out.sort_values(["race_id", "payout_type", "horse_numbers"], kind="mergesort")
    out.to_csv(output_path, index=False)
    logger.info("settlement supplement を出力", path=str(output_path), n_rows=len(out))
    return output_path


def resolve_settlement_supplements(
    *,
    window_to_path: dict[str, Path],
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    export_missing: bool = False,
    force_export: bool = False,
) -> dict[str, Path]:
    """窓ごとの supplement CSV パスを解決する (必要なら DB export)."""
    supplements: dict[str, Path] = {}
    for window_key, pred_path in window_to_path.items():
        out_path = settlement_dir / f"settlement_supplement_{window_key}.csv"
        if export_missing or force_export:
            export_settlement_supplement_for_predictions(
                predictions_path=pred_path,
                output_path=out_path,
                force=force_export,
            )
        if out_path.is_file():
            supplements[window_key] = out_path
        else:
            logger.warning(
                "settlement supplement が無い (連系決済はスキップされうる)",
                window=window_key,
                expected_path=str(out_path),
            )
    return supplements


def _load_oof_predictions(path: Path, *, odds_contract: OofOddsContractMode | None = None) -> pd.DataFrame:
    base_required = {"race_id", "horse_number", "pred_proba", "race_date", "win_payout", "place_payout"}
    df = pd.read_csv(path)
    contract: OofOddsContractMode = odds_contract or ("t6" if PRE_RACE_ODDS_T6_COLUMN in df.columns else "legacy")
    if contract == "t6":
        validate_t6_oof_contract(df, path_label=f" ({path})")
        odds_col = resolve_purchase_odds_column(df.columns, contract="t6")
    else:
        base_required.add("odds")
        odds_col = "odds"
    missing = sorted(base_required - set(df.columns))
    if missing:
        msg = f"必須列が不足: {missing} ({path})"
        raise ValueError(msg)
    for col in ("horse_number",):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("pred_proba", odds_col):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("win_payout", "place_payout"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df = df.dropna(subset=["race_id", "horse_number", "pred_proba", odds_col])
    df["race_id"] = df["race_id"].astype(str)
    df["horse_number"] = df["horse_number"].astype(int)
    df = df[df[odds_col] > 0].copy()
    df["_purchase_odds"] = df[odds_col]
    pop_col = resolve_purchase_popularity_column(df.columns, contract=contract)
    if pop_col is not None:
        df["_purchase_popularity"] = pd.to_numeric(df[pop_col], errors="coerce")
    return df


def _bracket_by_horse_for_race(race_df: pd.DataFrame) -> dict[int, int]:
    """レース DataFrame から馬番→枠番マップを構築する. 列が無い場合は空 dict."""
    if "bracket_number" not in race_df.columns:
        return {}
    mapping: dict[int, int] = {}
    for row in race_df.to_dict(orient="records"):
        horse_number = int(row["horse_number"])
        bracket_raw = row.get("bracket_number")
        if bracket_raw is None or pd.isna(bracket_raw):
            continue
        bracket = int(bracket_raw)
        if bracket > 0:
            mapping[horse_number] = bracket
    return mapping


def _build_runners_for_race(race_df: pd.DataFrame) -> list[tuple[int, str, float, float, float | None]]:
    local = race_df.copy()
    local["blend_proba"] = local["pred_proba"]
    total = float(local["blend_proba"].sum())
    if total <= 0:
        return []
    local["win_probability"] = local["blend_proba"] / total
    local = local.sort_values(["win_probability", "horse_number"], ascending=[False, True]).head(10)
    runners: list[tuple[int, str, float, float, float | None]] = []
    for row in local.to_dict(orient="records"):
        horse_number = int(row["horse_number"])
        horse_name = str(row.get("horse_name") or f"{horse_number}番")
        pop_raw = row.get("_purchase_popularity", row.get("popularity"))
        popularity = float(pop_raw) if pop_raw is not None and not pd.isna(pop_raw) else None
        purchase_odds = float(row["_purchase_odds"])
        runners.append(
            (
                horse_number,
                horse_name,
                float(row["win_probability"]),
                purchase_odds,
                popularity,
            )
        )
    return runners


def _meta_weight_by_horse_for_oof_race(
    race_df: pd.DataFrame,
    params: PortfolioParams,
    *,
    softmax_temperature: float | None,
) -> dict[int, float] | None:
    """OOF レース行から Meta selection_weight を解決する (M-10 OOF 経路)."""
    return resolve_oof_meta_weights_by_horse(
        race_df,
        mode=params.meta_selection_weight_mode,
        temperature=softmax_temperature,
        meta_ev_separation_enabled=params.meta_ev_separation_enabled,
    )


def _apply_cover_pass_if_enabled(
    *,
    selected: SingleRaceOptimizationResult,
    candidates: list[PredictionTicket],
    ev_thresholds: Mapping[BetType, float],
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> SingleRaceOptimizationResult:
    if is_pro_tactic_profile_key(pro_race_tactic):
        return selected
    if not params.single_race_cover_pass_enabled or not selected.tickets:
        return selected
    merged = append_single_race_cover_pass(
        primary=list(selected.tickets),
        candidate_pool=candidates,
        ev_thresholds=ev_thresholds,
        params=params,
    )
    budget_cap = resolve_single_race_budget(params=params)
    if is_pro_tactic_profile_key(pro_race_tactic):
        profile = get_tactic_profile(pro_race_tactic)
        scaled = apply_tactic_stake_policy(
            tickets=merged,
            params=params,
            profile=profile,
        ).tickets
    else:
        scaled = scale_single_race_selected_stakes(merged, params=params, budget_cap=budget_cap)
    return build_single_race_result_from_tickets(selected=scaled, params=params)


def _select_tickets_for_preset_backtest(
    *,
    executable: list[PredictionTicket],
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> SingleRaceOptimizationResult:
    if is_pro_tactic_profile_key(pro_race_tactic):
        from vanguard.analysis.tactic_race_selector import select_tactic_race_tickets

        return select_tactic_race_tickets(
            candidates=executable,
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
    if params.single_race_selector_mode == "milp":
        return optimize_single_race_tickets_milp(candidates=executable, params=params)
    return optimize_single_race_tickets(candidates=executable, params=params)


def _apply_stake_policy_for_preset_backtest(
    *,
    tickets: list[PredictionTicket],
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
) -> list[PredictionTicket]:
    if not tickets:
        return tickets
    if is_pro_tactic_profile_key(pro_race_tactic):
        profile = get_tactic_profile(pro_race_tactic)
        return apply_tactic_stake_policy(tickets=tickets, params=params, profile=profile).tickets
    budget_cap = resolve_single_race_budget(params=params)
    return scale_single_race_selected_stakes(tickets, params=params, budget_cap=budget_cap)


def _ticket_rows_from_settled_race(
    *,
    race_id: str,
    race_date: str,
    tickets: list[PredictionTicket],
    race_df: pd.DataFrame,
    supplement_payout_rows: list[PayoutRow] | None,
) -> list[dict[str, object]]:
    settled, skip_reason = try_settle_tickets_with_predictions_csv(
        race_id=race_id,
        race_df=race_df,
        tickets=tickets,
        supplement_payout_rows=supplement_payout_rows,
    )
    if settled is None or skip_reason is not None:
        return []

    base_rows = payout_rows_from_predictions_race_dataframe(race_id=race_id, race_df=race_df)
    extra = [row for row in (supplement_payout_rows or []) if str(row["race_id"]).strip() == race_id]
    evaluated = evaluate_tickets_with_refund_handling(
        race_df=race_df,
        tickets=tickets,
        payout_rows=[*base_rows, *extra],
    )
    rows: list[dict[str, object]] = []
    for ticket, result in zip(tickets, evaluated, strict=True):
        rows.append(
            {
                "race_id": race_id,
                "race_date": race_date,
                "bet_amount": int(result.recommended_bet_unit),
                "payout": int(result.return_jpy),
                "profit": int(result.profit_jpy),
                "is_hit": 1 if result.is_hit else 0,
                "bet_type": ticket.bet_type,
                "horse_number": int(ticket.horse_number),
                "horse_number_2": int(ticket.horse_number_2 or 0),
                "horse_number_3": int(ticket.horse_number_3 or 0),
                "settlement_outcome": result.settlement_outcome,
            }
        )
    return rows


@dataclass(frozen=True)
class PresetRaceStructureRow:
    """BET レース 1 件分の §6.1 構造指標."""

    race_id: str
    ticket_count: int
    max_single_stake_jpy: int
    bet_type_hhi: float
    distinct_horses: int
    ticket_hit_rate: float


def compute_bet_type_hhi(tickets: Sequence[PredictionTicket]) -> float:
    """券種別 stake シェアの HHI (1.0 = 単一券種)."""
    if not tickets:
        return 0.0
    stakes_by_type: dict[str, float] = {}
    total = 0.0
    for ticket in tickets:
        stake = float(ticket.recommended_bet_unit)
        key = str(ticket.bet_type)
        stakes_by_type[key] = stakes_by_type.get(key, 0.0) + stake
        total += stake
    if total <= 0.0:
        return 0.0
    return float(sum((value / total) ** 2 for value in stakes_by_type.values()))


def _race_structure_row_from_tickets(
    *,
    race_id: str,
    tickets: list[PredictionTicket],
    hit_flags: list[bool],
) -> PresetRaceStructureRow:
    ticket_count = len(tickets)
    max_single = max((int(t.recommended_bet_unit) for t in tickets), default=0)
    hits = sum(1 for flag in hit_flags if flag)
    hit_rate = float(hits / ticket_count) if ticket_count > 0 else 0.0
    return PresetRaceStructureRow(
        race_id=race_id,
        ticket_count=ticket_count,
        max_single_stake_jpy=max_single,
        bet_type_hhi=compute_bet_type_hhi(tickets),
        distinct_horses=len(distinct_horse_numbers(tickets)),
        ticket_hit_rate=hit_rate,
    )


def collect_preset_race_structure_rows(
    *,
    df: pd.DataFrame,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
    supplement_payout_rows: list[PayoutRow] | None = None,
    max_races: int = 0,
    softmax_temperature: float | None = None,
) -> list[PresetRaceStructureRow]:
    """1 プリセット分の BET レース構造指標を収集する (§6.1 用)."""
    ev_thresholds = _ev_threshold_eri(params)
    rows: list[PresetRaceStructureRow] = []
    grouped = df.groupby("race_id", sort=False)
    for idx, (race_id, race_df) in enumerate(grouped):
        if max_races > 0 and idx >= max_races:
            break
        runners = _build_runners_for_race(race_df)
        if not runners:
            continue
        candidates = _build_ticket_candidates(
            race_id=str(race_id),
            runners=runners,
            reason_suffix="preset_backtest_milp_structure",
            params=params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
            meta_weight_by_horse=_meta_weight_by_horse_for_oof_race(
                race_df, params, softmax_temperature=softmax_temperature
            ),
        )
        executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
        selected = _select_tickets_for_preset_backtest(
            executable=executable,
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
        if not selected.tickets:
            continue
        staked = _apply_stake_policy_for_preset_backtest(
            tickets=list(selected.tickets),
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
        selected = build_single_race_result_from_tickets(selected=staked, params=params)
        final = _apply_cover_pass_if_enabled(
            selected=selected,
            candidates=candidates,
            ev_thresholds=ev_thresholds,
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
        if not final.tickets:
            continue
        settled, skip_reason = try_settle_tickets_with_predictions_csv(
            race_id=str(race_id),
            race_df=race_df,
            tickets=list(final.tickets),
            supplement_payout_rows=supplement_payout_rows,
        )
        if settled is None or skip_reason is not None:
            continue
        base_rows = payout_rows_from_predictions_race_dataframe(race_id=str(race_id), race_df=race_df)
        extra = [row for row in (supplement_payout_rows or []) if str(row["race_id"]).strip() == str(race_id)]
        evaluated = evaluate_tickets_with_refund_handling(
            race_df=race_df,
            tickets=list(final.tickets),
            payout_rows=[*base_rows, *extra],
        )
        hit_flags = [result.is_hit for result in evaluated]
        rows.append(
            _race_structure_row_from_tickets(
                race_id=str(race_id),
                tickets=list(final.tickets),
                hit_flags=hit_flags,
            )
        )
    return rows


def simulate_preset_milp_on_dataframe(
    *,
    df: pd.DataFrame,
    params: PortfolioParams,
    pro_race_tactic: ProRaceTactic,
    supplement_payout_rows: list[PayoutRow] | None = None,
    max_races: int = 0,
    softmax_temperature: float | None = None,
) -> pd.DataFrame:
    """1 プリセット分の単レース選抜 + 決済を DataFrame 上で実行し、チケット行を返す."""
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
            reason_suffix="preset_backtest_milp",
            params=params,
            bracket_by_horse=_bracket_by_horse_for_race(race_df),
            meta_weight_by_horse=_meta_weight_by_horse_for_oof_race(
                race_df, params, softmax_temperature=softmax_temperature
            ),
        )
        executable = [ticket for ticket in candidates if ticket.expected_return_index >= ev_thresholds[ticket.bet_type]]
        selected = _select_tickets_for_preset_backtest(
            executable=executable,
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
        if not selected.tickets:
            continue
        staked = _apply_stake_policy_for_preset_backtest(
            tickets=list(selected.tickets),
            params=params,
            pro_race_tactic=pro_race_tactic,
        )
        selected = build_single_race_result_from_tickets(selected=staked, params=params)
        final = _apply_cover_pass_if_enabled(
            selected=selected,
            candidates=candidates,
            ev_thresholds=ev_thresholds,
            params=params,
            pro_race_tactic=pro_race_tactic,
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


def simulate_preset_milp_backtest(
    *,
    preset_key: str,
    label: str,
    window_to_path: dict[str, Path],
    base_params: PortfolioParams,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
    force_milp: bool = False,
) -> PresetMetrics:
    """1 プリセット分の MILP フル BT を全 OOF 窓で実行する."""
    params = portfolio_params_for_preset_milp(base_params, preset_key, force_milp=force_milp)
    tactic = DASHBOARD_PRESET_TO_TACTIC[preset_key]
    softmax_temperature = load_meta_softmax_temperature() if params.meta_selection_weight_mode == "softmax" else None
    all_tickets: list[pd.DataFrame] = []
    supplements = settlement_supplements or {}

    for window_key, pred_path in window_to_path.items():
        df = _load_oof_predictions(pred_path)
        supplement_rows: list[PayoutRow] | None = None
        supplement_path = supplements.get(window_key)
        if supplement_path is not None and supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)
        window_tickets = simulate_preset_milp_on_dataframe(
            df=df,
            params=params,
            pro_race_tactic=tactic,
            supplement_payout_rows=supplement_rows,
            max_races=max_races_per_window,
            softmax_temperature=softmax_temperature,
        )
        if not window_tickets.empty:
            all_tickets.append(window_tickets)

    combined = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    summary = _summarize_simulation_tickets(combined)
    return _preset_metrics_from_summary(key=preset_key, label=label, summary=summary)


def build_preset_backtest_milp_artifact(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    max_races_per_window: int = 0,
    force_milp: bool = False,
) -> PresetBacktestMilpArtifact:
    """4 プリセットの single_race フル BT 結果を生成する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    presets: list[PresetMetrics] = []
    selector_by_preset: dict[str, str] = {}
    for key, label in BACKTEST_PRESET_KEYS:
        logger.info("プリセット MILP フル BT 開始", preset=key)
        preset_params = portfolio_params_for_preset_milp(base_params, key, force_milp=force_milp)
        selector_by_preset[key] = str(preset_params.single_race_selector_mode)
        metrics = simulate_preset_milp_backtest(
            preset_key=key,
            label=label,
            window_to_path=resolved_windows,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=max_races_per_window,
            force_milp=force_milp,
        )
        presets.append(metrics)
        logger.info(
            "プリセット MILP フル BT 完了",
            preset=key,
            available=metrics.get("available"),
            n_bets=metrics.get("n_bets"),
            roi=metrics.get("roi"),
        )

    supplement_meta = {key: str(path) for key, path in (settlement_supplements or {}).items()}
    v2_enabled = True
    selector_note = (
        "OOF 固定予測 + v3 TacticProfile (selector per tactic, stake policy, cover OFF for PRO 四戦術)."
        if v2_enabled and not force_milp
        else "OOF 固定予測 + single_race_opt MILP + 決済 (legacy all-milp)."
    )
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "single_race_milp",
        "approach_version": APPROACH_B_VERSION,
        "note": selector_note,
        "params_toml": str(params_toml),
        "selector_mode": "per_tactic" if v2_enabled and not force_milp else "milp",
        "selector_per_tactic": bool(v2_enabled and not force_milp),
        "selector_by_preset": selector_by_preset,
        "tactic_profile_v2": v2_enabled,
        "windows": {key: str(path) for key, path in resolved_windows.items()},
        "settlement_supplements": supplement_meta,
        "presets": presets,
    }


def write_preset_backtest_milp_artifact(
    artifact: PresetBacktestMilpArtifact,
    *,
    output_path: Path = DEFAULT_ARTIFACT_PATH,
) -> Path:
    """artifact JSON を書き出す."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return output_path


def load_preset_backtest_milp_meta(
    *,
    artifact_path: Path = DEFAULT_ARTIFACT_PATH,
) -> dict[str, Any] | None:
    """artifact のメタ情報を返す."""
    if not artifact_path.is_file():
        return None
    raw: dict[str, Any] = json.loads(artifact_path.read_text(encoding="utf-8"))
    return {
        "approach": raw.get("approach"),
        "approach_version": raw.get("approach_version"),
        "note": raw.get("note"),
        "params_toml": raw.get("params_toml"),
        "selector_mode": raw.get("selector_mode"),
        "selector_per_tactic": raw.get("selector_per_tactic"),
        "selector_by_preset": raw.get("selector_by_preset"),
        "tactic_profile_v2": raw.get("tactic_profile_v2"),
        "windows": raw.get("windows"),
        "settlement_supplements": raw.get("settlement_supplements"),
        "generated_at": raw.get("generated_at"),
    }


def load_preset_backtest_milp_artifact(
    *,
    artifact_path: Path = DEFAULT_ARTIFACT_PATH,
) -> list[PresetMetrics] | None:
    """キャッシュ済み MILP preset BT 結果を読み込む."""
    if not artifact_path.is_file():
        return None
    raw: dict[str, Any] = json.loads(artifact_path.read_text(encoding="utf-8"))
    presets_raw = raw.get("presets")
    if not isinstance(presets_raw, list):
        return None
    presets: list[PresetMetrics] = []
    for item in presets_raw:
        if isinstance(item, dict) and isinstance(item.get("key"), str):
            presets.append(item)  # type: ignore[arg-type]
    return presets if presets else None


def run_and_save_preset_backtest_milp(
    *,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_to_path: dict[str, Path] | None = None,
    settlement_supplements: dict[str, Path] | None = None,
    export_settlement: bool = False,
    force_settlement_export: bool = False,
    settlement_dir: Path = DEFAULT_SETTLEMENT_DIR,
    max_races_per_window: int = 0,
    force_milp: bool = False,
    output_path: Path = DEFAULT_ARTIFACT_PATH,
) -> PresetBacktestMilpArtifact:
    """Approach B を実行して artifact を保存する."""
    resolved_windows = resolve_oof_window_paths(windows=window_to_path)
    if resolved_windows is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)

    supplements = settlement_supplements
    if supplements is None:
        supplements = resolve_settlement_supplements(
            window_to_path=resolved_windows,
            settlement_dir=settlement_dir,
            export_missing=export_settlement,
            force_export=force_settlement_export,
        )

    artifact = build_preset_backtest_milp_artifact(
        params_toml=params_toml,
        window_to_path=resolved_windows,
        settlement_supplements=supplements,
        max_races_per_window=max_races_per_window,
        force_milp=force_milp,
    )
    write_preset_backtest_milp_artifact(artifact, output_path=output_path)
    return artifact
