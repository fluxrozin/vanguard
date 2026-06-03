"""Phase J: t6-native EV 再設計診断 (score decile / bet_type / funnel 比較)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd

from vanguard.analysis.layer1_t6_i3_calibration import load_i3_calibration_pool
from vanguard.analysis.layer1_t6_i3b_calibration import (
    PRIMARY_OOF_SOURCE,
    apply_i3b_holdout_calibration,
)
from vanguard.analysis.layer1_t6_market_features import build_t6_market_features
from vanguard.analysis.object_coercion import (
    as_dict,
    as_float,
    as_list,
    fmt_screening_effective,
    screening_effective_from_inversion,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    _build_runners_for_race,
    _ticket_rows_from_settled_race,
)
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.standard_v3_ablation import build_v3_ablation_spec
from vanguard.analysis.standard_v31_t6_native_failure_analysis import (
    D6_PROFILE,
    _filter_low_odds,
    _implied_odds,
    _roi_summary,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates

APPROACH = "t6_native_ev_redesign"
APPROACH_VERSION = "t6_native_ev_redesign_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_redesign_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_redesign_diagnostic_20260603.md")
DEFAULT_I4_JSON = Path("artifacts/monitoring/layer1_t6_i4_odds_drift_ev_rescale_20260603.json")
DEFAULT_SETTLEMENT_SUBDIR = Path("artifacts/monitoring/preset_backtest_milp_settlement/t6_native_i3")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_t6_native/i3b_calibrated/i2_0/c0_raw")

DECILE_COUNT = 10
STAKE_JPY = 100.0
_D3_LOW_ODDS = frozenset({"〜3.0", "3.0〜5.0"})

ProbabilitySource = Literal["raw", "c8", "blend"]
ScoreName = Literal[
    "edge_diff",
    "edge_ratio",
    "logit_edge",
    "model_rank_minus_market_rank",
    "edge_x_market_entropy",
    "edge_x_favorite_gap",
]

PROBABILITY_SOURCES: tuple[ProbabilitySource, ...] = ("raw", "c8", "blend")
SCORE_NAMES: tuple[ScoreName, ...] = (
    "edge_diff",
    "edge_ratio",
    "logit_edge",
    "model_rank_minus_market_rank",
    "edge_x_market_entropy",
    "edge_x_favorite_gap",
)

NEW_SCORE_FUNNEL_STAGES: tuple[str, ...] = (
    "all_candidates",
    "score_top70",
    "score_top50",
    "score_top30",
    "after_odds_band_guard",
    "selected_proxy",
)


class EvRedesignArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    i4_conclusion: dict[str, object]
    probability_sources: list[str]
    score_names: list[str]
    horse_level: dict[str, object]
    ticket_level: dict[str, object]
    funnel_comparison: dict[str, object]
    adoption: dict[str, object]
    prohibition: list[str]


def _logit(p: np.ndarray) -> np.ndarray:
    clipped = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(clipped / (1.0 - clipped))


def _race_wise_normalize(proba: pd.Series, race_ids: pd.Series) -> pd.Series:
    frame = pd.DataFrame({"race_id": race_ids.values, "p": proba.values})
    sums = frame.groupby("race_id", observed=True)["p"].transform("sum")
    valid = sums > 0
    out = proba.copy()
    out.loc[valid.to_numpy()] = (frame.loc[valid, "p"] / sums[valid]).to_numpy()
    return out.clip(lower=1e-6, upper=1.0 - 1e-6)


def prepare_ev_redesign_pool() -> pd.DataFrame:
    """raw / c8 / blend 確率と t6 観測可能スコア列を付与した OOF プール."""
    pool = load_i3_calibration_pool(source=PRIMARY_OOF_SOURCE)
    raw = apply_i3b_holdout_calibration(pool, "c0_raw")
    c8 = apply_i3b_holdout_calibration(pool, "c8_race_wise_popularity_band")
    blend = _race_wise_normalize(
        pd.Series(0.5 * raw + 0.5 * c8, index=pool.index),
        pool["race_id"],
    ).to_numpy()

    work = pool.copy()
    work["model_prob_raw"] = _race_wise_normalize(pd.Series(raw, index=pool.index), pool["race_id"]).to_numpy()
    work["model_prob_c8"] = _race_wise_normalize(pd.Series(c8, index=pool.index), pool["race_id"]).to_numpy()
    work["model_prob_blend"] = blend
    work["calibration_gap_raw_c8"] = np.abs(work["model_prob_raw"] - work["model_prob_c8"])

    market = build_t6_market_features(work, odds_col=PRE_RACE_ODDS_T6_COLUMN)
    work["market_implied_prob_t6"] = market["implied_prob_t6"].to_numpy()
    work["field_norm_market_prob_t6"] = market["field_relative_implied_prob_t6"].to_numpy()
    work["t6_market_entropy"] = market["t6_market_entropy"].to_numpy()
    work["t6_favorite_gap"] = market["t6_favorite_gap"].to_numpy()
    work["odds_rank_ratio_t6"] = market["odds_rank_ratio_t6"].to_numpy()

    for source in PROBABILITY_SOURCES:
        model_col = f"model_prob_{source}"
        prefix = source
        model_prob = pd.to_numeric(work[model_col], errors="coerce").fillna(0.0)
        market_prob = pd.to_numeric(work["field_norm_market_prob_t6"], errors="coerce").fillna(0.0).clip(lower=1e-6)
        edge_diff = model_prob - market_prob
        work[f"edge_diff_{prefix}"] = edge_diff
        work[f"edge_ratio_{prefix}"] = model_prob / market_prob
        work[f"logit_edge_{prefix}"] = _logit(model_prob.to_numpy()) - _logit(market_prob.to_numpy())
        model_rank = model_prob.groupby(work["race_id"], observed=True).rank(method="min", ascending=False)
        market_rank = work.groupby("race_id", observed=True)[PRE_RACE_ODDS_T6_COLUMN].rank(method="min", ascending=True)
        work[f"model_rank_minus_market_rank_{prefix}"] = market_rank - model_rank
        work[f"edge_x_market_entropy_{prefix}"] = edge_diff * work["t6_market_entropy"]
        work[f"edge_x_favorite_gap_{prefix}"] = edge_diff * work["t6_favorite_gap"]

    work["model_rank_bucket"] = pd.cut(
        work.groupby("race_id", observed=True)["model_prob_raw"].rank(method="min", ascending=False),
        bins=[0, 1, 3, 6, 18],
        labels=["1", "2-3", "4-6", "7+"],
        include_lowest=True,
    ).astype(str)
    work["market_rank_bucket"] = pd.cut(
        work.groupby("race_id", observed=True)[PRE_RACE_ODDS_T6_COLUMN].rank(method="min", ascending=True),
        bins=[0, 1, 3, 6, 18],
        labels=["1", "2-3", "4-6", "7+"],
        include_lowest=True,
    ).astype(str)
    work["odds_band"] = pd.to_numeric(work[PRE_RACE_ODDS_T6_COLUMN], errors="coerce").map(_assign_odds_band)
    return work


def _assign_score_decile(scores: pd.Series) -> pd.Series:
    ranked = scores.rank(method="first", pct=True)
    return np.ceil(ranked * DECILE_COUNT).clip(1, DECILE_COUNT).astype(int)


def _roi_from_horse_rows(df: pd.DataFrame) -> dict[str, object]:
    if df.empty:
        return {"available": False, "n_rows": 0, "realized_roi": None, "win_rate": None}
    y = pd.to_numeric(df["target_win"], errors="coerce").fillna(0).astype(int)
    payout = pd.to_numeric(df["win_payout"], errors="coerce").fillna(0.0)
    total_stake = STAKE_JPY * len(df)
    total_return = float(payout[y == 1].sum())
    roi = total_return / total_stake if total_stake > 0 else 0.0
    return {
        "available": True,
        "n_rows": len(df),
        "realized_roi": roi,
        "win_rate": float(y.mean()),
        "total_stake": total_stake,
        "total_return": total_return,
    }


def _monotonicity_from_deciles(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    ordered = sorted(rows, key=lambda row: int(row.get("decile", 0)))
    rois = [as_float(row.get("realized_roi")) for row in ordered if row.get("available")]
    valid_rois = [r for r in rois if r is not None]
    inversions = 0
    for i in range(len(valid_rois) - 1):
        if valid_rois[i + 1] < valid_rois[i]:
            inversions += 1
    return {
        "realized_roi_monotonic": inversions == 0 and len(valid_rois) >= 2,
        "realized_roi_inversions": inversions,
        "decile_count": len(valid_rois),
    }


def compute_horse_score_decile_diagnostics(pool: pd.DataFrame) -> dict[str, object]:
    """J1/J2: 馬単位 score decile 別 ROI (単勝フラット賭け)."""
    by_source: dict[str, object] = {}
    for source in PROBABILITY_SOURCES:
        score_blocks: dict[str, object] = {}
        for score_name in SCORE_NAMES:
            col = f"{score_name}_{source}"
            if col not in pool.columns:
                continue
            scores = pd.to_numeric(pool[col], errors="coerce")
            valid = scores.notna()
            work = pool.loc[valid].copy()
            work["score"] = scores[valid]
            work["decile"] = _assign_score_decile(work["score"])
            decile_rows: list[dict[str, object]] = []
            for decile, grp in work.groupby("decile", observed=True):
                summary = _roi_from_horse_rows(grp)
                decile_rows.append(
                    {
                        "decile": int(decile),
                        "mean_score": float(grp["score"].mean()),
                        **summary,
                    }
                )
            score_blocks[score_name] = {
                "by_decile": decile_rows,
                "monotonicity": _monotonicity_from_deciles(decile_rows),
            }
        by_source[source] = score_blocks

    rank_blocks: dict[str, object] = {}
    for bucket_col in ("model_rank_bucket", "market_rank_bucket"):
        bucket_rows: list[dict[str, object]] = []
        for bucket, grp in pool.groupby(bucket_col, observed=True):
            summary = _roi_from_horse_rows(grp)
            bucket_rows.append({"bucket": str(bucket), **summary})
        rank_blocks[bucket_col] = bucket_rows

    odds_score_rows: list[dict[str, object]] = []
    work = pool.copy()
    work["decile"] = _assign_score_decile(pd.to_numeric(work["edge_ratio_raw"], errors="coerce"))
    for keys, grp in work.groupby(["odds_band", "decile"], observed=True):
        if isinstance(keys, tuple):
            key_tuple = (str(keys[0]), int(as_float(keys[1], default=0) or 0))
        else:
            key_tuple = (str(keys), 0)
        odds_band, decile = key_tuple
        summary = _roi_from_horse_rows(grp)
        if summary.get("available"):
            odds_score_rows.append(
                {
                    "odds_band": str(odds_band),
                    "decile": int(decile),
                    **summary,
                }
            )

    return {
        "by_probability_source": by_source,
        "by_rank_bucket": rank_blocks,
        "odds_band_x_score_decile": odds_score_rows,
    }


def _settle_ticket_batch(
    *,
    race_id: str,
    race_date: str,
    race_df: pd.DataFrame,
    supplement_rows: list[PayoutRow] | None,
    tickets: list[PredictionTicket],
) -> list[dict[str, object]]:
    if not tickets:
        return []
    return _ticket_rows_from_settled_race(
        race_id=race_id,
        race_date=race_date,
        tickets=tickets,
        race_df=race_df,
        supplement_payout_rows=supplement_rows,
    )


def _ticket_horse_numbers(ticket: PredictionTicket) -> list[int]:
    horses = [int(ticket.horse_number)]
    if ticket.horse_number_2:
        horses.append(int(ticket.horse_number_2))
    if ticket.horse_number_3:
        horses.append(int(ticket.horse_number_3))
    return horses


def _prepare_race_df(race_df: pd.DataFrame) -> pd.DataFrame:
    out = race_df.copy()
    out["_purchase_odds"] = pd.to_numeric(out[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in out.columns else "popularity"
    if pop_col in out.columns:
        out["_purchase_popularity"] = pd.to_numeric(out[pop_col], errors="coerce")
    return out


def _resolve_d6_params():
    spec = build_v3_ablation_spec(profile=D6_PROFILE)
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    params = spec.resolve_params(base_params)
    params = _apply_normalize_budget(params, 3000)
    if spec.candidate_tuning is not None:
        from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

        params = sync_candidate_from_budget(params, spec.candidate_tuning)
    return params


def collect_ticket_score_diagnostics(
    pool: pd.DataFrame,
    *,
    score_col: str = "edge_ratio_raw",
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """J3: bet_type x score decile ROI (D6 候補プール)."""
    params = _resolve_d6_params()
    score_lookup: dict[tuple[str, int], float] = {}
    for _, row in pool.iterrows():
        val = as_float(row.get(score_col))
        if val is None or not np.isfinite(val):
            continue
        score_lookup[(str(row["race_id"]), int(row["horse_number"]))] = float(val)

    ticket_rows: list[dict[str, object]] = []
    for window_label, window_pool in pool.groupby("window", observed=True):
        supplement_path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window_label}.csv"
        supplement_rows: list[PayoutRow] | None = None
        if supplement_path.is_file():
            supplement_rows = load_payout_supplement_csv(supplement_path)
        for idx, (race_id, race_df) in enumerate(window_pool.groupby("race_id", observed=True)):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            prepared = _prepare_race_df(race_df)
            if "pred_proba" not in prepared.columns:
                prepared["pred_proba"] = prepared["model_prob_raw"]
            runners = _build_runners_for_race(prepared)
            if not runners:
                continue
            race_date = str(prepared["race_date"].iloc[0])[:10]
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix="phase_j/ev_redesign",
                params=params,
            )
            for ticket in candidates:
                horse_scores = [
                    score_lookup.get((str(race_id), horse), np.nan) for horse in _ticket_horse_numbers(ticket)
                ]
                if not horse_scores or not np.all(np.isfinite(horse_scores)):
                    continue
                ticket_score = float(np.mean(horse_scores))
                settled = _ticket_rows_from_settled_race(
                    race_id=str(race_id),
                    race_date=race_date,
                    tickets=[ticket],
                    race_df=prepared,
                    supplement_payout_rows=supplement_rows,
                )
                if not settled:
                    continue
                row = settled[0]
                ticket_rows.append(
                    {
                        **row,
                        "window": str(window_label),
                        "score": ticket_score,
                        "expected_return_index": float(ticket.expected_return_index),
                        "implied_odds": _implied_odds(ticket),
                        "odds_band": _assign_odds_band(_implied_odds(ticket)),
                    }
                )

    if not ticket_rows:
        return {"available": False, "reason": "no_ticket_rows", "score_col": score_col}

    tickets_df = pd.DataFrame(ticket_rows)
    tickets_df["score_decile"] = _assign_score_decile(pd.to_numeric(tickets_df["score"], errors="coerce"))

    by_bet_type_decile: list[dict[str, object]] = []
    for keys, grp in tickets_df.groupby(["bet_type", "score_decile"], observed=True):
        bet_type = str(keys[0]) if isinstance(keys, tuple) else str(keys)
        decile = int(as_float(keys[1], default=0) or 0) if isinstance(keys, tuple) else 0
        summary = _summarize_simulation_tickets(grp)
        by_bet_type_decile.append(
            {
                "bet_type": str(bet_type),
                "decile": int(decile),
                "n_bets": int(summary["n_bets"]),
                "realized_roi": float(summary["roi"]),
                "hit_rate": float(summary["hit_rate"]),
                "mean_score": float(grp["score"].mean()),
            }
        )

    by_bet_type: list[dict[str, object]] = []
    for bet_type, grp in tickets_df.groupby("bet_type", observed=True):
        summary = _summarize_simulation_tickets(grp)
        by_bet_type.append(
            {
                "bet_type": str(bet_type),
                "n_bets": int(summary["n_bets"]),
                "realized_roi": float(summary["roi"]),
                "hit_rate": float(summary["hit_rate"]),
            }
        )

    return {
        "available": True,
        "score_col": score_col,
        "n_tickets": len(tickets_df),
        "by_bet_type": by_bet_type,
        "by_bet_type_x_decile": by_bet_type_decile,
        "candidate_vs_purchased_proxy": {
            "all_candidates_roi": float(_summarize_simulation_tickets(tickets_df)["roi"]),
            "top30_score_roi": float(_summarize_simulation_tickets(tickets_df[tickets_df["score_decile"] >= 8])["roi"]),
            "bottom30_score_roi": float(
                _summarize_simulation_tickets(tickets_df[tickets_df["score_decile"] <= 3])["roi"]
            ),
        },
    }


def collect_new_score_funnel(
    pool: pd.DataFrame,
    *,
    score_col: str = "edge_ratio_raw",
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """J4: 新 score funnel (旧 D6 EV 帯前提なし)."""
    params = _resolve_d6_params()
    score_lookup: dict[tuple[str, int], float] = {}
    for _, row in pool.iterrows():
        val = as_float(row.get(score_col))
        if val is None or not np.isfinite(val):
            continue
        score_lookup[(str(row["race_id"]), int(row["horse_number"]))] = float(val)

    all_scores: list[float] = list(score_lookup.values())
    if not all_scores:
        return {"available": False, "reason": "empty_scores"}
    q30 = float(np.quantile(all_scores, 0.70))
    q50 = float(np.quantile(all_scores, 0.50))
    q70 = float(np.quantile(all_scores, 0.30))

    stage_remaining: dict[str, list[pd.DataFrame]] = {stage: [] for stage in NEW_SCORE_FUNNEL_STAGES}
    stage_excluded: dict[str, list[pd.DataFrame]] = {stage: [] for stage in NEW_SCORE_FUNNEL_STAGES}

    def _append(stage: str, rem: list[dict[str, object]], exc: list[dict[str, object]]) -> None:
        if rem:
            stage_remaining[stage].append(pd.DataFrame(rem))
        if exc:
            stage_excluded[stage].append(pd.DataFrame(exc))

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
            candidates = _build_ticket_candidates(
                race_id=str(race_id),
                runners=runners,
                reason_suffix="phase_j/score_funnel",
                params=params,
            )
            scored: list[tuple[PredictionTicket, float]] = []
            for ticket in candidates:
                horse_scores = [
                    score_lookup.get((str(race_id), horse), np.nan) for horse in _ticket_horse_numbers(ticket)
                ]
                if not horse_scores or not np.all(np.isfinite(horse_scores)):
                    continue
                scored.append((ticket, float(np.mean(horse_scores))))
            if not scored:
                continue

            race_id_str = str(race_id)
            race_date_value = race_date
            prepared_df = prepared
            supplement_value = supplement_rows
            scored_pairs = list(scored)

            all_rows = _settle_ticket_batch(
                race_id=race_id_str,
                race_date=race_date_value,
                race_df=prepared_df,
                supplement_rows=supplement_value,
                tickets=[t for t, _ in scored_pairs],
            )
            _append("all_candidates", all_rows, [])

            rem70_t = [t for t, s in scored_pairs if s >= q70]
            exc70_t = [t for t, s in scored_pairs if s < q70]
            _append(
                "score_top70",
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=rem70_t,
                ),
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=exc70_t,
                ),
            )
            rem50_t = [t for t, s in scored_pairs if s >= q50]
            exc50_t = [t for t, s in scored_pairs if s < q50]
            _append(
                "score_top50",
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=rem50_t,
                ),
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=exc50_t,
                ),
            )
            rem30_t = [t for t, s in scored_pairs if s >= q30]
            exc30_t = [t for t, s in scored_pairs if s < q30]
            _append(
                "score_top30",
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=rem30_t,
                ),
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=exc30_t,
                ),
            )

            rem_after = rem30_t
            kept, excluded = _filter_low_odds(rem_after)
            _append(
                "after_odds_band_guard",
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=kept,
                ),
                _settle_ticket_batch(
                    race_id=race_id_str,
                    race_date=race_date_value,
                    race_df=prepared_df,
                    supplement_rows=supplement_value,
                    tickets=excluded,
                ),
            )

            if kept:
                score_by_ticket = {id(t): s for t, s in scored_pairs}
                best_ticket = max(kept, key=lambda ticket: score_by_ticket.get(id(ticket), float("-inf")))
                _append(
                    "selected_proxy",
                    _settle_ticket_batch(
                        race_id=race_id_str,
                        race_date=race_date_value,
                        race_df=prepared_df,
                        supplement_rows=supplement_value,
                        tickets=[best_ticket],
                    ),
                    _settle_ticket_batch(
                        race_id=race_id_str,
                        race_date=race_date_value,
                        race_df=prepared_df,
                        supplement_rows=supplement_value,
                        tickets=[t for t in kept if t is not best_ticket],
                    ),
                )

    stages: list[dict[str, object]] = []
    for stage in NEW_SCORE_FUNNEL_STAGES:
        rem = pd.concat(stage_remaining[stage], ignore_index=True) if stage_remaining[stage] else pd.DataFrame()
        exc = pd.concat(stage_excluded[stage], ignore_index=True) if stage_excluded[stage] else pd.DataFrame()
        stages.append(
            {
                "stage": stage,
                "remaining_virtual": _roi_summary(rem),
                "excluded_virtual": _roi_summary(exc),
                "n_remaining": len(rem),
                "n_excluded": len(exc),
            }
        )

    return {
        "available": True,
        "score_col": score_col,
        "quantile_thresholds": {"top70": q70, "top50": q50, "top30": q30},
        "stages": stages,
    }


def _load_old_d6_funnel_highlights() -> dict[str, object]:
    if not DEFAULT_I4_JSON.is_file():
        return {"available": False, "reason": "i4_artifact_missing"}
    doc = json.loads(DEFAULT_I4_JSON.read_text(encoding="utf-8"))
    e0 = as_dict(as_dict(as_dict(doc.get("ev_patterns_results")).get("E0")))
    highlights = as_dict(e0.get("d6_funnel_highlights"))
    if not highlights:
        return {"available": False, "reason": "i4_funnel_missing"}
    return {"available": True, "source": str(DEFAULT_I4_JSON), "highlights": highlights}


def _evaluate_score_adoption(horse_diag: dict[str, object]) -> dict[str, object]:
    candidates: list[dict[str, object]] = []
    by_source = as_dict(horse_diag.get("by_probability_source"))
    for source in PROBABILITY_SOURCES:
        source_block = as_dict(by_source.get(source))
        for score_name in SCORE_NAMES:
            block = as_dict(source_block.get(score_name))
            mono = as_dict(block.get("monotonicity"))
            if not mono:
                continue
            candidates.append(
                {
                    "probability_source": source,
                    "score_name": score_name,
                    "ev_monotonic": mono.get("realized_roi_monotonic"),
                    "inversions": mono.get("realized_roi_inversions"),
                }
            )

    monotonic_candidates = [row for row in candidates if row.get("ev_monotonic")]
    proceed_j5 = len(monotonic_candidates) > 0
    best = max(
        monotonic_candidates,
        key=lambda row: (-int(row.get("inversions") or 99), str(row.get("score_name"))),
        default=None,
    )
    return {
        "monotonic_score_candidates": monotonic_candidates,
        "best_monotonic_candidate": best,
        "proceed_preset_redesign_after_monotonic": proceed_j5,
        "proceed_d6_t6_before_monotonic": False,
        "note": "単調性確認前は D6_t6 再設計に進まない。",
    }


def build_t6_native_ev_redesign_artifact(
    *,
    max_races_per_window: int = 0,
    skip_ticket_scan: bool = False,
) -> EvRedesignArtifact:
    """Phase J 診断 artifact を構築する."""
    pool = prepare_ev_redesign_pool()
    horse_level = compute_horse_score_decile_diagnostics(pool)
    ticket_level: dict[str, object] = {"available": False, "reason": "skipped"}
    funnel_new: dict[str, object] = {"available": False, "reason": "skipped"}
    if not skip_ticket_scan:
        ticket_level = collect_ticket_score_diagnostics(pool, score_col="edge_ratio_raw")
        funnel_new = collect_new_score_funnel(pool, score_col="edge_ratio_raw")

    old_d6 = _load_old_d6_funnel_highlights()
    adoption = _evaluate_score_adoption(horse_level)

    return cast(
        EvRedesignArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "J_t6_native_ev_redesign",
            "i4_conclusion": {
                "raw_drift_route_closed": True,
                "expected_settlement_odds_for_production_ev": False,
                "drift_model_usage": "diagnostic_only",
                "next_phase": "t6_native_ev_redesign",
                "summary": (
                    "raw + drift 補正では EV 単調性は回復しない。"
                    " drift 補正は settlement との相関が高く leak risk high。"
                    " expected_settlement_odds は本線 EV に採用しない。"
                ),
            },
            "probability_sources": list(PROBABILITY_SOURCES),
            "score_names": list(SCORE_NAMES),
            "horse_level": horse_level,
            "ticket_level": ticket_level,
            "funnel_comparison": {
                "old_d6_funnel": old_d6,
                "new_score_funnel": funnel_new,
            },
            "adoption": adoption,
            "prohibition": [
                "D6 gate 調整",
                "EV 帯閾値再探索",
                "券種構成変更",
                "adoption 更新",
                "freeze / shadow run / 本番投入",
            ],
        },
    )


def save_t6_native_ev_redesign_artifact(artifact: EvRedesignArtifact, path: Path) -> None:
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


def render_t6_native_ev_redesign_markdown(artifact: EvRedesignArtifact) -> str:
    lines: list[str] = [
        "# Phase J: t6-native EV 再設計診断",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        "",
        "## J0. I4 結論 (固定)",
        "",
    ]
    i4 = as_dict(artifact.get("i4_conclusion"))
    lines.append(f"- {i4.get('summary', '')}")
    lines.extend(["", "## J1/J2. score decile 別 ROI (馬単位・単勝フラット)", ""])
    horse = as_dict(artifact.get("horse_level"))
    by_source = as_dict(horse.get("by_probability_source"))
    for source in PROBABILITY_SOURCES:
        lines.append(f"### probability: {source}")
        lines.append("")
        lines.append("| score | EV単調 | 逆転数 | D10 ROI | D1 ROI |")
        lines.append("| --- | --- | ---: | ---: | ---: |")
        source_block = as_dict(by_source.get(source))
        for score_name in SCORE_NAMES:
            block = as_dict(source_block.get(score_name))
            mono = as_dict(block.get("monotonicity"))
            deciles: dict[int, dict[str, object]] = {}
            for row in as_list(block.get("by_decile")):
                row_dict = as_dict(row)
                if row_dict:
                    deciles[int(as_float(row_dict.get("decile"), default=0) or 0)] = row_dict
            d10 = as_dict(deciles.get(10))
            d1 = as_dict(deciles.get(1))
            lines.append(
                f"| {score_name} | {_fmt(mono.get('realized_roi_monotonic'))} | "
                f"{mono.get('realized_roi_inversions', '—')} | "
                f"{_pct(d10.get('realized_roi'))} | {_pct(d1.get('realized_roi'))} |"
            )
        lines.append("")

    lines.extend(["## J3. bet_type x score decile", ""])
    ticket = as_dict(artifact.get("ticket_level"))
    if ticket.get("available"):
        lines.append("| bet_type | n_bets | ROI | hit_rate |")
        lines.append("| --- | ---: | ---: | ---: |")
        for row in as_list(ticket.get("by_bet_type")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('bet_type')} | {item.get('n_bets')} | "
                f"{_pct(item.get('realized_roi'))} | {_pct(item.get('hit_rate'))} |"
            )
        proxy = as_dict(ticket.get("candidate_vs_purchased_proxy"))
        lines.extend(
            [
                "",
                f"- 全候補 ROI: {_pct(proxy.get('all_candidates_roi'))}",
                f"- score 上位30% ROI: {_pct(proxy.get('top30_score_roi'))}",
                f"- score 下位30% ROI: {_pct(proxy.get('bottom30_score_roi'))}",
            ]
        )
    else:
        lines.append(f"- 未実行: {ticket.get('reason', 'unknown')}")

    lines.extend(["", "## J4. old D6 funnel vs new score funnel", ""])
    funnel = as_dict(artifact.get("funnel_comparison"))
    old = as_dict(funnel.get("old_d6_funnel"))
    if old.get("available"):
        hi = as_dict(old.get("highlights"))
        weak = as_dict(hi.get("weak_ev_excluded_vs_remaining"))
        gate = as_dict(hi.get("gate_excluded_vs_pass"))
        weak_screen = fmt_screening_effective(screening_effective_from_inversion(weak.get("excluded_beats_remaining")))
        gate_screen = fmt_screening_effective(screening_effective_from_inversion(gate.get("excluded_beats_pass")))
        lines.extend(
            [
                "### old D6 (I4 E0)",
                f"- 弱EV除外 選別: {weak_screen}",
                f"- gate 選別: {gate_screen}",
                f"- 購入 ROI: {_pct(hi.get('purchased_roi'))}",
                "",
            ]
        )
    new = as_dict(funnel.get("new_score_funnel"))
    if new.get("available"):
        lines.append("### new score funnel (edge_ratio_raw)")
        lines.append("")
        lines.append("| stage | remaining ROI | excluded ROI |")
        lines.append("| --- | ---: | ---: |")
        for stage in as_list(new.get("stages")):
            item = as_dict(stage)
            rem = as_dict(item.get("remaining_virtual"))
            exc = as_dict(item.get("excluded_virtual"))
            lines.append(f"| {item.get('stage')} | {_pct(rem.get('roi'))} | {_pct(exc.get('roi'))} |")

    adopt = as_dict(artifact.get("adoption"))
    lines.extend(
        [
            "",
            "## J5. EV スコア候補採否",
            "",
            f"- 単調性あり候補数: {len(as_list(adopt.get('monotonic_score_candidates')))}",
            f"- D6_t6 再設計へ進む: `{adopt.get('proceed_d6_t6_before_monotonic')}`",
            f"- 単調性確認後の preset 再設計: `{adopt.get('proceed_preset_redesign_after_monotonic')}`",
            "",
            str(adopt.get("note", "")),
        ]
    )
    return "\n".join(lines) + "\n"
