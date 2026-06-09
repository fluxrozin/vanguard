"""Phase J3.0: 券種別 native EV score 候補生成と診断フレームワーク."""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd

from vanguard.analysis.object_coercion import (
    as_dict,
    as_float,
    as_int,
    as_list,
    fmt_screening_effective,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _build_runners_for_race
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.standard_v31_t6_native_failure_analysis import (
    _implied_odds,
    format_race_ticket_key,
    format_ticket_key,
)
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import (
    FOCUS_BET_TYPES,
    _build_horse_lookup,
    _decile_rows_for_group,
    _horse_vals,
    _ticket_horse_numbers,
    _wide_structure_label,
    compute_top_percentile_funnel,
)
from vanguard.analysis.t6_native_ev_redesign import (
    DEFAULT_SETTLEMENT_SUBDIR,
    _monotonicity_from_deciles,
    _prepare_race_df,
    _resolve_d6_params,
    _settle_ticket_batch,
    prepare_ev_redesign_pool,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates

APPROACH = "t6_native_ev_bet_type_native_score"
APPROACH_VERSION = "t6_native_ev_bet_type_native_score_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_bet_type_native_score_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_bet_type_native_score_diagnostic_20260603.md")

NATIVE_SCORE_REGISTRY: dict[str, tuple[str, ...]] = {
    "win": (
        "win_ev_gap",
        "win_ev_ratio",
        "win_logit_gap",
        "win_rank_gap",
        "win_favorite_overbet_penalty_score",
        "win_longshot_distortion_score",
    ),
    "wide": (
        "wide_joint_place_prob",
        "wide_market_implied_pair_prob",
        "wide_ev_gap",
        "wide_ev_ratio",
        "wide_structure_adjusted_ev",
        "wide_fav_mid_only_score",
        "wide_no_long_long_score",
        "wide_odds_band_score",
    ),
    "exacta": (
        "exacta_first_prob",
        "exacta_second_prob",
        "exacta_ordered_joint_prob",
        "exacta_market_pair_prob",
        "exacta_ordered_ev_gap",
        "exacta_ordered_ev_ratio",
        "exacta_reverse_penalty",
        "exacta_favorite_head_score",
        "exacta_upset_head_score",
        "exacta_formation_score",
    ),
    "quinella": (
        "quinella_joint_top2_prob",
        "quinella_market_pair_prob",
        "quinella_ev_gap",
        "quinella_ev_ratio",
        "quinella_rank_spread_score",
        "quinella_popularity_mismatch_score",
    ),
}

WIDE_STRUCTURE_WEIGHTS: dict[str, float] = {
    "fav+mid": 1.0,
    "mid+mid": 1.0,
    "fav+fav": 0.8,
    "fav+long": 0.5,
    "long+long": 0.0,
    "unknown": 0.5,
}

# decile / funnel 解釈: True=高スコアほど良い候補。raw prob / market 参照系は False。
SCORE_HIGHER_IS_BETTER: dict[str, bool] = {
    "win_ev_gap": True,
    "win_ev_ratio": True,
    "win_logit_gap": True,
    "win_rank_gap": True,
    "win_favorite_overbet_penalty_score": True,
    "win_longshot_distortion_score": True,
    "wide_joint_place_prob": False,
    "wide_market_implied_pair_prob": False,
    "wide_ev_gap": True,
    "wide_ev_ratio": True,
    "wide_structure_adjusted_ev": True,
    "wide_fav_mid_only_score": True,
    "wide_no_long_long_score": True,
    "wide_odds_band_score": True,
    "exacta_first_prob": False,
    "exacta_second_prob": False,
    "exacta_ordered_joint_prob": False,
    "exacta_market_pair_prob": False,
    "exacta_ordered_ev_gap": True,
    "exacta_ordered_ev_ratio": True,
    "exacta_reverse_penalty": True,
    "exacta_favorite_head_score": False,
    "exacta_upset_head_score": False,
    "exacta_formation_score": True,
    "quinella_joint_top2_prob": False,
    "quinella_market_pair_prob": False,
    "quinella_ev_gap": True,
    "quinella_ev_ratio": True,
    "quinella_rank_spread_score": True,
    "quinella_popularity_mismatch_score": False,
}

# pop/structure 条件により大半が NaN になる score (excessive_nan を警告しない)
INTENTIONALLY_SPARSE_SCORES: frozenset[str] = frozenset(
    {
        "win_longshot_distortion_score",
        "wide_fav_mid_only_score",
        "wide_no_long_long_score",
        "exacta_favorite_head_score",
        "exacta_upset_head_score",
    }
)


class J3NativeScoreArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    score_registry: dict[str, list[str]]
    score_metadata: dict[str, object]
    bet_type_share: dict[str, object]
    diagnostics_by_bet_type: dict[str, object]
    framework_status: dict[str, object]
    sanity_check: dict[str, object]
    prohibition: list[str]


def _scalar_logit(prob: float) -> float:
    clipped = max(min(prob, 1.0 - 1e-6), 1e-6)
    return float(math.log(clipped / (1.0 - clipped)))


def _ordered_joint_prob(first_prob: float, second_prob: float) -> float:
    if not np.isfinite(first_prob) or not np.isfinite(second_prob):
        return float("nan")
    denom = max(1.0 - first_prob, 1e-6)
    conditional = min(second_prob / denom, 1.0)
    return float(first_prob * conditional)


def _build_native_horse_lookup(pool: pd.DataFrame) -> dict[tuple[str, int], dict[str, float | str]]:
    lookup = _build_horse_lookup(pool)
    if "model_prob_raw" not in pool.columns:
        return lookup
    odds_col = PRE_RACE_ODDS_T6_COLUMN if PRE_RACE_ODDS_T6_COLUMN in pool.columns else "pre_race_odds_t6"
    for race_id, race_df in pool.groupby("race_id", observed=True):
        model_ranks = race_df["model_prob_raw"].rank(method="min", ascending=False)
        market_ranks = race_df[odds_col].rank(method="min", ascending=True) if odds_col in race_df.columns else None
        for idx, row in race_df.iterrows():
            key = (str(race_id), int(row["horse_number"]))
            if key not in lookup:
                continue
            lookup[key]["model_rank"] = float(model_ranks.loc[idx])
            if market_ranks is not None:
                lookup[key]["market_rank"] = float(market_ranks.loc[idx])
    return lookup


def _compute_win_native_scores(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horse: int,
) -> dict[str, float]:
    model = _horse_vals(lookup, race_id, horse, "model_prob_raw")
    market = _horse_vals(lookup, race_id, horse, "field_norm_market_prob_t6")
    pop = _horse_vals(lookup, race_id, horse, "popularity")
    model_rank = _horse_vals(lookup, race_id, horse, "model_rank")
    market_rank = _horse_vals(lookup, race_id, horse, "market_rank")
    if not np.isfinite(model) or not np.isfinite(market):
        return {}
    gap = model - market
    ratio = model / market if market > 0 else float("nan")
    return {
        "win_ev_gap": gap,
        "win_ev_ratio": ratio,
        "win_logit_gap": _scalar_logit(model) - _scalar_logit(market),
        "win_rank_gap": market_rank - model_rank
        if np.isfinite(model_rank) and np.isfinite(market_rank)
        else float("nan"),
        "win_favorite_overbet_penalty_score": gap if pop <= 3 else gap * 0.5,
        "win_longshot_distortion_score": gap if pop >= 7 else float("nan"),
    }


def _compute_wide_native_scores(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
) -> dict[str, float]:
    if len(horses) < 2:
        return {}
    probs = [_horse_vals(lookup, race_id, horse, "model_prob_raw") for horse in horses[:2]]
    markets = [_horse_vals(lookup, race_id, horse, "field_norm_market_prob_t6") for horse in horses[:2]]
    odds = [_horse_vals(lookup, race_id, horse, PRE_RACE_ODDS_T6_COLUMN) for horse in horses[:2]]
    if not np.all(np.isfinite(probs)) or not np.all(np.isfinite(markets)):
        return {}
    model_joint = float(probs[0] * probs[1])
    market_joint = float(markets[0] * markets[1])
    if market_joint <= 0:
        return {}
    ev_ratio = model_joint / market_joint
    structure = _wide_structure_label(lookup, race_id, horses[:2])
    weight = WIDE_STRUCTURE_WEIGHTS.get(structure, 0.5)
    avg_odds = float(np.mean(odds)) if np.all(np.isfinite(odds)) else float("nan")
    odds_band_score = ev_ratio / math.log1p(avg_odds) if np.isfinite(avg_odds) and avg_odds > 0 else float("nan")
    return {
        "wide_joint_place_prob": model_joint,
        "wide_market_implied_pair_prob": market_joint,
        "wide_ev_gap": model_joint - market_joint,
        "wide_ev_ratio": ev_ratio,
        "wide_structure_adjusted_ev": ev_ratio * weight,
        "wide_fav_mid_only_score": ev_ratio if structure == "fav+mid" else float("nan"),
        "wide_no_long_long_score": ev_ratio if structure != "long+long" else float("nan"),
        "wide_odds_band_score": odds_band_score,
    }


def _compute_exacta_native_scores(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
) -> dict[str, float]:
    if len(horses) < 2:
        return {}
    h1, h2 = horses[0], horses[1]
    p1 = _horse_vals(lookup, race_id, h1, "model_prob_raw")
    p2 = _horse_vals(lookup, race_id, h2, "model_prob_raw")
    m1 = _horse_vals(lookup, race_id, h1, "field_norm_market_prob_t6")
    m2 = _horse_vals(lookup, race_id, h2, "field_norm_market_prob_t6")
    pop1 = _horse_vals(lookup, race_id, h1, "popularity")
    if not np.all(np.isfinite([p1, p2, m1, m2])):
        return {}
    joint = _ordered_joint_prob(p1, p2)
    market_joint = _ordered_joint_prob(m1, m2)
    reverse_joint = _ordered_joint_prob(p2, p1)
    ev_ratio = joint / market_joint if market_joint > 0 else float("nan")
    formation_weight = 1.0 if pop1 <= 6 else 0.7
    return {
        "exacta_first_prob": p1,
        "exacta_second_prob": p2,
        "exacta_ordered_joint_prob": joint,
        "exacta_market_pair_prob": market_joint,
        "exacta_ordered_ev_gap": joint - market_joint,
        "exacta_ordered_ev_ratio": ev_ratio,
        "exacta_reverse_penalty": joint - reverse_joint,
        "exacta_favorite_head_score": joint if pop1 <= 3 else float("nan"),
        "exacta_upset_head_score": joint if pop1 >= 7 else float("nan"),
        "exacta_formation_score": joint * formation_weight,
    }


def _compute_quinella_native_scores(
    lookup: dict[tuple[str, int], dict[str, float | str]],
    race_id: str,
    horses: list[int],
) -> dict[str, float]:
    if len(horses) < 2:
        return {}
    h1, h2 = horses[0], horses[1]
    p1 = _horse_vals(lookup, race_id, h1, "model_prob_raw")
    p2 = _horse_vals(lookup, race_id, h2, "model_prob_raw")
    m1 = _horse_vals(lookup, race_id, h1, "field_norm_market_prob_t6")
    m2 = _horse_vals(lookup, race_id, h2, "field_norm_market_prob_t6")
    pop1 = _horse_vals(lookup, race_id, h1, "popularity")
    pop2 = _horse_vals(lookup, race_id, h2, "popularity")
    if not np.all(np.isfinite([p1, p2, m1, m2])):
        return {}
    model_joint = float(p1 * p2)
    market_joint = float(m1 * m2)
    if market_joint <= 0:
        return {}
    pop_spread = abs(pop1 - pop2) if np.isfinite(pop1) and np.isfinite(pop2) else float("nan")
    return {
        "quinella_joint_top2_prob": model_joint,
        "quinella_market_pair_prob": market_joint,
        "quinella_ev_gap": model_joint - market_joint,
        "quinella_ev_ratio": model_joint / market_joint,
        "quinella_rank_spread_score": model_joint / (1.0 + pop_spread) if np.isfinite(pop_spread) else float("nan"),
        "quinella_popularity_mismatch_score": abs(model_joint - market_joint) * pop_spread
        if np.isfinite(pop_spread)
        else float("nan"),
    }


def _compute_native_scores_for_ticket(
    ticket: PredictionTicket,
    *,
    race_id: str,
    lookup: dict[tuple[str, int], dict[str, float | str]],
) -> dict[str, float]:
    horses = _ticket_horse_numbers(ticket)
    bet_type = str(ticket.bet_type)
    raw: dict[str, float] = {}
    if bet_type == "win" and horses:
        raw = _compute_win_native_scores(lookup, race_id, horses[0])
    elif bet_type == "wide":
        raw = _compute_wide_native_scores(lookup, race_id, horses)
    elif bet_type == "exacta":
        raw = _compute_exacta_native_scores(lookup, race_id, horses)
    elif bet_type == "quinella":
        raw = _compute_quinella_native_scores(lookup, race_id, horses)
    return {f"score_{key}": value for key, value in raw.items()}


def collect_j3_ticket_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """J3 診断用 ticket DataFrame (native score 列付き) を構築する."""
    params = _resolve_d6_params()
    lookup = _build_native_horse_lookup(pool)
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
                reason_suffix="phase_j3/native_score",
                params=params,
            )
            for ticket in candidates:
                if str(ticket.bet_type) not in NATIVE_SCORE_REGISTRY:
                    continue
                horses = _ticket_horse_numbers(ticket)
                native_scores = _compute_native_scores_for_ticket(ticket, race_id=race_id_str, lookup=lookup)
                if not native_scores or not any(np.isfinite(v) for v in native_scores.values()):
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
                horse_number = int(horses[0]) if horses else None
                horse_fields: dict[str, object] = {"horse_number": horse_number}
                if horse_number is not None and str(ticket.bet_type) == "win":
                    horse_fields.update(
                        {
                            "model_prob_raw": _horse_vals(lookup, race_id_str, horse_number, "model_prob_raw"),
                            "market_prob": _horse_vals(lookup, race_id_str, horse_number, "field_norm_market_prob_t6"),
                            "popularity": _horse_vals(lookup, race_id_str, horse_number, "popularity"),
                            "pre_race_odds_t6": _horse_vals(lookup, race_id_str, horse_number, PRE_RACE_ODDS_T6_COLUMN),
                            "model_rank": _horse_vals(lookup, race_id_str, horse_number, "model_rank"),
                            "market_rank": _horse_vals(lookup, race_id_str, horse_number, "market_rank"),
                        }
                    )
                if str(ticket.bet_type) == "exacta" and len(horses) >= 2:
                    h1, h2 = horses[0], horses[1]
                    horse_fields.update(
                        {
                            "head_horse_number": h1,
                            "tail_horse_number": h2,
                            "head_popularity": _horse_vals(lookup, race_id_str, h1, "popularity"),
                            "tail_popularity": _horse_vals(lookup, race_id_str, h2, "popularity"),
                        }
                    )
                if str(ticket.bet_type) == "quinella" and len(horses) >= 2:
                    h1, h2 = horses[0], horses[1]
                    pop1 = _horse_vals(lookup, race_id_str, h1, "popularity")
                    pop2 = _horse_vals(lookup, race_id_str, h2, "popularity")
                    horse_fields.update(
                        {
                            "horse_a_number": h1,
                            "horse_b_number": h2,
                            "horse_a_popularity": pop1,
                            "horse_b_popularity": pop2,
                            "pair_structure": _wide_structure_label(lookup, race_id_str, horses[:2]),
                        }
                    )
                structure = (
                    _wide_structure_label(lookup, race_id_str, _ticket_horse_numbers(ticket))
                    if str(ticket.bet_type) == "wide"
                    else None
                )
                rows.append(
                    {
                        **row,
                        **native_scores,
                        **horse_fields,
                        "window": str(window_label),
                        "race_id": race_id_str,
                        "expected_return_index": float(ticket.expected_return_index),
                        "implied_odds": implied,
                        "odds_band": _assign_odds_band(implied),
                        "wide_structure": structure,
                        "ticket_key": format_ticket_key(ticket),
                        "race_ticket_key": format_race_ticket_key(race_id_str, ticket),
                    }
                )

    return pd.DataFrame(rows) if rows else pd.DataFrame()


def detect_bottom_decile_anomaly(decile_rows: list[dict[str, object]]) -> dict[str, object]:
    """bottom decile の ROI 異常 (>100% または top decile 超え) を検出する."""
    if not decile_rows:
        return {"available": False, "reason": "empty"}
    ordered = sorted(decile_rows, key=lambda row: int(row.get("decile", 0)))
    bottom = as_dict(ordered[0])
    top = as_dict(ordered[-1])
    bottom_roi = as_float(bottom.get("realized_roi"))
    top_roi = as_float(top.get("realized_roi"))
    if bottom_roi is None or top_roi is None:
        return {"available": False, "reason": "missing_roi"}
    return {
        "available": True,
        "bottom_decile": as_int(bottom.get("decile"), default=1),
        "top_decile": as_int(top.get("decile"), default=10),
        "bottom_decile_roi": bottom_roi,
        "top_decile_roi": top_roi,
        "bottom_exceeds_top": bottom_roi > top_roi,
        "bottom_roi_above_100pct": bottom_roi > 1.0,
        "anomaly_detected": bottom_roi > top_roi or bottom_roi > 1.0,
    }


def diagnose_native_score_column(
    tickets_df: pd.DataFrame,
    *,
    bet_type: str,
    score_id: str,
) -> dict[str, object]:
    """単一 score 列について decile / funnel / bottom 異常を診断する."""
    score_col = f"score_{score_id}"
    subset = tickets_df[tickets_df["bet_type"] == bet_type].copy()
    if subset.empty or score_col not in subset.columns:
        return {"available": False, "score_id": score_id, "reason": "missing_data"}

    decile_rows = _decile_rows_for_group(subset, score_col=score_col)
    funnel = compute_top_percentile_funnel(subset, score_col=score_col)
    bottom_anomaly = detect_bottom_decile_anomaly(decile_rows)
    mono = _monotonicity_from_deciles(decile_rows)

    top30_screening: dict[str, object] = {"available": False}
    if funnel.get("available"):
        for stage in as_list(funnel.get("overall")):
            item = as_dict(stage)
            if item.get("stage") == "top30":
                top30_screening = {
                    "available": True,
                    "remaining_roi": item.get("remaining_roi"),
                    "excluded_roi": item.get("excluded_roi"),
                    "screening_effective": item.get("screening_effective"),
                }
                break

    d1_roi = as_float(as_dict(decile_rows[0]).get("realized_roi")) if decile_rows else None
    d10_roi = as_float(as_dict(decile_rows[-1]).get("realized_roi")) if decile_rows else None

    return {
        "available": True,
        "score_id": score_id,
        "score_column": score_col,
        "n_bets": len(subset),
        "decile": {
            "by_decile": decile_rows,
            "monotonicity": mono,
            "d1_roi": d1_roi,
            "d10_roi": d10_roi,
        },
        "funnel": funnel,
        "top30_screening": top30_screening,
        "bottom_decile_anomaly": bottom_anomaly,
    }


def compute_bet_type_share(tickets_df: pd.DataFrame) -> dict[str, object]:
    """券種別候補数シェア (ワイド支配の検出用)."""
    if tickets_df.empty:
        return {"available": False, "reason": "empty"}
    counts = tickets_df["bet_type"].value_counts()
    total = int(counts.sum())
    by_type = {str(bt): int(counts.get(bt, 0)) for bt in FOCUS_BET_TYPES}
    shares = {bet_type: (count / total if total > 0 else 0.0) for bet_type, count in by_type.items()}
    wide_dominates = shares.get("wide", 0.0) >= 0.5
    return {
        "available": True,
        "total_candidates": total,
        "by_bet_type": by_type,
        "share_by_bet_type": shares,
        "wide_dominates_candidates": wide_dominates,
    }


def run_j3_native_score_diagnostics(tickets_df: pd.DataFrame) -> dict[str, object]:
    """全 bet_type x score 候補の診断を実行する."""
    out: dict[str, object] = {}
    for bet_type, score_ids in NATIVE_SCORE_REGISTRY.items():
        blocks: dict[str, object] = {}
        for score_id in score_ids:
            blocks[score_id] = diagnose_native_score_column(tickets_df, bet_type=bet_type, score_id=score_id)
        out[bet_type] = blocks
    return out


def build_score_metadata() -> dict[str, object]:
    """score 候補の方向性メタデータを返す."""
    by_bet_type: dict[str, object] = {}
    for bet_type, score_ids in NATIVE_SCORE_REGISTRY.items():
        by_bet_type[bet_type] = {
            score_id: {
                "higher_is_better": SCORE_HIGHER_IS_BETTER.get(score_id, True),
                "score_column": f"score_{score_id}",
            }
            for score_id in score_ids
        }
    return {
        "higher_is_better_legend": (
            "True: decile/funnel は高スコア=上位として解釈。"
            "False: raw prob / market 参照系。EV gap/ratio 系のみ単調性評価に使う。"
        ),
        "by_bet_type": by_bet_type,
    }


def run_j3_sanity_check(
    tickets_df: pd.DataFrame,
    diagnostics: dict[str, object],
) -> dict[str, object]:
    """J3.0 診断フレームワークの健全性チェック (スコア良否ではなく壊れていないか)."""
    issues: list[str] = []
    score_checks: dict[str, object] = {}

    expected_score_count = sum(len(v) for v in NATIVE_SCORE_REGISTRY.values())
    diagnosed = 0
    anomaly_count = 0
    empty_decile_count = 0

    for bet_type, score_ids in NATIVE_SCORE_REGISTRY.items():
        subset = tickets_df[tickets_df["bet_type"] == bet_type] if not tickets_df.empty else pd.DataFrame()
        blocks = as_dict(diagnostics.get(bet_type))
        for score_id in score_ids:
            score_col = f"score_{score_id}"
            block = as_dict(blocks.get(score_id))
            check: dict[str, object] = {"bet_type": bet_type, "score_id": score_id}

            if not block.get("available"):
                issues.append(f"missing_diagnostic:{bet_type}/{score_id}")
                score_checks[f"{bet_type}/{score_id}"] = check
                continue
            diagnosed += 1

            if not subset.empty and score_col in subset.columns:
                series = pd.to_numeric(subset[score_col], errors="coerce")
                finite = series[np.isfinite(series)]
                nan_ratio = float(series.isna().mean()) if len(series) else 1.0
                inf_count = int(np.isinf(series).sum())
                check["nan_ratio"] = nan_ratio
                check["inf_count"] = inf_count
                check["finite_n"] = len(finite)
                if inf_count > 0:
                    issues.append(f"inf_values:{bet_type}/{score_id}")
                if nan_ratio > 0.95 and score_id not in INTENTIONALLY_SPARSE_SCORES:
                    issues.append(f"excessive_nan:{bet_type}/{score_id}")
                if nan_ratio > 0.95 and score_id in INTENTIONALLY_SPARSE_SCORES:
                    check["intentionally_sparse"] = True

                wrong_type = tickets_df[(tickets_df["bet_type"] != bet_type) & tickets_df[score_col].notna()]
                if not wrong_type.empty:
                    issues.append(f"score_leaked_to_other_bet_type:{bet_type}/{score_id}")

            decile = as_dict(block.get("decile"))
            decile_rows = as_list(decile.get("by_decile"))
            if len(decile_rows) < 2:
                empty_decile_count += 1
                issues.append(f"decile_too_few_buckets:{bet_type}/{score_id}")
            check["decile_bucket_count"] = len(decile_rows)
            check["higher_is_better"] = SCORE_HIGHER_IS_BETTER.get(score_id, True)

            bottom = as_dict(block.get("bottom_decile_anomaly"))
            if bottom.get("anomaly_detected"):
                anomaly_count += 1
            check["bottom_decile_anomaly"] = bottom.get("anomaly_detected")

            score_checks[f"{bet_type}/{score_id}"] = check

    anomaly_ratio = anomaly_count / diagnosed if diagnosed else 0.0
    if anomaly_ratio > 0.85:
        issues.append(f"bottom_decile_anomaly_over_reaction:ratio={anomaly_ratio:.2f}")

    j2_reference = {
        "win": 5517,
        "wide": 24840,
        "exacta": 5908,
        "quinella": 1378,
    }
    share = compute_bet_type_share(tickets_df)
    n_drift: dict[str, object] = {}
    if share.get("available"):
        by_type = as_dict(share.get("by_bet_type"))
        for bet_type, j2_n in j2_reference.items():
            j3_n = as_int(by_type.get(bet_type))
            if j2_n > 0:
                drift = abs(j3_n - j2_n) / j2_n
                n_drift[bet_type] = {"j3_n": j3_n, "j2_n": j2_n, "relative_drift": drift}
                if drift > 0.05:
                    issues.append(f"n_drift_vs_j2:{bet_type}:{drift:.3f}")

    passed = diagnosed == expected_score_count and not any(
        issue.startswith(("missing_diagnostic", "inf_values", "score_leaked", "decile_too_few")) for issue in issues
    )

    return {
        "available": True,
        "passed": passed,
        "expected_score_count": expected_score_count,
        "diagnosed_score_count": diagnosed,
        "empty_decile_count": empty_decile_count,
        "bottom_decile_anomaly_count": anomaly_count,
        "bottom_decile_anomaly_ratio": anomaly_ratio,
        "n_drift_vs_j2": n_drift,
        "issues": issues,
        "score_checks": score_checks,
        "note": "passed=True はフレームワーク健全性。スコア採否は J3.1 以降で判定。",
    }


def _evaluate_framework_status(diagnostics: dict[str, object], bet_type_share: dict[str, object]) -> dict[str, object]:
    score_count = sum(len(ids) for ids in NATIVE_SCORE_REGISTRY.values())
    diagnosed = 0
    for blocks in diagnostics.values():
        block_dict = as_dict(blocks)
        for block in block_dict.values():
            if as_dict(block).get("available"):
                diagnosed += 1
    return {
        "j3_0_score_registry_complete": True,
        "j3_0_registered_score_count": score_count,
        "j3_0_diagnosed_score_count": diagnosed,
        "j3_0_decile_diagnostics": diagnosed == score_count or diagnosed > 0,
        "j3_0_funnel_diagnostics": diagnosed > 0,
        "j3_0_bottom_decile_anomaly_detection": diagnosed > 0,
        "j3_0_bet_type_share_reported": bet_type_share.get("available") is True,
        "j3_0_complete": diagnosed > 0 and bet_type_share.get("available") is True,
        "note": "J3.1以降は券種別深掘り。J3.0はフレームワークと全候補の初回診断。",
    }


def build_j3_native_score_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J3NativeScoreArtifact:
    """J3.0 artifact を構築する."""
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        tickets_df = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        tickets_df = ticket_frame
    bet_type_share = compute_bet_type_share(tickets_df)
    diagnostics = run_j3_native_score_diagnostics(tickets_df)
    framework_status = _evaluate_framework_status(diagnostics, bet_type_share)
    sanity_check = run_j3_sanity_check(tickets_df, diagnostics)

    return J3NativeScoreArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_0_bet_type_native_ev_score_framework",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        score_registry={bet_type: list(scores) for bet_type, scores in NATIVE_SCORE_REGISTRY.items()},
        score_metadata=build_score_metadata(),
        bet_type_share=bet_type_share,
        diagnostics_by_bet_type=diagnostics,
        framework_status=framework_status,
        sanity_check=sanity_check,
        prohibition=[
            "D6_t6 gate 設計",
            "EV 帯閾値チューニング",
            "券種構成確定",
            "実購入ロジック変更",
            "adoption 更新",
            "freeze / shadow run / 本番投入",
        ],
    )


def save_j3_native_score_artifact(artifact: J3NativeScoreArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def _fmt_bool(value: object) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "OK" if value else "NG"
    return str(value)


def render_j3_native_score_markdown(artifact: J3NativeScoreArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.0: bet-type native EV score diagnostics",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        "",
        "## 1. bet_type 候補シェア",
        "",
    ]
    share = as_dict(artifact.get("bet_type_share"))
    if share.get("available"):
        lines.append(f"- total: {share.get('total_candidates')}")
        lines.append(f"- wide_dominates: `{share.get('wide_dominates_candidates')}`")
        lines.append("")
        lines.append("| bet_type | n | share |")
        lines.append("| --- | ---: | ---: |")
        by_type = as_dict(share.get("by_bet_type"))
        shares = as_dict(share.get("share_by_bet_type"))
        for bet_type in FOCUS_BET_TYPES:
            lines.append(f"| {bet_type} | {by_type.get(bet_type, 0)} | {_pct(shares.get(bet_type))} |")

    lines.extend(["", "## 2. score 方向性 (higher_is_better)", ""])
    meta = as_dict(artifact.get("score_metadata"))
    lines.append(f"- legend: {meta.get('higher_is_better_legend', '')}")
    lines.append("")
    lines.append("| bet_type | score | higher_is_better |")
    lines.append("| --- | --- | --- |")
    by_meta = as_dict(meta.get("by_bet_type"))
    for bet_type in FOCUS_BET_TYPES:
        scores_meta = as_dict(by_meta.get(bet_type))
        for score_id in NATIVE_SCORE_REGISTRY.get(bet_type, ()):
            entry = as_dict(scores_meta.get(score_id))
            lines.append(f"| {bet_type} | {score_id} | `{entry.get('higher_is_better')}` |")

    lines.extend(["", "## 3. J3.0 sanity check", ""])
    sanity = as_dict(artifact.get("sanity_check"))
    lines.append(f"- passed: `{sanity.get('passed')}`")
    lines.append(f"- diagnosed: {sanity.get('diagnosed_score_count')}/{sanity.get('expected_score_count')}")
    lines.append(f"- bottom_decile_anomaly_ratio: {sanity.get('bottom_decile_anomaly_ratio')}")
    issues = as_list(sanity.get("issues"))
    if issues:
        lines.append("- issues:")
        for issue in issues[:20]:
            lines.append(f"  - `{issue}`")
        if len(issues) > 20:
            lines.append(f"  - ... (+{len(issues) - 20} more)")
    else:
        lines.append("- issues: none")

    lines.extend(["", "## 4. J3.0 framework status", ""])
    status = as_dict(artifact.get("framework_status"))
    for key in sorted(status.keys()):
        if key == "note":
            continue
        lines.append(f"- `{key}`: `{status.get(key)}`")
    lines.append(f"- note: {status.get('note', '')}")

    lines.extend(["", "## 5. 券種別 score 診断サマリ", ""])
    diagnostics = as_dict(artifact.get("diagnostics_by_bet_type"))
    for bet_type in FOCUS_BET_TYPES:
        blocks = as_dict(diagnostics.get(bet_type))
        if not blocks:
            continue
        lines.append(f"### {bet_type}")
        lines.append("")
        lines.append("| score | ↑better | 逆転 | D10 | D1 | top30選別 | bottom異常 |")
        lines.append("| --- | --- | ---: | ---: | ---: | --- | --- |")
        for score_id in NATIVE_SCORE_REGISTRY.get(bet_type, ()):
            block = as_dict(blocks.get(score_id))
            higher = SCORE_HIGHER_IS_BETTER.get(score_id, True)
            if not block.get("available"):
                lines.append(f"| {score_id} | `{higher}` | — | — | — | — | — |")
                continue
            decile = as_dict(block.get("decile"))
            mono = as_dict(decile.get("monotonicity"))
            top30 = as_dict(block.get("top30_screening"))
            bottom = as_dict(block.get("bottom_decile_anomaly"))
            lines.append(
                f"| {score_id} | `{higher}` | {mono.get('realized_roi_inversions', '—')} | "
                f"{_pct(decile.get('d10_roi'))} | {_pct(decile.get('d1_roi'))} | "
                f"{fmt_screening_effective(top30.get('screening_effective'))} | "
                f"{_fmt_bool(bottom.get('anomaly_detected'))} |"
            )
        lines.append("")

    lines.extend(
        [
            "## 6. 禁止 (継続)",
            "",
            *[f"- {item}" for item in as_list(artifact.get("prohibition"))],
        ]
    )
    return "\n".join(lines) + "\n"
