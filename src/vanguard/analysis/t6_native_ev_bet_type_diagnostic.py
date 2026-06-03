"""Phase J2: 券種別・買い目構造別 EV スコア診断."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd

from vanguard.analysis.object_coercion import (
    as_dict,
    as_float,
    as_list,
    fmt_screening_effective,
    screening_effective_from_inversion,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, SETTLEMENT_ODDS_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _build_runners_for_race
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.standard_v31_t6_native_failure_analysis import _implied_odds, _roi_summary
from vanguard.analysis.t6_native_ev_redesign import (
    DEFAULT_SETTLEMENT_SUBDIR,
    _assign_score_decile,
    _monotonicity_from_deciles,
    _prepare_race_df,
    _resolve_d6_params,
    _settle_ticket_batch,
    _ticket_horse_numbers,
    prepare_ev_redesign_pool,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates

APPROACH = "t6_native_ev_bet_type_diagnostic"
APPROACH_VERSION = "t6_native_ev_bet_type_diagnostic_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_bet_type_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_bet_type_diagnostic_20260603.md")

J2_SCORE_COLUMNS: tuple[str, ...] = (
    "edge_ratio_raw",
    "edge_diff_raw",
    "logit_edge_raw",
    "edge_ratio_c8",
    "edge_ratio_blend",
    "model_prob_raw",
    "field_norm_market_prob_t6",
)

WIN_SCORE_COLUMNS: tuple[str, ...] = (
    "edge_ratio_raw",
    "edge_diff_raw",
    "logit_edge_raw",
    "model_prob_raw",
    "field_norm_market_prob_t6",
)

TOP_PERCENTILE_SPECS: tuple[tuple[str, float], ...] = (
    ("top10", 0.90),
    ("top20", 0.80),
    ("top30", 0.70),
    ("top50", 0.50),
)

FOCUS_BET_TYPES: tuple[str, ...] = ("win", "wide", "exacta", "quinella")


def _ticket_score_column(score_col: str) -> str:
    if score_col == "field_norm_market_prob_t6":
        return "score_field_norm_market_prob_t6"
    return f"score_{score_col}"


class J2BetTypeArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    score_columns: list[str]
    bet_type_x_score_decile: dict[str, object]
    win_dedicated: dict[str, object]
    wide_dedicated: dict[str, object]
    exacta_dedicated: dict[str, object]
    top_percentile_funnel: dict[str, object]
    skip_virtual_recovery: dict[str, object]
    bet_type_odds_drift: dict[str, object]
    bet_type_candidate_funnel: dict[str, object]
    judgment: dict[str, object]
    prohibition: list[str]


def _horse_lookup_columns() -> tuple[str, ...]:
    return (
        "edge_ratio_raw",
        "edge_diff_raw",
        "logit_edge_raw",
        "edge_ratio_c8",
        "edge_ratio_blend",
        "model_prob_raw",
        "model_prob_c8",
        "field_norm_market_prob_t6",
        PRE_RACE_ODDS_T6_COLUMN,
        SETTLEMENT_ODDS_COLUMN,
        "model_rank_bucket",
        "market_rank_bucket",
        "pre_race_popularity_t6",
        "popularity",
    )


def _build_horse_lookup(pool: pd.DataFrame) -> dict[tuple[str, int], dict[str, float | str]]:
    lookup: dict[tuple[str, int], dict[str, float | str]] = {}
    pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in pool.columns else "popularity"
    for _, row in pool.iterrows():
        race_id = str(row["race_id"])
        horse_number = int(row["horse_number"])
        entry: dict[str, float | str] = {}
        for col in _horse_lookup_columns():
            if col not in pool.columns:
                continue
            val = row.get(col)
            if col in ("model_rank_bucket", "market_rank_bucket"):
                entry[col] = str(val)
            else:
                fval = as_float(val)
                if fval is not None and np.isfinite(fval):
                    entry[col] = float(fval)
        if pop_col in pool.columns:
            pop = as_float(row.get(pop_col))
            if pop is not None:
                entry["popularity"] = float(pop)
        lookup[(race_id, horse_number)] = entry
    return lookup


def _horse_vals(lookup: dict[tuple[str, int], dict[str, float | str]], race_id: str, horse: int, key: str) -> float:
    entry = lookup.get((race_id, horse), {})
    val = entry.get(key)
    if isinstance(val, (int, float)) and np.isfinite(val):
        return float(val)
    return float("nan")


def _mean_horse_metric(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
    key: str,
) -> float:
    vals = [_horse_vals(lookup, race_id, horse, key) for horse in horses]
    if not vals or not np.all(np.isfinite(vals)):
        return float("nan")
    return float(np.mean(vals))


def _pair_product(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
    key: str,
) -> float:
    vals = [_horse_vals(lookup, race_id, horse, key) for horse in horses]
    if not vals or not np.all(np.isfinite(vals)):
        return float("nan")
    prod = 1.0
    for val in vals:
        prod *= val
    return float(prod)


def _pair_rank_score(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
) -> float:
    ranks: list[float] = []
    for horse in horses:
        pop = _horse_vals(lookup, race_id, horse, "popularity")
        if np.isfinite(pop):
            ranks.append(pop)
    if len(ranks) < 2:
        return float("nan")
    return float(-sum(ranks))


def _wide_structure_label(
    lookup: dict[tuple[str, int], dict[str, float | int | str]],
    race_id: str,
    horses: list[int],
) -> str:
    pops = [_horse_vals(lookup, race_id, horse, "popularity") for horse in horses]
    if not np.all(np.isfinite(pops)):
        return "unknown"
    p1, p2 = sorted(pops)
    if p1 <= 3 and p2 <= 3:
        return "fav+fav"
    if p1 <= 3 and p2 <= 6:
        return "fav+mid"
    if p1 <= 3:
        return "fav+long"
    if p2 <= 6:
        return "mid+mid"
    return "long+long"


def _ticket_score_fields(
    ticket: PredictionTicket,
    *,
    race_id: str,
    lookup: dict[tuple[str, int], dict[str, float | int | str]],
) -> dict[str, float | str]:
    horses = _ticket_horse_numbers(ticket)
    fields: dict[str, float | str] = {
        "score_edge_ratio_raw": _mean_horse_metric(lookup, race_id, horses, "edge_ratio_raw"),
        "score_edge_diff_raw": _mean_horse_metric(lookup, race_id, horses, "edge_diff_raw"),
        "score_logit_edge_raw": _mean_horse_metric(lookup, race_id, horses, "logit_edge_raw"),
        "score_edge_ratio_c8": _mean_horse_metric(lookup, race_id, horses, "edge_ratio_c8"),
        "score_edge_ratio_blend": _mean_horse_metric(lookup, race_id, horses, "edge_ratio_blend"),
        "score_model_prob_raw": _mean_horse_metric(lookup, race_id, horses, "model_prob_raw"),
        "score_field_norm_market_prob_t6": _mean_horse_metric(lookup, race_id, horses, "field_norm_market_prob_t6"),
        "avg_t6_odds": _mean_horse_metric(lookup, race_id, horses, PRE_RACE_ODDS_T6_COLUMN),
        "avg_settlement_odds": _mean_horse_metric(lookup, race_id, horses, SETTLEMENT_ODDS_COLUMN),
    }
    if len(horses) >= 2:
        fields["pair_edge_ratio_product"] = _pair_product(lookup, race_id, horses, "edge_ratio_raw")
        fields["pair_model_prob_product"] = _pair_product(lookup, race_id, horses, "model_prob_raw")
        fields["pair_market_prob_product"] = _pair_product(lookup, race_id, horses, "field_norm_market_prob_t6")
        market_pair = as_float(fields.get("pair_market_prob_product"), default=0.0) or 1e-6
        model_pair = as_float(fields.get("pair_model_prob_product"), default=0.0) or 0.0
        fields["exacta_edge_ratio_pair"] = model_pair / market_pair if market_pair > 0 else float("nan")
        if str(ticket.bet_type) == "exacta" and len(horses) >= 2:
            p1 = _horse_vals(lookup, race_id, horses[0], "model_prob_raw")
            p2 = _horse_vals(lookup, race_id, horses[1], "model_prob_raw")
            if np.isfinite(p1) and np.isfinite(p2):
                fields["exacta_score_ordered_mul"] = float(p1 * p2)
        fields["pair_rank_score"] = _pair_rank_score(lookup, race_id, horses)
        fields["wide_structure"] = _wide_structure_label(lookup, race_id, horses)
        pops = [_horse_vals(lookup, race_id, horse, "popularity") for horse in horses]
        if np.all(np.isfinite(pops)):
            fields["has_favorite_pair"] = float(any(p <= 3 for p in pops))
            fields["has_longshot_pair"] = float(any(p >= 7 for p in pops))
    return fields


def collect_j2_ticket_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """D6 候補プールを1パス走査し、券種別診断用の enriched ticket DataFrame を構築する."""
    params = _resolve_d6_params()
    lookup = _build_horse_lookup(pool)
    rows: list[dict[str, object]] = []

    for window_label, window_pool in pool.groupby("window", observed=True):
        supplement_path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window_label}.csv"
        supplement_rows: list[PayoutRow] | None = None
        if supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)

        for idx, (race_id, race_df) in enumerate(window_pool.groupby("race_id", observed=True)):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            prepared = _prepare_race_df(race_df)
            prepared["pred_proba"] = prepared["model_prob_raw"]
            runners = _build_runners_for_race(prepared)
            if not runners:
                continue
            race_date = str(prepared["race_date"].iloc[0])[:10]
            race_id_str = str(race_id)
            candidates = _build_ticket_candidates(
                race_id=race_id_str,
                runners=runners,
                reason_suffix="phase_j2/bet_type",
                params=params,
            )
            for ticket in candidates:
                score_fields = _ticket_score_fields(ticket, race_id=race_id_str, lookup=lookup)
                if not np.isfinite(as_float(score_fields.get("score_edge_ratio_raw"), default=np.nan)):
                    continue
                settled = _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date,
                    race_df=prepared,
                    supplement_rows=supplement_rows,
                    tickets=[ticket],
                )
                if not settled:
                    continue
                row = settled[0]
                implied = _implied_odds(ticket)
                rows.append(
                    {
                        **row,
                        **score_fields,
                        "window": str(window_label),
                        "race_id": race_id_str,
                        "expected_return_index": float(ticket.expected_return_index),
                        "implied_odds": implied,
                        "odds_band": _assign_odds_band(implied),
                    }
                )

    return pd.DataFrame(rows) if rows else pd.DataFrame()


def _decile_rows_for_group(
    grp: pd.DataFrame,
    *,
    score_col: str,
    extra_fields: tuple[str, ...] = (),
) -> list[dict[str, object]]:
    scores = pd.to_numeric(grp[score_col], errors="coerce")
    valid = scores.notna()
    work = grp.loc[valid].copy()
    if work.empty:
        return []
    work["decile"] = _assign_score_decile(pd.to_numeric(work[score_col], errors="coerce"))
    out: list[dict[str, object]] = []
    for decile, bucket in work.groupby("decile", observed=True):
        summary = _summarize_simulation_tickets(bucket)
        row: dict[str, object] = {
            "decile": int(decile),
            "available": True,
            "n_bets": int(summary["n_bets"]),
            "realized_roi": float(summary["roi"]),
            "hit_rate": float(summary["hit_rate"]),
            "avg_score": float(pd.to_numeric(bucket[score_col], errors="coerce").mean()),
            "avg_t6_odds": float(pd.to_numeric(bucket["avg_t6_odds"], errors="coerce").mean())
            if "avg_t6_odds" in bucket.columns
            else None,
            "avg_settlement_odds": float(pd.to_numeric(bucket["avg_settlement_odds"], errors="coerce").mean())
            if "avg_settlement_odds" in bucket.columns
            else None,
        }
        for field in extra_fields:
            if field in bucket.columns:
                row[field] = str(bucket[field].mode().iloc[0]) if not bucket[field].mode().empty else None
        out.append(row)
    return out


def compute_bet_type_score_decile_diagnostics(tickets_df: pd.DataFrame) -> dict[str, object]:
    """bet_type x score_decile を複数スコア列で算出する."""
    if tickets_df.empty:
        return {"available": False, "reason": "empty"}

    by_score: dict[str, object] = {}
    for score_col in J2_SCORE_COLUMNS:
        ticket_col = _ticket_score_column(score_col)
        if ticket_col not in tickets_df.columns:
            continue
        by_bet_type: dict[str, object] = {}
        for bet_type, grp in tickets_df.groupby("bet_type", observed=True):
            decile_rows = _decile_rows_for_group(grp, score_col=ticket_col)
            by_bet_type[str(bet_type)] = {
                "by_decile": decile_rows,
                "monotonicity": _monotonicity_from_deciles(decile_rows),
            }
        by_score[score_col] = by_bet_type

    return {"available": True, "by_score_column": by_score}


def compute_win_dedicated_diagnostics(tickets_df: pd.DataFrame) -> dict[str, object]:
    win_df = tickets_df[tickets_df["bet_type"] == "win"].copy()
    if win_df.empty:
        return {"available": False, "reason": "no_win_tickets"}
    blocks: dict[str, object] = {}
    for score_col in WIN_SCORE_COLUMNS:
        ticket_col = _ticket_score_column(score_col)
        if ticket_col not in win_df.columns:
            continue
        decile_rows = _decile_rows_for_group(win_df, score_col=ticket_col)
        blocks[score_col] = {
            "by_decile": decile_rows,
            "monotonicity": _monotonicity_from_deciles(decile_rows),
        }
    summary = _summarize_simulation_tickets(win_df)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "overall_roi": float(summary["roi"]),
        "overall_hit_rate": float(summary["hit_rate"]),
        "by_score": blocks,
    }


def compute_wide_dedicated_diagnostics(tickets_df: pd.DataFrame) -> dict[str, object]:
    wide_df = tickets_df[tickets_df["bet_type"] == "wide"].copy()
    if wide_df.empty:
        return {"available": False, "reason": "no_wide_tickets"}

    score_col = "score_edge_ratio_raw"
    decile_rows = _decile_rows_for_group(wide_df, score_col=score_col)
    structure_rows: list[dict[str, object]] = []
    if "wide_structure" in wide_df.columns:
        for structure, grp in wide_df.groupby("wide_structure", observed=True):
            summary = _summarize_simulation_tickets(grp)
            structure_rows.append(
                {
                    "wide_structure": str(structure),
                    "n_bets": int(summary["n_bets"]),
                    "realized_roi": float(summary["roi"]),
                    "hit_rate": float(summary["hit_rate"]),
                }
            )

    fav_rows: list[dict[str, object]] = []
    for label, mask in (
        ("has_favorite", wide_df.get("has_favorite_pair", pd.Series(dtype=float)) == 1.0),
        ("has_longshot", wide_df.get("has_longshot_pair", pd.Series(dtype=float)) == 1.0),
        ("no_favorite", wide_df.get("has_favorite_pair", pd.Series(dtype=float)) == 0.0),
    ):
        grp = wide_df.loc[mask] if isinstance(mask, pd.Series) else pd.DataFrame()
        if grp.empty:
            continue
        summary = _summarize_simulation_tickets(grp)
        fav_rows.append(
            {
                "segment": label,
                "n_bets": int(summary["n_bets"]),
                "realized_roi": float(summary["roi"]),
                "hit_rate": float(summary["hit_rate"]),
            }
        )

    odds_rows: list[dict[str, object]] = []
    for band, grp in wide_df.groupby("odds_band", observed=True):
        summary = _summarize_simulation_tickets(grp)
        odds_rows.append(
            {
                "odds_band": str(band),
                "n_bets": int(summary["n_bets"]),
                "realized_roi": float(summary["roi"]),
                "hit_rate": float(summary["hit_rate"]),
            }
        )

    summary = _summarize_simulation_tickets(wide_df)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "overall_roi": float(summary["roi"]),
        "overall_hit_rate": float(summary["hit_rate"]),
        "score_decile": {"by_decile": decile_rows, "monotonicity": _monotonicity_from_deciles(decile_rows)},
        "by_structure": structure_rows,
        "by_favorite_longshot": fav_rows,
        "by_odds_band": odds_rows,
    }


def compute_exacta_dedicated_diagnostics(tickets_df: pd.DataFrame) -> dict[str, object]:
    exacta_df = tickets_df[tickets_df["bet_type"] == "exacta"].copy()
    if exacta_df.empty:
        return {"available": False, "reason": "no_exacta_tickets"}

    pair_scores: tuple[tuple[str, str], ...] = (
        ("exacta_edge_ratio_pair", "exacta_edge_ratio_pair"),
        ("exacta_score_ordered_mul", "exacta_score_ordered_mul"),
        ("pair_edge_ratio_product", "pair_edge_ratio_product"),
        ("pair_rank_score", "pair_rank_score"),
        ("score_edge_ratio_raw", "score_edge_ratio_raw"),
    )
    blocks: dict[str, object] = {}
    for label, col in pair_scores:
        if col not in exacta_df.columns:
            continue
        decile_rows = _decile_rows_for_group(exacta_df, score_col=col)
        blocks[label] = {
            "by_decile": decile_rows,
            "monotonicity": _monotonicity_from_deciles(decile_rows),
        }

    summary = _summarize_simulation_tickets(exacta_df)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "overall_roi": float(summary["roi"]),
        "overall_hit_rate": float(summary["hit_rate"]),
        "pair_score_blocks": blocks,
    }


def compute_top_percentile_funnel(
    tickets_df: pd.DataFrame,
    *,
    score_col: str = "score_edge_ratio_raw",
) -> dict[str, object]:
    if tickets_df.empty or score_col not in tickets_df.columns:
        return {"available": False, "reason": "empty"}

    scores = pd.to_numeric(tickets_df[score_col], errors="coerce")
    valid = scores.notna()
    work = tickets_df.loc[valid].copy()
    work["_score"] = scores[valid]

    overall: list[dict[str, object]] = []
    by_bet_type: dict[str, list[dict[str, object]]] = {bt: [] for bt in FOCUS_BET_TYPES}

    for label, quantile in TOP_PERCENTILE_SPECS:
        threshold = float(work["_score"].quantile(quantile))
        rem = work[work["_score"] >= threshold]
        exc = work[work["_score"] < threshold]
        rem_roi = _roi_summary(rem).get("roi")
        exc_roi = _roi_summary(exc).get("roi")
        excluded_beats_remaining = (
            as_float(exc_roi) is not None and as_float(rem_roi) is not None and as_float(exc_roi) > as_float(rem_roi)
        )
        overall.append(
            {
                "stage": label,
                "threshold_quantile": quantile,
                "threshold_value": threshold,
                "n_remaining": len(rem),
                "n_excluded": len(exc),
                "remaining_roi": rem_roi,
                "excluded_roi": exc_roi,
                "excluded_beats_remaining": excluded_beats_remaining,
                "screening_effective": screening_effective_from_inversion(excluded_beats_remaining),
            }
        )
        for bet_type in FOCUS_BET_TYPES:
            sub = work[work["bet_type"] == bet_type]
            if sub.empty:
                continue
            bt_threshold = float(sub["_score"].quantile(quantile))
            bt_rem = sub[sub["_score"] >= bt_threshold]
            bt_exc = sub[sub["_score"] < bt_threshold]
            by_bet_type[bet_type].append(
                {
                    "stage": label,
                    "n_remaining": len(bt_rem),
                    "n_excluded": len(bt_exc),
                    "remaining_roi": _roi_summary(bt_rem).get("roi"),
                    "excluded_roi": _roi_summary(bt_exc).get("roi"),
                }
            )

    return {
        "available": True,
        "score_col": score_col,
        "overall": overall,
        "by_bet_type": by_bet_type,
    }


def compute_skip_virtual_recovery(tickets_df: pd.DataFrame) -> dict[str, object]:
    if tickets_df.empty:
        return {"available": False, "reason": "empty"}
    score_col = "score_edge_ratio_raw"
    work = tickets_df.copy()
    work["score_decile"] = _assign_score_decile(pd.to_numeric(work[score_col], errors="coerce"))

    rows: list[dict[str, object]] = []
    for bet_type, grp in work.groupby("bet_type", observed=True):
        all_summary = _summarize_simulation_tickets(grp)
        top = grp[grp["score_decile"] >= 8]
        bottom = grp[grp["score_decile"] <= 3]
        top_summary = _summarize_simulation_tickets(top) if not top.empty else None
        bottom_summary = _summarize_simulation_tickets(bottom) if not bottom.empty else None
        rows.append(
            {
                "bet_type": str(bet_type),
                "all_candidates_roi": float(all_summary["roi"]),
                "top30_decile_roi": float(top_summary["roi"]) if top_summary else None,
                "bottom30_decile_roi": float(bottom_summary["roi"]) if bottom_summary else None,
                "n_bets": int(all_summary["n_bets"]),
            }
        )
    return {"available": True, "by_bet_type": rows}


def compute_bet_type_odds_drift(tickets_df: pd.DataFrame) -> dict[str, object]:
    if tickets_df.empty:
        return {"available": False, "reason": "empty"}
    work = tickets_df.copy()
    work["odds_ratio"] = pd.to_numeric(work["avg_settlement_odds"], errors="coerce") / pd.to_numeric(
        work["avg_t6_odds"], errors="coerce"
    )
    rows: list[dict[str, object]] = []
    for bet_type, grp in work.groupby("bet_type", observed=True):
        ratio = pd.to_numeric(grp["odds_ratio"], errors="coerce").dropna()
        if ratio.empty:
            continue
        rows.append(
            {
                "bet_type": str(bet_type),
                "n_bets": len(grp),
                "mean_odds_ratio_settle_over_t6": float(ratio.mean()),
                "median_odds_ratio_settle_over_t6": float(ratio.median()),
            }
        )
    return {"available": True, "by_bet_type": rows}


def compute_bet_type_candidate_funnel(tickets_df: pd.DataFrame) -> dict[str, object]:
    funnel = compute_top_percentile_funnel(tickets_df, score_col="score_edge_ratio_raw")
    if not funnel.get("available"):
        return funnel
    return {
        "available": True,
        "note": "score_edge_ratio_raw 基準の top10/20/30/50。旧 D6 EV 帯は使用しない。",
        "overall": funnel.get("overall"),
        "by_bet_type": funnel.get("by_bet_type"),
    }


def _evaluate_j2_judgment(artifact_parts: dict[str, object]) -> dict[str, object]:
    win = as_dict(artifact_parts.get("win_dedicated"))
    wide = as_dict(artifact_parts.get("wide_dedicated"))
    exacta = as_dict(artifact_parts.get("exacta_dedicated"))
    decile = as_dict(artifact_parts.get("bet_type_x_score_decile"))
    by_score = as_dict(decile.get("by_score_column"))

    win_monotonic_scores: list[str] = []
    win_block = as_dict(win.get("by_score"))
    for score_name, block in win_block.items():
        mono = as_dict(as_dict(block).get("monotonicity"))
        if mono.get("realized_roi_monotonic"):
            win_monotonic_scores.append(str(score_name))

    wide_mono = as_dict(as_dict(wide.get("score_decile")).get("monotonicity"))
    exacta_blocks = as_dict(exacta.get("pair_score_blocks"))
    exacta_improved = any(
        as_dict(as_dict(block).get("monotonicity")).get("realized_roi_monotonic") for block in exacta_blocks.values()
    )

    wide_weak = as_float(wide.get("overall_roi"), default=1.0) is not None and as_float(wide.get("overall_roi")) < 0.85

    branch = "bet_type_specific_ev"
    if win_monotonic_scores:
        branch = "win_first_ev_redesign"
    elif exacta_improved:
        branch = "exacta_pair_score_design"
    elif not win_monotonic_scores and not exacta_improved:
        branch = "layer1_ev_score_back_to_drawing_board"

    return {
        "win_monotonic_scores": win_monotonic_scores,
        "win_only_monotonic": len(win_monotonic_scores) > 0,
        "wide_globally_weak": wide_weak,
        "wide_score_monotonic": bool(wide_mono.get("realized_roi_monotonic")),
        "exacta_pair_score_improves_monotonicity": exacta_improved,
        "common_edge_score_insufficient": True,
        "recommended_branch": branch,
        "proceed_d6_t6_design": False,
        "note": (
            "全券種共通 edge score は不十分。券種別 EV スコアへ分岐。"
            "単勝のみ単調性 → 単勝基準 EV 再設計。"
            "ワイド全域弱い → 厚み担当降格候補。"
            "馬単 pair score のみ改善 → pair 専用設計。"
        ),
        "score_columns_evaluated": list(by_score.keys()),
    }


def build_t6_native_ev_bet_type_diagnostic_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J2BetTypeArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        tickets_df = collect_j2_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        tickets_df = ticket_frame

    bet_type_decile = compute_bet_type_score_decile_diagnostics(tickets_df)
    win_dedicated = compute_win_dedicated_diagnostics(tickets_df)
    wide_dedicated = compute_wide_dedicated_diagnostics(tickets_df)
    exacta_dedicated = compute_exacta_dedicated_diagnostics(tickets_df)
    top_funnel = compute_top_percentile_funnel(tickets_df)
    skip_recovery = compute_skip_virtual_recovery(tickets_df)
    odds_drift = compute_bet_type_odds_drift(tickets_df)
    candidate_funnel = compute_bet_type_candidate_funnel(tickets_df)

    parts = {
        "win_dedicated": win_dedicated,
        "wide_dedicated": wide_dedicated,
        "exacta_dedicated": exacta_dedicated,
        "bet_type_x_score_decile": bet_type_decile,
    }
    judgment = _evaluate_j2_judgment(cast(dict[str, object], parts))

    return cast(
        J2BetTypeArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "J2_bet_type_aware_ev_diagnostics",
            "score_columns": list(J2_SCORE_COLUMNS),
            "bet_type_x_score_decile": bet_type_decile,
            "win_dedicated": win_dedicated,
            "wide_dedicated": wide_dedicated,
            "exacta_dedicated": exacta_dedicated,
            "top_percentile_funnel": top_funnel,
            "skip_virtual_recovery": skip_recovery,
            "bet_type_odds_drift": odds_drift,
            "bet_type_candidate_funnel": candidate_funnel,
            "judgment": judgment,
            "prohibition": [
                "D6_t6 gate 設計",
                "EV 帯閾値チューニング",
                "ワイド除外確定",
                "馬単強化確定",
                "adoption 更新",
                "freeze / shadow run / 本番投入",
            ],
        },
    )


def save_t6_native_ev_bet_type_diagnostic_artifact(artifact: J2BetTypeArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _fmt(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "OK" if value else "NG"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_t6_native_ev_bet_type_diagnostic_markdown(artifact: J2BetTypeArtifact) -> str:
    lines: list[str] = [
        "# Phase J2: bet-type aware EV diagnostics",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        "",
        "## 1. bet_type x score_decile (edge_ratio_raw)",
        "",
    ]
    decile_block = as_dict(as_dict(artifact.get("bet_type_x_score_decile")).get("by_score_column"))
    raw_block = as_dict(decile_block.get("edge_ratio_raw"))
    lines.append("| bet_type | EV単調 | 逆転数 | D10 ROI | D1 ROI | n_bets(全体) |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: |")
    for bet_type in FOCUS_BET_TYPES:
        bt = as_dict(raw_block.get(bet_type))
        mono = as_dict(bt.get("monotonicity"))
        deciles: dict[int, dict[str, object]] = {}
        for row in as_list(bt.get("by_decile")):
            row_dict = as_dict(row)
            if row_dict:
                deciles[int(as_float(row_dict.get("decile"), default=0) or 0)] = row_dict
        n_total = sum(int(as_float(as_dict(d).get("n_bets"), default=0) or 0) for d in deciles.values())
        lines.append(
            f"| {bet_type} | {_fmt(mono.get('realized_roi_monotonic'))} | "
            f"{mono.get('realized_roi_inversions', '—')} | "
            f"{_pct(as_dict(deciles.get(10)).get('realized_roi'))} | "
            f"{_pct(as_dict(deciles.get(1)).get('realized_roi'))} | {n_total} |"
        )

    lines.extend(["", "## 2. 単勝専用 score 単調性", ""])
    win = as_dict(artifact.get("win_dedicated"))
    if win.get("available"):
        lines.append(f"- 全体 ROI: {_pct(win.get('overall_roi'))} / hit={_pct(win.get('overall_hit_rate'))}")
        lines.append("")
        lines.append("| score | EV単調 | 逆転数 |")
        lines.append("| --- | --- | ---: |")
        for score_name in WIN_SCORE_COLUMNS:
            block = as_dict(as_dict(win.get("by_score")).get(score_name))
            mono = as_dict(block.get("monotonicity"))
            lines.append(
                f"| {score_name} | {_fmt(mono.get('realized_roi_monotonic'))} | "
                f"{mono.get('realized_roi_inversions', '—')} |"
            )

    lines.extend(["", "## 3. ワイド専用診断", ""])
    wide = as_dict(artifact.get("wide_dedicated"))
    if wide.get("available"):
        lines.append(f"- 全体 ROI: {_pct(wide.get('overall_roi'))} / hit={_pct(wide.get('overall_hit_rate'))}")
        mono = as_dict(as_dict(wide.get("score_decile")).get("monotonicity"))
        lines.append(f"- score decile 単調性: {_fmt(mono.get('realized_roi_monotonic'))}")
        lines.append("")
        lines.append("| structure | ROI | hit | n |")
        lines.append("| --- | ---: | ---: | ---: |")
        for row in as_list(wide.get("by_structure")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('wide_structure')} | {_pct(item.get('realized_roi'))} | "
                f"{_pct(item.get('hit_rate'))} | {item.get('n_bets')} |"
            )

    lines.extend(["", "## 4. 馬単 pair score 診断", ""])
    exacta = as_dict(artifact.get("exacta_dedicated"))
    if exacta.get("available"):
        lines.append(f"- 全体 ROI: {_pct(exacta.get('overall_roi'))}")
        lines.append("")
        lines.append("| pair score | EV単調 | 逆転数 |")
        lines.append("| --- | --- | ---: |")
        for label, block in as_dict(exacta.get("pair_score_blocks")).items():
            mono = as_dict(as_dict(block).get("monotonicity"))
            lines.append(
                f"| {label} | {_fmt(mono.get('realized_roi_monotonic'))} | {mono.get('realized_roi_inversions', '—')} |"
            )

    lines.extend(["", "## 5. top10/20/30/50 funnel (edge_ratio_raw)", ""])
    funnel = as_dict(artifact.get("top_percentile_funnel"))
    if funnel.get("available"):
        lines.append("| stage | remaining ROI | excluded ROI | 選別 |")
        lines.append("| --- | ---: | ---: | --- |")
        for row in as_list(funnel.get("overall")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('stage')} | {_pct(item.get('remaining_roi'))} | "
                f"{_pct(item.get('excluded_roi'))} | "
                f"{fmt_screening_effective(item.get('screening_effective'))} |"
            )

    lines.extend(["", "## 6. 券種別見送り仮想回収", ""])
    skip = as_dict(artifact.get("skip_virtual_recovery"))
    if skip.get("available"):
        lines.append("| bet_type | all | top30 decile | bottom30 decile |")
        lines.append("| --- | ---: | ---: | ---: |")
        for row in as_list(skip.get("by_bet_type")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('bet_type')} | {_pct(item.get('all_candidates_roi'))} | "
                f"{_pct(item.get('top30_decile_roi'))} | {_pct(item.get('bottom30_decile_roi'))} |"
            )

    judgment = as_dict(artifact.get("judgment"))
    lines.extend(
        [
            "",
            "## 7. 判定",
            "",
            f"- 単勝のみ単調性: `{judgment.get('win_only_monotonic')}` ({judgment.get('win_monotonic_scores')})",
            f"- ワイド全域弱い: `{judgment.get('wide_globally_weak')}`",
            f"- 馬単 pair score 改善: `{judgment.get('exacta_pair_score_improves_monotonicity')}`",
            f"- 推奨分岐: `{judgment.get('recommended_branch')}`",
            "",
            str(judgment.get("note", "")),
        ]
    )
    return "\n".join(lines) + "\n"
