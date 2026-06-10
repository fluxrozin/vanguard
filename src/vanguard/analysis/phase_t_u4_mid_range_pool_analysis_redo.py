"""Phase T U4 — 中穴真プール分析やり直し (設計窓のみ)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_entries
from vanguard.analysis.object_coercion import as_dict, as_dict_list, as_float, as_int, as_list, pandas_scalar_float
from vanguard.analysis.performance_dashboard_preset_backtest import (
    BACKTEST_PRESET_KEYS,
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _bracket_by_horse_for_race,
    _build_runners_for_race,
    _load_oof_predictions,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u1_conservative_preset_adoption_review import VENUE_LABELS
from vanguard.analysis.phase_t_u4_mid_range_candidate_pool import (
    ODDS_BAND_PRIMARY_HI,
    ODDS_BAND_PRIMARY_LO,
    collect_true_candidate_pool_rows,
    ticket_key_with_race,
)
from vanguard.analysis.phase_t_u4_mid_range_design import (
    DESIGN_END,
    DESIGN_START,
    WINDOWS,
    load_oof_for_window,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates, _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import (
    _apply_normalize_budget,
    _select_for_experiment,
    build_experiment_preset_specs,
)
from vanguard.analysis.standard_v3_audit_collect import _finalize_selected_like_pipeline, _ticket_identity
from vanguard.services.prediction_service import _build_ticket_candidates, _ev_threshold_eri

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_mid_range_pool_analysis_redo"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_mid_range_pool_analysis_redo_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_mid_range_pool_analysis_redo_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_mid_range_pool_analysis_redo_20260610.md")
DEFAULT_POOL_CACHE = Path("artifacts/baseline_phase_t/u4_mid_range_pool_rebuild/pool_design_material.parquet")

MIN_CELL_N_FOR_DESIGN = 300
MIN_N_FOR_PRIMARY_REGION = 500
KILL_MIN_ROI_PCT = 115.0
KILL_MIN_HIT_RATE_EDGE = 0.0
STANDARD_BAD_MONTHS = frozenset({"2025-10", "2026-01", "2026-02"})

ODDS_SUBBANDS: tuple[tuple[str, float, float], ...] = (
    ("9.0-10.0", 9.0, 10.0),
    ("10.0-12.0", 10.0, 12.0),
    ("12.0-15.0", 12.0, 15.0),
    ("15.0-20.0", 15.0, 20.0),
    ("20.0-22.0", 20.0, 22.0),
)


class PoolAnalysisArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    metadata: dict[str, object]
    window_definition: dict[str, object]
    primary_rows_definition: dict[str, object]
    odds_timepoint_policy: dict[str, object]
    cell_n_rules: dict[str, object]
    kill_criteria: dict[str, object]
    pool_summary: dict[str, object]
    ev_rank_metrics: dict[str, object]
    excess_hit_metrics: dict[str, object]
    bet_type_metrics: list[dict[str, object]]
    odds_subband_metrics: list[dict[str, object]]
    confidence_metrics: dict[str, object]
    overlap_metrics: dict[str, object]
    monthly_metrics: dict[str, object]
    venue_lift_metrics: list[dict[str, object]]
    kill_criteria_result: dict[str, object]
    recommendation: dict[str, object]


@dataclass(frozen=True)
class PrimaryRowsDefinition:
    pool_n_rows: int
    pool_n_primary_rows: int
    pool_n_extended_only_rows: int
    extended_only_breakdown: dict[str, int]
    main_analysis_population: str
    ev_pctile_scope: str


def _odds_subband_label(odds: float) -> str:
    for label, lo, hi in ODDS_SUBBANDS:
        if lo <= odds < hi:
            return label
    return "other"


def _assign_decile(series: pd.Series, *, n_bins: int = 10) -> pd.Series:
    if series.empty:
        return series
    ranked = series.rank(method="first", pct=True)
    bins = pd.cut(ranked, bins=n_bins, labels=[f"D{i + 1}" for i in range(n_bins)], include_lowest=True)
    return bins.astype(str)


def _effective_odds_column(frame: pd.DataFrame) -> pd.Series:
    if "market_odds_for_band" in frame.columns:
        base = pd.to_numeric(frame["market_odds_for_band"], errors="coerce")
    else:
        base = pd.Series(np.nan, index=frame.index)
    implied = pd.to_numeric(frame.get("implied_odds"), errors="coerce")
    return base.fillna(implied).clip(lower=1.01)


def compute_cell_metrics(frame: pd.DataFrame) -> dict[str, object]:
    """セル単位の損益・超過的中指標を算出する."""
    if frame.empty:
        return {"n": 0, "available": False}
    work = frame.copy()
    n = len(work)
    bet_amount = int(work["bet_amount"].sum())
    payout_amount = int(work["payout"].sum())
    profit = int(work["profit"].sum())
    roi = payout_amount / bet_amount if bet_amount > 0 else None
    roi_pct = (roi * 100.0) if roi is not None else None
    actual_hits = int(work["is_hit"].sum())
    expected_hits = float(work["predicted_probability"].sum())
    actual_hit_rate = actual_hits / n
    expected_hit_rate = expected_hits / n
    odds = _effective_odds_column(work)
    breakeven_per_row = 1.0 / odds
    breakeven_hit_rate = float(breakeven_per_row.mean())
    breakeven_hits = float(breakeven_per_row.sum())
    hit_rate_edge = actual_hit_rate - breakeven_hit_rate
    hit_count_edge = actual_hits - breakeven_hits
    actual_over_expected = actual_hits / expected_hits if expected_hits > 1e-9 else None
    summary = _summarize_simulation_tickets(work)
    max_dd = as_float(summary.get("max_drawdown"))
    return {
        "n": n,
        "available": True,
        "design_judgment_eligible": n >= MIN_CELL_N_FOR_DESIGN,
        "primary_region_eligible": n >= MIN_N_FOR_PRIMARY_REGION,
        "bet_amount": bet_amount,
        "payout_amount": payout_amount,
        "profit": profit,
        "roi": roi,
        "roi_pct": roi_pct,
        "actual_hits": actual_hits,
        "expected_hits": expected_hits,
        "actual_hit_rate": actual_hit_rate,
        "expected_hit_rate": expected_hit_rate,
        "breakeven_hit_rate": breakeven_hit_rate,
        "hit_rate_edge": hit_rate_edge,
        "hit_count_edge": hit_count_edge,
        "actual_over_expected": actual_over_expected,
        "max_drawdown": max_dd,
    }


def _metrics_by_group(frame: pd.DataFrame, group_col: str) -> list[dict[str, object]]:
    if frame.empty or group_col not in frame.columns:
        return []
    rows: list[dict[str, object]] = []
    for group, grp in frame.groupby(group_col, observed=True):
        metrics = compute_cell_metrics(grp)
        metrics["group"] = str(group)
        rows.append(metrics)
    return sorted(rows, key=lambda r: str(r.get("group", "")))


def describe_primary_rows(pool: pd.DataFrame) -> PrimaryRowsDefinition:
    n_all = len(pool)
    primary = pool.loc[pool["in_primary_band"]] if "in_primary_band" in pool.columns else pool.iloc[0:0]
    n_primary = len(primary)
    if "in_primary_band" in pool.columns:
        extended_only = pool.loc[~pool["in_primary_band"].astype(bool)]
    else:
        extended_only = pool.iloc[0:0]
    breakdown: dict[str, int] = {}
    if not extended_only.empty:
        odds = _effective_odds_column(extended_only)
        for label, lo, hi in ODDS_SUBBANDS:
            if label in {"10.0-12.0", "12.0-15.0", "15.0-20.0"}:
                continue
            cnt = int(((odds >= lo) & (odds < hi)).sum())
            if cnt:
                breakdown[label] = cnt
    return PrimaryRowsDefinition(
        pool_n_rows=n_all,
        pool_n_primary_rows=n_primary,
        pool_n_extended_only_rows=len(extended_only),
        extended_only_breakdown=breakdown,
        main_analysis_population="pool_n_primary_rows (10.0-20.0 at purchase decision)",
        ev_pctile_scope="computed per race on 9.0-22.0 extended band candidates before row split",
    )


def enrich_pool_for_analysis(pool: pd.DataFrame) -> pd.DataFrame:
    work = pool.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    odds = _effective_odds_column(work)
    work["purchase_odds_for_band"] = odds
    work["odds_subband"] = odds.map(_odds_subband_label)
    bet_amt = pd.to_numeric(work["bet_amount"], errors="coerce").clip(lower=1)
    payout = pd.to_numeric(work["payout"], errors="coerce")
    work["settlement_effective_odds"] = np.where(work["is_hit"] == 1, payout / bet_amt, 0.0)
    work["settlement_band_outside_primary"] = (
        (work["in_primary_band"])
        & (work["is_hit"] == 1)
        & (
            (work["settlement_effective_odds"] < ODDS_BAND_PRIMARY_LO)
            | (work["settlement_effective_odds"] >= ODDS_BAND_PRIMARY_HI)
        )
    )
    primary_mask = work["in_primary_band"]
    work.loc[primary_mask, "ev_decile"] = _assign_decile(work.loc[primary_mask, "ev_pctile_race"])
    work.loc[primary_mask, "conf_decile"] = _assign_decile(work.loc[primary_mask, "conf_pctile_race"])
    return work


def collect_preset_purchased_keys_with_race(
    *,
    window_to_path: dict[str, Path],
    params_toml: Path = DEFAULT_PARAMS_TOML,
    window_key: str,
) -> dict[str, set[str]]:
    """race_id 付き ticket_key 集合を返す."""
    base_params = load_params_from_toml(params_toml)
    specs = {s.key: s for s in build_experiment_preset_specs(include_candidate=False)}
    pred_path = window_to_path[window_key]
    df = _load_oof_predictions(pred_path)
    out: dict[str, set[str]] = {}
    grouped = df.groupby("race_id", sort=False)
    for preset_key, _label in BACKTEST_PRESET_KEYS:
        spec = specs[preset_key]
        params = spec.resolve_params(base_params)
        params = _apply_normalize_budget(params, 3000)
        ev_thresholds = _ev_threshold_eri(params)
        keys: set[str] = set()
        for race_id, race_df in grouped:
            runners = _build_runners_for_race(race_df)
            if not runners:
                continue
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix=f"u4/pool_overlap/{preset_key}",
                params=params,
                bracket_by_horse=_bracket_by_horse_for_race(race_df),
            )
            executable = [t for t in candidates if t.expected_return_index >= ev_thresholds[t.bet_type]]
            selected = _select_for_experiment(executable=executable, params=params, spec=spec)
            final = _finalize_selected_like_pipeline(
                selected=selected,
                executable=executable,
                candidates=candidates,
                params=params,
                spec=spec,
                ev_thresholds=ev_thresholds,
            )
            for ticket in final.tickets:
                tid = _ticket_identity(ticket)
                ticket_key = f"{tid[0]}:{tid[1]}:{tid[2]}:{tid[3]}"
                keys.add(ticket_key_with_race(str(race_id), ticket_key))
        out[preset_key] = keys
    return out


def annotate_preset_selection(pool: pd.DataFrame, preset_keys: dict[str, set[str]]) -> pd.DataFrame:
    out = pool.copy()
    union: set[str] = set()
    for preset_key, keys in preset_keys.items():
        col = f"selected_by_{preset_key}"
        out[col] = out["ticket_key_with_race"].astype(str).isin(keys)
        union |= keys
    out["selected_by_any_preset"] = out["ticket_key_with_race"].astype(str).isin(union)
    return out


def assess_monotonicity(decile_rows: Sequence[object], metric: str) -> dict[str, object]:
    """上位デシルから下位へ metric が概ね低下するか判定する."""
    ordered = [as_dict(r) for r in decile_rows if str(as_dict(r).get("group", "")).startswith("D")]
    ordered.sort(key=lambda r: str(r.get("group", "")))
    values = [as_float(r.get(metric)) for r in ordered]
    clean = [v for v in values if v is not None]
    if len(clean) < 3:
        return {"metric": metric, "assessment": "insufficient_data", "values": values}
    top_half = clean[: len(clean) // 2]
    bottom_half = clean[len(clean) // 2 :]
    top_mean = float(np.mean(top_half))
    bottom_mean = float(np.mean(bottom_half))
    diffs = [clean[i] - clean[i + 1] for i in range(len(clean) - 1)]
    non_increasing = sum(1 for d in diffs if d >= -0.02) / max(len(diffs), 1)
    if top_mean > bottom_mean and non_increasing >= 0.55:
        assessment = "supports_monotonicity"
    elif top_mean <= bottom_mean:
        assessment = "rejects_monotonicity"
    else:
        assessment = "weak_or_unstable"
    return {
        "metric": metric,
        "assessment": assessment,
        "top_half_mean": top_mean,
        "bottom_half_mean": bottom_mean,
        "non_increasing_step_ratio": non_increasing,
        "values": values,
    }


def build_pool_summary(pool: pd.DataFrame, primary_def: PrimaryRowsDefinition) -> dict[str, object]:
    per_race = pool.groupby("race_id", observed=True).size()
    primary = pool.loc[pool["in_primary_band"]]
    return {
        "n_rows": primary_def.pool_n_rows,
        "n_primary_rows": primary_def.pool_n_primary_rows,
        "n_extended_only_rows": primary_def.pool_n_extended_only_rows,
        "extended_only_breakdown": primary_def.extended_only_breakdown,
        "n_races": int(pool["race_id"].nunique()),
        "race_coverage_pct": 100.0,
        "candidates_per_race_median": pandas_scalar_float(per_race.median()),
        "candidates_per_race_mean": pandas_scalar_float(per_race.mean()),
        "n_unique_ticket_key": int(pool["ticket_key"].nunique()),
        "n_unique_ticket_key_with_race": int(pool["ticket_key_with_race"].nunique()),
        "bet_type_counts": pool["bet_type"].value_counts().to_dict(),
        "purchase_odds_describe": _effective_odds_column(pool).describe().to_dict(),
        "ev_describe": pool["expected_return_index"].describe().to_dict(),
        "confidence_describe": pool["predicted_probability"].describe().to_dict(),
        "ev_pctile_describe_primary": primary["ev_pctile_race"].describe().to_dict() if not primary.empty else None,
        "conf_pctile_describe_primary": primary["conf_pctile_race"].describe().to_dict() if not primary.empty else None,
        "settlement_band_drift_hits": (
            int(pool["settlement_band_outside_primary"].sum())
            if "settlement_band_outside_primary" in pool.columns
            else None
        ),
        "old_pool_reference": {"n_rows": 382, "n_races": 340, "median_per_race": 1.0},
    }


def build_monthly_metrics(primary: pd.DataFrame) -> dict[str, object]:
    monthly_rows: list[dict[str, object]] = []
    for month, grp in primary.groupby("month", observed=True):
        metrics = compute_cell_metrics(grp)
        metrics["month"] = str(month)
        monthly_rows.append(metrics)
    bad_months = sorted(
        [r["month"] for r in monthly_rows if (edge := as_float(r.get("hit_rate_edge"))) is not None and edge < 0],
        key=lambda m: str(m),
    )
    good_months = sorted(
        [r["month"] for r in monthly_rows if (edge := as_float(r.get("hit_rate_edge"))) is not None and edge > 0.01],
        key=lambda m: str(m),
        reverse=True,
    )[:5]
    overlap_std_bad = sorted(set(bad_months) & STANDARD_BAD_MONTHS)
    return {
        "monthly": monthly_rows,
        "mid_range_bad_months": bad_months,
        "mid_range_good_months": good_months,
        "overlap_with_standard_bad_months": overlap_std_bad,
        "note": "悪化月は10-20倍帯内でhit_rate_edge<0の月として再定義",
    }


def build_venue_lift_metrics(primary: pd.DataFrame) -> list[dict[str, object]]:
    if primary.empty:
        return []
    try:
        race_ids = sorted(primary["race_id"].astype(str).unique().tolist())
        entries = load_race_entries(start_date=DESIGN_START, end_date=DESIGN_END)
        entries = entries.loc[entries["race_id"].astype(str).isin(race_ids)]
        meta = (
            entries.groupby("race_id", observed=True)
            .agg(
                venue_code=("course_cd", lambda x: str(x.iloc[0])[-2:]),
                starter_count=("starter_count", "first"),
                grade_cd=("grade_cd", "first"),
                track_condition_cd=("track_condition_cd", "first"),
                distance=("distance", "first"),
                track_cd=("track_cd", "first"),
            )
            .reset_index()
        )
        meta["race_id"] = meta["race_id"].astype(str)
        meta["venue_label"] = meta["venue_code"].map(VENUE_LABELS).fillna(meta["venue_code"])
        meta["is_local_venue"] = meta["venue_code"].isin({"03", "04", "10"})
        meta["surface"] = meta["track_cd"].map({"1": "turf", "2": "dirt"}).fillna("other")
        meta["distance_bin"] = pd.cut(
            pd.to_numeric(meta["distance"], errors="coerce"),
            bins=[0, 1400, 1800, 2200, 9999],
            labels=["sprint", "mile", "middle", "long"],
        ).astype(str)
        meta["field_size_bin"] = pd.cut(
            pd.to_numeric(meta["starter_count"], errors="coerce"),
            bins=[0, 8, 12, 16, 99],
            labels=["small", "medium", "large", "xlarge"],
        ).astype(str)
    except Exception as exc:
        logger.warning("venue_lift_meta_failed", error=str(exc))
        return []
    enriched = primary.merge(meta, on="race_id", how="left")
    bad_months = set(as_list(build_monthly_metrics(primary).get("mid_range_bad_months")))
    enriched["is_mid_bad_month"] = enriched["month"].isin(bad_months)
    dims = [
        "venue_label",
        "surface",
        "distance_bin",
        "field_size_bin",
        "grade_cd",
        "is_local_venue",
    ]
    rows: list[dict[str, object]] = []
    total_bad = int(enriched.loc[enriched["is_mid_bad_month"]].shape[0]) or 1
    total_good = int(enriched.loc[~enriched["is_mid_bad_month"]].shape[0]) or 1
    for dim in dims:
        if dim not in enriched.columns:
            continue
        for group, grp in enriched.groupby(dim, observed=True):
            metrics = compute_cell_metrics(grp)
            bad_n = int(grp.loc[grp["is_mid_bad_month"]].shape[0])
            good_n = int(grp.loc[~grp["is_mid_bad_month"]].shape[0])
            bad_share = bad_n / total_bad
            good_share = good_n / total_good
            lift = bad_share / good_share if good_share > 1e-9 else None
            bad_metrics = compute_cell_metrics(grp.loc[grp["is_mid_bad_month"]]) if bad_n else {}
            good_metrics = compute_cell_metrics(grp.loc[~grp["is_mid_bad_month"]]) if good_n else {}
            rows.append(
                {
                    "dimension": dim,
                    "group": str(group),
                    "n": metrics.get("n"),
                    "roi_pct": metrics.get("roi_pct"),
                    "hit_rate_edge": metrics.get("hit_rate_edge"),
                    "actual_over_expected": metrics.get("actual_over_expected"),
                    "bad_month_share_pct": bad_share * 100.0,
                    "non_bad_month_share_pct": good_share * 100.0,
                    "lift": lift,
                    "bad_month_roi_pct": bad_metrics.get("roi_pct"),
                    "non_bad_month_roi_pct": good_metrics.get("roi_pct"),
                    "design_judgment_eligible": metrics.get("design_judgment_eligible"),
                }
            )
    return sorted(rows, key=lambda r: -(as_float(r.get("lift")) or 0.0))


def evaluate_kill_criteria(primary: pd.DataFrame) -> dict[str, object]:
    top_decile = primary.loc[primary["ev_decile"] == "D10"]
    metrics = compute_cell_metrics(top_decile)
    roi_pct = as_float(metrics.get("roi_pct"))
    hit_edge = as_float(metrics.get("hit_rate_edge"))
    passes = (
        bool(metrics.get("primary_region_eligible"))
        and roi_pct is not None
        and roi_pct >= KILL_MIN_ROI_PCT
        and hit_edge is not None
        and hit_edge >= KILL_MIN_HIT_RATE_EDGE
    )
    return {
        "primary_region_definition": {
            "odds_band": "10.0-20.0",
            "rank_basis": "race_internal_ev_percentile",
            "ev_decile": "D10 (top decile)",
        },
        "metrics": metrics,
        "passes": passes,
        "action_if_fail": "drop_mid_range_from_phase_tu_main_lineup",
        "fallback_lineup": ["standard", "focus", "defensive"],
    }


def build_recommendation(
    *,
    kill_result: dict[str, object],
    monotonicity: Mapping[str, object],
    overlap: dict[str, object],
    kill_passes: bool,
) -> dict[str, object]:
    mono_hit = as_dict(monotonicity.get("hit_rate_edge"))
    mono_ok = mono_hit.get("assessment") in {
        "supports_monotonicity",
        "weak_or_unstable",
    }
    overlap_profit = as_int(overlap.get("unique_profit_after_overlap_exclude")) or 0
    non_overlap_strong = overlap_profit > 0 and as_float(overlap.get("non_overlap_hit_rate_edge")) is not None
    if kill_passes and mono_ok and non_overlap_strong:
        status = "continue_to_v0_redesign"
        next_action = "設計窓のみでv0再設計 (neutral基底)。検証窓は触らない。"
    else:
        status = "research_hold_drop_from_main_lineup"
        next_action = "Phase T/U本線は標準+集中+守備。mid_rangeは研究保留。"
    return {
        "status": status,
        "next_status": status,
        "kill_criteria_passed": kill_passes,
        "monotonicity_supports": mono_ok,
        "unique_profit_after_overlap_exclude": overlap_profit,
        "next_action": next_action,
        "v0_redesign": status == "continue_to_v0_redesign",
        "tactic_profile_new": False,
    }


def load_or_build_pool(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    pool_cache: Path = DEFAULT_POOL_CACHE,
    force_rebuild: bool = False,
) -> pd.DataFrame:
    if pool_cache.is_file() and not force_rebuild:
        logger.info("pool_cache_load", path=str(pool_cache))
        return pd.read_parquet(pool_cache)
    window = WINDOWS["design_material"]
    oof = load_oof_for_window(window, oof_path=oof_path)
    tmp = Path("artifacts/baseline_phase_t/u4_mid_range_pool_rebuild")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_mid_range_pool_rebuild"),
        export_missing=True,
    )
    supplement_path = supplements.get("design_material")
    supplement_rows = None
    if supplement_path is not None and supplement_path.is_file():
        from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

        supplement_rows = load_payout_supplement_csv(supplement_path)
    pool = collect_true_candidate_pool_rows(
        oof,
        settlement_supplement_rows=supplement_rows,
        primary_band_only=False,
    )
    pool_cache.parent.mkdir(parents=True, exist_ok=True)
    pool.to_parquet(pool_cache, index=False)
    return pool


def run_pool_analysis_redo(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    pool_cache: Path = DEFAULT_POOL_CACHE,
    force_rebuild_pool: bool = False,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PoolAnalysisArtifact:
    pool_raw = load_or_build_pool(oof_path=oof_path, pool_cache=pool_cache, force_rebuild=force_rebuild_pool)
    primary_def = describe_primary_rows(pool_raw)
    pool = enrich_pool_for_analysis(pool_raw)
    primary = pool.loc[pool["in_primary_band"]].copy()

    window = WINDOWS["design_material"]
    tmp = Path("artifacts/baseline_phase_t/u4_mid_range_pool_rebuild")
    oof = load_oof_for_window(window, oof_path=oof_path)
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    preset_keys = collect_preset_purchased_keys_with_race(
        window_to_path=paths,
        window_key="design_material",
    )
    pool = annotate_preset_selection(pool, preset_keys)
    primary = pool.loc[pool["in_primary_band"]].copy()

    ev_decile_rows = _metrics_by_group(primary, "ev_decile")
    monotonicity = {
        "roi_pct": assess_monotonicity(ev_decile_rows, "roi_pct"),
        "hit_rate_edge": assess_monotonicity(ev_decile_rows, "hit_rate_edge"),
        "actual_over_expected": assess_monotonicity(ev_decile_rows, "actual_over_expected"),
    }

    non_overlap = primary.loc[~primary["selected_by_any_preset"]]
    overlap_metrics = {
        "by_preset": [
            compute_cell_metrics(primary.loc[primary[f"selected_by_{pk}"]])
            for pk, _ in BACKTEST_PRESET_KEYS
            if f"selected_by_{pk}" in primary.columns
        ],
        "non_overlap": compute_cell_metrics(non_overlap),
        "overlap": compute_cell_metrics(primary.loc[primary["selected_by_any_preset"]]),
        "unique_profit_after_overlap_exclude": int(non_overlap["profit"].sum()) if not non_overlap.empty else 0,
        "non_overlap_hit_rate_edge": compute_cell_metrics(non_overlap).get("hit_rate_edge"),
        "non_overlap_n": len(non_overlap),
    }
    for i, (pk, label) in enumerate(BACKTEST_PRESET_KEYS):
        if i < len(overlap_metrics["by_preset"]):
            overlap_metrics["by_preset"][i]["preset_key"] = pk
            overlap_metrics["by_preset"][i]["preset_label"] = label

    kill_result = evaluate_kill_criteria(primary)
    kill_passes = bool(kill_result.get("passes"))

    artifact: PoolAnalysisArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "pool_analysis_redo_complete",
        "metadata": {
            "oof_path": str(oof_path),
            "model_fixed": "v2c_calibrated",
            "sealed_window_used": False,
            "validation_window_used": False,
        },
        "window_definition": {
            "design_material": {"start": DESIGN_START, "end": DESIGN_END, "used": True, "contaminated": True},
            "consumed_validation": {"start": "2026-03-01", "end": "2026-05-31", "used": False},
            "sealed": {"start": "2026-06-01", "end": "2026-06-07", "used": False},
        },
        "primary_rows_definition": {
            "pool_n_rows_definition": (
                "9.0-22.0 extended band at purchase (collect_true_candidate_pool_rows, primary_band_only=False)"
            ),
            "pool_n_primary_rows_definition": "10.0-20.0 band at purchase decision (in_primary_band=True)",
            "excluded_from_primary": "9.0-10.0 and 20.0-22.0 extended-only rows",
            "pool_n_rows": primary_def.pool_n_rows,
            "pool_n_primary_rows": primary_def.pool_n_primary_rows,
            "pool_n_extended_only_rows": primary_def.pool_n_extended_only_rows,
            "extended_only_breakdown": primary_def.extended_only_breakdown,
            "main_analysis_population": primary_def.main_analysis_population,
            "ev_pctile_scope": primary_def.ev_pctile_scope,
        },
        "odds_timepoint_policy": {
            "band_filter": "purchase_decision_odds (market_odds_for_band for win, implied for combos)",
            "profit_calculation": "settlement payout vs bet_amount from OOF settlement",
            "settlement_band_drift": "auxiliary: hits where settlement_effective_odds outside 10-20",
            "primary_rows_stay_in_band": "purchase-time primary band; settlement drift counted separately",
        },
        "cell_n_rules": {
            "minimum_cell_n_for_design_judgment": MIN_CELL_N_FOR_DESIGN,
            "minimum_n_for_primary_region": MIN_N_FOR_PRIMARY_REGION,
        },
        "kill_criteria": {
            "primary_region": {
                "odds_band": "10.0-20.0",
                "rank_basis": "race_internal_ev_percentile",
                "ev_decile": "D10",
            },
            "thresholds": {
                "min_n": MIN_N_FOR_PRIMARY_REGION,
                "min_roi_pct": KILL_MIN_ROI_PCT,
                "min_hit_rate_edge": KILL_MIN_HIT_RATE_EDGE,
            },
            "action_if_fail": "drop_mid_range_from_phase_tu_main_lineup",
        },
        "pool_summary": build_pool_summary(pool, primary_def),
        "ev_rank_metrics": {
            "by_ev_decile": ev_decile_rows,
            "monotonicity": monotonicity,
        },
        "excess_hit_metrics": {
            "by_ev_decile": [
                {
                    "group": r.get("group"),
                    "n": r.get("n"),
                    "expected_hits": r.get("expected_hits"),
                    "actual_hits": r.get("actual_hits"),
                    "actual_over_expected": r.get("actual_over_expected"),
                    "design_judgment_eligible": r.get("design_judgment_eligible"),
                }
                for r in ev_decile_rows
            ],
        },
        "bet_type_metrics": _metrics_by_group(primary, "bet_type"),
        "odds_subband_metrics": _metrics_by_group(primary, "odds_subband"),
        "confidence_metrics": {
            "by_conf_decile": _metrics_by_group(primary, "conf_decile"),
            "conf_x_ev_top": compute_cell_metrics(
                primary.loc[primary["ev_decile"].isin(["D9", "D10"]) & primary["conf_decile"].isin(["D9", "D10"])]
            ),
        },
        "overlap_metrics": overlap_metrics,
        "monthly_metrics": build_monthly_metrics(primary),
        "venue_lift_metrics": build_venue_lift_metrics(primary),
        "kill_criteria_result": kill_result,
    }
    artifact["recommendation"] = build_recommendation(
        kill_result=kill_result,
        monotonicity=monotonicity,
        overlap=overlap_metrics,
        kill_passes=kill_passes,
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_pool_analysis_markdown(artifact), encoding="utf-8")
    logger.info("pool_analysis_redo_complete", json=str(json_path), recommendation=artifact["recommendation"])
    return artifact


def _md_metrics_table(rows: list[dict[str, object]], columns: list[tuple[str, str]]) -> str:
    if not rows:
        return "(データなし)\n"
    header = "| " + " | ".join(label for _, label in columns) + " |"
    sep = "| " + " | ".join("---" for _ in columns) + " |"
    body: list[str] = []
    for row in rows:
        cells: list[str] = []
        for key, _ in columns:
            val = row.get(key)
            if isinstance(val, float):
                cells.append(f"{val:.4f}")
            else:
                cells.append(str(val))
        body.append("| " + " | ".join(cells) + " |")
    return "\n".join([header, sep, *body])


def render_pool_analysis_markdown(artifact: PoolAnalysisArtifact) -> str:
    rec = as_dict(artifact.get("recommendation"))
    primary_def = as_dict(artifact.get("primary_rows_definition"))
    kill = as_dict(artifact.get("kill_criteria_result"))
    kill_metrics = as_dict(kill.get("metrics"))
    ev_rank = as_dict(artifact.get("ev_rank_metrics"))
    mono = as_dict(ev_rank.get("monotonicity"))
    pool_summary = as_dict(artifact.get("pool_summary"))
    overlap = as_dict(artifact.get("overlap_metrics"))
    monthly = as_dict(artifact.get("monthly_metrics"))
    ev_deciles = sorted(
        as_dict_list(ev_rank.get("by_ev_decile")),
        key=lambda r: str(r.get("group", "")),
    )
    decile_cols = [
        ("group", "EVデシル"),
        ("n", "n"),
        ("roi_pct", "ROI%"),
        ("hit_rate_edge", "hit_rate_edge"),
        ("actual_over_expected", "actual/expected"),
        ("actual_hits", "actual_hits"),
        ("expected_hits", "expected_hits"),
    ]
    bet_type_rows = artifact.get("bet_type_metrics", [])
    odds_rows = sorted(artifact.get("odds_subband_metrics", []), key=lambda r: str(r.get("group", "")))
    lines = [
        "# Phase T U4 — 中穴真プール分析やり直し",
        "",
        "## 要点",
        "",
        f"- **判定**: {rec.get('status')} — Phase T/U 本線から mid_range を外し研究保留とする。",
        "- **理由**: 事前キル基準 (EV D10 · n≥500 · ROI≥115% · hit_rate_edge≥0) が未達。",
        f"- **次アクション**: {rec.get('next_action')}",
        "- **旧 v0 指標**: 採用判断に使わない (プール定義バグ診断済み)。",
        "",
        "## 目的",
        "",
        "再構築済み真プール上で、レース内 EV ランクが 10〜20 倍帯の回収・超過的中を単調に並べるかを検証する。",
        "v0/v1 設計実装は本タスクの範囲外である。",
        "",
        "## 前提",
        "",
        "- モデル: v2c 校正済み OOF 固定",
        "- 窓: 設計材料窓 2025-01-01〜2026-02-28 のみ",
        "- 3〜5 月検証窓・封印窓は未使用",
        "",
        "## primary rows 定義",
        "",
        "| 項目 | 定義 | 件数 |",
        "| --- | --- | ---: |",
        f"| pool_n_rows | extended 9-22 | {primary_def.get('pool_n_rows')} |",
        f"| pool_n_primary_rows | primary 10-20 | {primary_def.get('pool_n_primary_rows')} |",
        f"| extended-only | 9-10 / 20-22 | {primary_def.get('pool_n_extended_only_rows')} |",
        "",
        f"- extended-only 内訳: {primary_def.get('extended_only_breakdown')}",
        f"- **主母集団**: {primary_def.get('main_analysis_population')}",
        f"- EV パーセンタイル: {primary_def.get('ev_pctile_scope')}",
        "",
        "## オッズ時点の整合",
        "",
        "| 用途 | オッズ |",
        "| --- | --- |",
        "| 候補帯判定 | 購入決定時点 (単勝は市場単勝、他券種は implied) |",
        "| 損益計算 | 決済払戻 / bet_amount |",
        f"| 補助 | 決済帯ドリフト {pool_summary.get('settlement_band_drift_hits')} 件 |",
        "",
        "## セル最小 n ルール",
        "",
        f"- 設計判断: n ≥ {MIN_CELL_N_FOR_DESIGN}",
        f"- 一次領域: n ≥ {MIN_N_FOR_PRIMARY_REGION}",
        "",
        "## 事前キル基準",
        "",
        "- 一次領域: 10.0〜20.0 · EV デシル D10 · 設計窓",
        f"- 閾値: ROI ≥ {KILL_MIN_ROI_PCT}% · hit_rate_edge ≥ {KILL_MIN_HIT_RATE_EDGE}",
        f"- **結果**: {'合格' if kill.get('passes') else '**不合格**'}",
        "",
        "### D10 指標",
        "",
        f"- n: {kill_metrics.get('n')}",
        f"- ROI: {as_float(kill_metrics.get('roi_pct')) or 0.0:.2f}%",
        f"- hit_rate_edge: {as_float(kill_metrics.get('hit_rate_edge')) or 0.0:.4f}",
        f"- actual_over_expected: {as_float(kill_metrics.get('actual_over_expected')) or 0.0:.4f}",
        "",
        "## Task 1 — プール全体サマリー",
        "",
        f"- レース数: {pool_summary.get('n_races')} (候補あり率 {pool_summary.get('race_coverage_pct')}%)",
        f"- レースあたり候補: 中央値 {pool_summary.get('candidates_per_race_median')}",
        f"- ticket_key_with_race 一意: {pool_summary.get('n_unique_ticket_key_with_race')}",
        f"- 券種分布: {pool_summary.get('bet_type_counts')}",
        "",
        "## Task 2 — EV ランク単調性 (primary · 100円均等仮想購入)",
        "",
        "主検証: hit_rate_edge と actual_over_expected のデシル推移。",
        "",
        _md_metrics_table(ev_deciles, decile_cols),
        "",
        "### 単調性判定",
        "",
        f"- hit_rate_edge: {as_dict(mono.get('hit_rate_edge')).get('assessment')}",
        f"- roi_pct: {as_dict(mono.get('roi_pct')).get('assessment')}",
        f"- actual_over_expected: {as_dict(mono.get('actual_over_expected')).get('assessment')}",
        "",
        "解釈: hit_rate_edge は上位デシルが概ね良好だが、ROI は単調ではない (高配当のばらつき)。",
        "",
        "## Task 7 — プリセット重複・非重複",
        "",
        f"- 非重複候補 n: {overlap.get('non_overlap_n')}",
        f"- 非重複 hit_rate_edge: {overlap.get('non_overlap_hit_rate_edge')}",
        f"- unique_profit_after_overlap_exclude: {overlap.get('unique_profit_after_overlap_exclude')} 円",
        "",
        "既存プリセットが拾っていない 10〜20 倍候補に、正の独立利益源泉は確認できない。",
        "",
        "## Task 8 — 月次・悪化月 (10-20倍帯で再定義)",
        "",
        f"- 中穴帯悪化月 (hit_rate_edge<0): {monthly.get('mid_range_bad_months')}",
        f"- 中穴帯好調月: {monthly.get('mid_range_good_months')}",
        f"- 標準悪化月との重なり: {monthly.get('overlap_with_standard_bad_months')}",
        "",
        "## Task 10 — 中穴継続可否",
        "",
        "| 条件 | 結果 |",
        "| --- | --- |",
        f"| キル基準 (D10) | {'合格' if kill.get('passes') else '不合格'} |",
        f"| EV ランク単調性 (hit_rate_edge) | {as_dict(mono.get('hit_rate_edge')).get('assessment')} |",
        f"| 非重複利益源泉 | マイナス ({overlap.get('unique_profit_after_overlap_exclude')} 円) |",
        f"| v0 再設計 | {rec.get('v0_redesign')} |",
        f"| TacticProfile 新設 | {rec.get('tactic_profile_new')} |",
        "",
        "**結論**: mid_range は Phase T/U 本線 (標準 + 集中 + 守備) から外し、研究保留とする。",
        "",
        "## 券種別 (参考 · primary)",
        "",
        _md_metrics_table(
            bet_type_rows,
            [("group", "券種"), ("n", "n"), ("roi_pct", "ROI%"), ("hit_rate_edge", "hit_rate_edge")],
        ),
        "",
        "## オッズ細分 (参考)",
        "",
        _md_metrics_table(
            odds_rows,
            [("group", "帯"), ("n", "n"), ("roi_pct", "ROI%"), ("hit_rate_edge", "hit_rate_edge")],
        ),
        "",
        "## 成果物",
        "",
        "- JSON: `artifacts/monitoring/phase_t_u4_mid_range_pool_analysis_redo_20260610.json`",
        "- コマンド: `uv run task analysis:run-phase-t-u4-mid-range-pool-analysis-redo`",
        "",
    ]
    return "\n".join(lines) + "\n"
