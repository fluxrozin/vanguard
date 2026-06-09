"""Phase J3.4: 馬連 native EV score 深掘り診断 (joint top2 / 人気歪み / wide 役割分離)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import (
    _decile_rows_for_group,
    compute_top_percentile_funnel,
)
from vanguard.analysis.t6_native_ev_bet_type_native_score import (
    INTENTIONALLY_SPARSE_SCORES,
    SCORE_HIGHER_IS_BETTER,
    collect_j3_ticket_frame,
    detect_bottom_decile_anomaly,
    prepare_ev_redesign_pool,
)
from vanguard.analysis.t6_native_ev_redesign import _assign_score_decile

APPROACH = "t6_native_ev_quinella_score_deepdive"
APPROACH_VERSION = "t6_native_ev_quinella_score_deepdive_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_quinella_score_deepdive_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_quinella_score_deepdive_20260603.md")

QUINELLA_PRIMARY_SCORES: tuple[str, ...] = (
    "quinella_ev_gap",
    "quinella_ev_ratio",
    "quinella_joint_top2_prob",
    "quinella_popularity_mismatch_score",
)
QUINELLA_SECONDARY_SCORES: tuple[str, ...] = (
    "quinella_market_pair_prob",
    "quinella_rank_spread_score",
)
QUINELLA_ALL_SCORES: tuple[str, ...] = QUINELLA_PRIMARY_SCORES + QUINELLA_SECONDARY_SCORES

TOP_K_PER_RACE: tuple[int, ...] = (1, 3, 5)
PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 3, 5, 10)
SPARSE_SAMPLE_THRESHOLD = 1500

WIDE_CORE_STRUCTURES: frozenset[str] = frozenset({"fav+mid", "mid+mid"})

HYPOTHESES: dict[str, str] = {
    "Q1": "馬連は wide より EV が高く、exacta より安定する中間券種である",
    "Q2": "joint_top2_prob / market_pair_prob の乖離に選別力がある",
    "Q3": "popularity mismatch、人気馬+中穴・中穴+中穴に勝ち筋がある",
    "Q4": "fav+fav は安定するが EV は伸びにくい",
    "Q5": "long+long は高配当依存で、再現性が低い",
    "Q6": "top-k per race 制限で ROI が改善する",
    "Q7": "wide core tier と重複しすぎるなら、役割分離が必要",
}

RANK_SPREAD_BUCKETS: tuple[tuple[str, float, float], ...] = (
    ("tight_0_2", 0.0, 2.0),
    ("mid_3_5", 3.0, 5.0),
    ("wide_6_plus", 6.0, 18.0),
)


class J34QuinellaDeepdiveArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    hypotheses: dict[str, str]
    quinella_ticket_count: int
    quinella_race_count: int
    tickets_per_race: float
    cross_bet_type_baseline: dict[str, object]
    baseline: dict[str, object]
    by_score: dict[str, object]
    wide_overlap: dict[str, object]
    hypothesis_judgment: dict[str, object]
    quinella_verdict: dict[str, object]
    next_step_recommendation: dict[str, object]
    prohibition: list[str]


def _score_col(score_id: str) -> str:
    return f"score_{score_id}"


def _summarize_df(df: pd.DataFrame) -> dict[str, object]:
    if df.empty:
        return {"available": False, "n_bets": 0, "n_races": 0, "roi": None, "hit_rate": None}
    summary = _summarize_simulation_tickets(df)
    n_races = int(df["race_id"].nunique()) if "race_id" in df.columns else 0
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "n_races": n_races,
        "tickets_per_race": float(len(df) / n_races) if n_races else None,
        "roi": float(summary["roi"]),
        "hit_rate": float(summary["hit_rate"]),
        "total_profit": float(df["profit"].sum()) if "profit" in df.columns else None,
    }


def _race_level_metrics(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "race_id" not in df.columns:
        return {"available": False, "reason": "empty"}
    by_race = df.groupby("race_id", observed=True).agg(
        profit=("profit", "sum"),
        bet_amount=("bet_amount", "sum"),
    )
    by_race["profit_rate"] = by_race["profit"] / by_race["bet_amount"].replace(0, pd.NA)
    by_race["recovery_rate"] = 1.0 + by_race["profit_rate"]
    valid_profit = by_race["profit_rate"].dropna()
    valid_recovery = by_race["recovery_rate"].dropna()
    return {
        "available": True,
        "n_races": len(by_race),
        "race_mean_profit_rate": float(valid_profit.mean()) if not valid_profit.empty else None,
        "race_mean_recovery_rate": float(valid_recovery.mean()) if not valid_recovery.empty else None,
        "positive_race_share": float((by_race["profit"] > 0).mean()) if len(by_race) else None,
    }


def summarize_ticket_and_race(df: pd.DataFrame) -> dict[str, object]:
    return {
        "available": True,
        "ticket_level": _summarize_df(df),
        "race_level": _race_level_metrics(df),
    }


def prepare_quinella_deepdive_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """馬連 ticket + pair 観測列付き DataFrame を返す."""
    all_tickets = (
        ticket_frame
        if ticket_frame is not None
        else collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    )
    if all_tickets.empty:
        return pd.DataFrame()
    quin = all_tickets[all_tickets["bet_type"] == "quinella"].copy()
    if quin.empty:
        return quin

    quin["race_id"] = quin["race_id"].astype(str)
    quin["pair_structure"] = quin.get("pair_structure", "unknown").fillna("unknown").astype(str)

    pop_a = pd.to_numeric(quin.get("horse_a_popularity"), errors="coerce")
    pop_b = pd.to_numeric(quin.get("horse_b_popularity"), errors="coerce")
    quin["pop_spread"] = (pop_a - pop_b).abs()
    quin["rank_spread_bucket"] = [
        _rank_spread_bucket(float(v)) if pd.notna(v) else "unknown" for v in quin["pop_spread"]
    ]

    model_joint = pd.to_numeric(quin.get(_score_col("quinella_joint_top2_prob")), errors="coerce")
    market_joint = pd.to_numeric(quin.get(_score_col("quinella_market_pair_prob")), errors="coerce")
    quin["model_joint_decile"] = _assign_score_decile(model_joint.fillna(0.0))
    quin["market_joint_decile"] = _assign_score_decile(market_joint.fillna(0.0))

    race_counts = quin.groupby("race_id", observed=True).size()
    race_counts.name = "race_candidate_count"
    quin = quin.merge(race_counts, left_on="race_id", right_index=True, how="left")
    return quin


def _rank_spread_bucket(spread: float) -> str:
    for label, lo, hi in RANK_SPREAD_BUCKETS:
        if lo <= spread <= hi:
            return label
    return "wide_6_plus"


def decompose_by_pair_structure(quin_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for structure, grp in quin_df.groupby("pair_structure", observed=True):
        rows.append({"pair_structure": str(structure), **summarize_ticket_and_race(grp)})
    rows.sort(
        key=lambda r: as_float(as_dict(r.get("ticket_level")).get("roi"), default=0.0),
        reverse=True,
    )
    return {"available": True, "by_structure": rows}


def decompose_by_rank_spread(quin_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for bucket, grp in quin_df.groupby("rank_spread_bucket", observed=True):
        rows.append({"rank_spread_bucket": str(bucket), **summarize_ticket_and_race(grp)})
    return {"available": True, "by_rank_spread": rows}


def decompose_model_market_grid(quin_df: pd.DataFrame) -> dict[str, object]:
    if quin_df.empty:
        return {"available": False, "reason": "empty"}
    cells: list[dict[str, object]] = []
    for key, grp in quin_df.groupby(["model_joint_decile", "market_joint_decile"], observed=True):
        m_dec, k_dec = cast(tuple[int, int], key)
        cells.append(
            {
                "model_joint_decile": int(m_dec),
                "market_joint_decile": int(k_dec),
                **_summarize_df(grp),
            }
        )
    high_model_low_market = quin_df[(quin_df["model_joint_decile"] >= 8) & (quin_df["market_joint_decile"] <= 3)]
    return {
        "available": True,
        "cells": cells,
        "high_model_low_market": _summarize_df(high_model_low_market),
    }


def select_top_k_per_race(quin_df: pd.DataFrame, score_id: str, k: int) -> pd.DataFrame:
    col = _score_col(score_id)
    if col not in quin_df.columns or quin_df.empty:
        return pd.DataFrame()
    higher = SCORE_HIGHER_IS_BETTER.get(score_id, True)
    scores = pd.to_numeric(quin_df[col], errors="coerce")
    work = quin_df.loc[scores.notna()].copy()
    if work.empty:
        return pd.DataFrame()
    work["_score"] = scores.loc[work.index]
    chunks: list[pd.DataFrame] = []
    for _, grp in work.groupby("race_id", observed=True):
        ordered = grp.sort_values("_score", ascending=not higher)
        chunks.append(ordered.head(k))
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()


def analyze_top_k_per_race(quin_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    baseline = summarize_ticket_and_race(quin_df)
    baseline_roi = as_float(as_dict(baseline.get("ticket_level")).get("roi"))
    rows: list[dict[str, object]] = []
    for k in TOP_K_PER_RACE:
        subset = select_top_k_per_race(quin_df, score_id, k)
        summary = summarize_ticket_and_race(subset)
        subset_roi = as_float(as_dict(summary.get("ticket_level")).get("roi"))
        rows.append(
            {
                "top_k": k,
                "label": f"quinella_top{k}_per_race",
                "improves_vs_baseline": (
                    subset_roi is not None and baseline_roi is not None and subset_roi > baseline_roi + 0.02
                ),
                **summary,
            }
        )
    return {"available": True, "score_id": score_id, "baseline": baseline, "by_top_k": rows}


def analyze_payout_contribution(quin_df: pd.DataFrame) -> dict[str, object]:
    if quin_df.empty or "payout" not in quin_df.columns:
        return {"available": False, "reason": "empty"}
    base = summarize_ticket_and_race(quin_df)
    hits = quin_df[quin_df["is_hit"] == 1].copy().sort_values("payout", ascending=False)
    trimmed: list[dict[str, object]] = []
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            trimmed.append({"exclude_top_n_hits": n, "available": False, "reason": "insufficient_hits"})
            continue
        exclude_ids = hits.head(n).index
        remaining = quin_df.drop(index=exclude_ids, errors="ignore")
        trimmed.append({"exclude_top_n_hits": n, **summarize_ticket_and_race(remaining)})
    top_hit_share = None
    total_profit = float(quin_df["profit"].sum())
    if not hits.empty and total_profit != 0:
        top_hit_share = float(hits.head(3)["profit"].sum() / total_profit)
    return {
        "available": True,
        "baseline": base,
        "roi_excluding_top_hits": trimmed,
        "top3_hit_profit_share": top_hit_share,
    }


def analyze_race_level_aggregation(quin_df: pd.DataFrame) -> dict[str, object]:
    if quin_df.empty:
        return {"available": False, "reason": "empty"}
    by_race = quin_df.groupby("race_id", observed=True).agg(
        profit=("profit", "sum"),
        bet_amount=("bet_amount", "sum"),
        n_tickets=("profit", "count"),
    )
    by_race["profit_rate"] = by_race["profit"] / by_race["bet_amount"].replace(0, pd.NA)
    by_race["recovery_rate"] = 1.0 + by_race["profit_rate"]
    total_profit = float(by_race["profit"].sum())
    top10_share = (
        float(by_race.sort_values("profit", ascending=False).head(10)["profit"].sum() / total_profit)
        if total_profit != 0
        else None
    )
    return {
        "available": True,
        "unique_races": len(by_race),
        "top10_race_profit_share": top10_share,
        "race_mean_profit_rate": float(by_race["profit_rate"].mean()),
        "race_mean_recovery_rate": float(by_race["recovery_rate"].mean()),
    }


def analyze_wide_overlap(quin_df: pd.DataFrame, all_tickets: pd.DataFrame) -> dict[str, object]:
    """Q7: 馬連と wide core tier の役割重複を診断する."""
    quin_core = quin_df[quin_df["pair_structure"].isin(WIDE_CORE_STRUCTURES)]
    quin_non_core = quin_df[~quin_df["pair_structure"].isin(WIDE_CORE_STRUCTURES)]
    core_share = float(len(quin_core) / len(quin_df)) if len(quin_df) else 0.0

    wide_df = all_tickets[all_tickets["bet_type"] == "wide"].copy()
    wide_core = wide_df[wide_df.get("wide_structure", pd.Series(dtype=str)).isin(WIDE_CORE_STRUCTURES)]
    quin_core_roi = as_float(as_dict(summarize_ticket_and_race(quin_core).get("ticket_level")).get("roi"))
    wide_core_roi = as_float(as_dict(summarize_ticket_and_race(wide_core).get("ticket_level")).get("roi"))

    roi_gap = None
    if quin_core_roi is not None and wide_core_roi is not None:
        roi_gap = abs(quin_core_roi - wide_core_roi)

    return {
        "available": True,
        "quinella_core_structure_share": core_share,
        "quinella_core": summarize_ticket_and_race(quin_core),
        "quinella_non_core": summarize_ticket_and_race(quin_non_core),
        "wide_core_baseline_roi": wide_core_roi,
        "quinella_core_vs_wide_core_roi_gap": roi_gap,
        "role_separation_needed": core_share > 0.45 and roi_gap is not None and roi_gap < 0.05,
    }


def _top30_screening(funnel: dict[str, object]) -> dict[str, object]:
    if not funnel.get("available"):
        return {"available": False}
    for stage in as_list(funnel.get("overall")):
        item = as_dict(stage)
        if item.get("stage") == "top30":
            return {
                "available": True,
                "remaining_roi": item.get("remaining_roi"),
                "excluded_roi": item.get("excluded_roi"),
                "screening_effective": item.get("screening_effective"),
            }
    return {"available": False}


def analyze_quinella_score_deepdive(quin_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    col = _score_col(score_id)
    if col not in quin_df.columns:
        return {"available": False, "score_id": score_id, "reason": "missing_column"}

    finite = quin_df[pd.to_numeric(quin_df[col], errors="coerce").notna()].copy()
    if finite.empty:
        return {"available": False, "score_id": score_id, "reason": "all_nan"}

    decile_rows = _decile_rows_for_group(finite, score_col=col)
    bottom_anomaly = detect_bottom_decile_anomaly(decile_rows)
    funnel = compute_top_percentile_funnel(finite, score_col=col)

    return {
        "available": True,
        "score_id": score_id,
        "score_column": col,
        "higher_is_better": SCORE_HIGHER_IS_BETTER.get(score_id, True),
        "intentionally_sparse": score_id in INTENTIONALLY_SPARSE_SCORES,
        "priority": "primary" if score_id in QUINELLA_PRIMARY_SCORES else "secondary",
        "role": "ev_score" if score_id in {"quinella_ev_gap", "quinella_ev_ratio"} else "diagnostic_component",
        "decile_summary": {
            "by_decile": decile_rows,
            "bottom_decile_anomaly_detected": bottom_anomaly.get("anomaly_detected"),
            "bottom_decile_anomaly": bottom_anomaly,
        },
        "top30_funnel": _top30_screening(funnel),
        "pair_structure": decompose_by_pair_structure(finite),
        "rank_spread": decompose_by_rank_spread(finite),
        "model_market_grid": decompose_model_market_grid(finite),
        "top_k_per_race": analyze_top_k_per_race(finite, score_id),
        "payout_contribution": analyze_payout_contribution(finite),
        "race_aggregation": analyze_race_level_aggregation(finite),
    }


def _structure_roi(structure_block: dict[str, object], structure: str) -> float | None:
    for row in as_list(structure_block.get("by_structure")):
        item = as_dict(row)
        if item.get("pair_structure") == structure:
            return as_float(as_dict(item.get("ticket_level")).get("roi"))
    return None


def evaluate_hypothesis_judgment(
    quin_df: pd.DataFrame,
    by_score: dict[str, object],
    cross_baseline: dict[str, object],
    wide_overlap: dict[str, object],
) -> dict[str, object]:
    quin_roi = as_float(as_dict(cross_baseline.get("quinella")).get("roi"), default=0.0)
    wide_roi = as_float(as_dict(cross_baseline.get("wide")).get("roi"), default=0.0)
    exacta_roi = as_float(as_dict(cross_baseline.get("exacta")).get("roi"), default=0.0)
    quin_hit = as_float(as_dict(cross_baseline.get("quinella")).get("hit_rate"), default=0.0)
    exacta_hit = as_float(as_dict(cross_baseline.get("exacta")).get("hit_rate"), default=0.0)

    ratio_block = as_dict(by_score.get("quinella_ev_ratio"))
    gap_funnel = as_dict(as_dict(by_score.get("quinella_ev_gap")).get("top30_funnel"))
    ratio_funnel = as_dict(ratio_block.get("top30_funnel"))
    structure_block = as_dict(ratio_block.get("pair_structure"))
    top_k = as_dict(ratio_block.get("top_k_per_race"))
    payout = as_dict(ratio_block.get("payout_contribution"))

    top1_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) == 1
    )
    top3_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) == 3
    )

    trimmed = as_list(payout.get("roi_excluding_top_hits"))
    ex3 = next((as_dict(x) for x in trimmed if as_dict(x).get("exclude_top_n_hits") == 3), {})
    base_roi = as_float(as_dict(as_dict(payout.get("baseline")).get("ticket_level")).get("roi"))
    ex3_roi = as_float(as_dict(as_dict(ex3.get("ticket_level")).get("roi")))

    fav_fav_roi = _structure_roi(structure_block, "fav+fav")
    long_long_roi = _structure_roi(structure_block, "long+long")
    fav_mid_roi = _structure_roi(structure_block, "fav+mid")
    mid_mid_roi = _structure_roi(structure_block, "mid+mid")

    mismatch_effective = as_dict(as_dict(by_score.get("quinella_popularity_mismatch_score")).get("top30_funnel")).get(
        "screening_effective"
    )

    return {
        "Q1_mid_risk_mid_return": {
            "supported": quin_roi > wide_roi and quin_hit >= exacta_hit and quin_roi >= exacta_roi - 0.05,
            "note": f"quinella ROI={quin_roi:.1%}, wide={wide_roi:.1%}, exacta={exacta_roi:.1%}",
        },
        "Q2_joint_market_divergence": {
            "supported": gap_funnel.get("screening_effective") or ratio_funnel.get("screening_effective"),
            "note": "ev_gap / ev_ratio top30 funnel",
        },
        "Q3_popularity_mismatch_edge": {
            "supported": mismatch_effective is True
            or (fav_mid_roi is not None and fav_mid_roi > quin_roi)
            or (mid_mid_roi is not None and mid_mid_roi > quin_roi),
            "note": f"fav+mid={fav_mid_roi}, mid+mid={mid_mid_roi}",
        },
        "Q4_fav_fav_stable_low_ev": {
            "supported": fav_fav_roi is not None and fav_fav_roi < quin_roi + 0.03 and fav_fav_roi > 0.75,
            "note": f"fav+fav ROI={fav_fav_roi}",
        },
        "Q5_long_long_outlier": {
            "supported": long_long_roi is not None
            and (long_long_roi < quin_roi - 0.10 or (base_roi is not None and ex3_roi is not None and ex3_roi < 0.80)),
            "note": f"long+long ROI={long_long_roi}",
        },
        "Q6_top_k_improves": {
            "supported": top1_improves or top3_improves,
            "note": f"top1={top1_improves}, top3={top3_improves}",
        },
        "Q7_wide_role_overlap": {
            "supported": wide_overlap.get("role_separation_needed") is True,
            "note": (
                f"core_share={wide_overlap.get('quinella_core_structure_share')}, "
                f"roi_gap={wide_overlap.get('quinella_core_vs_wide_core_roi_gap')}"
            ),
        },
    }


def _derive_quinella_verdict(
    quin_df: pd.DataFrame,
    hypothesis_judgment: dict[str, object],
    by_score: dict[str, object],
) -> dict[str, object]:
    n_tickets = len(quin_df)
    supported = sum(1 for b in hypothesis_judgment.values() if as_dict(b).get("supported") is True)

    ratio_block = as_dict(by_score.get("quinella_ev_ratio"))
    top_k = as_dict(ratio_block.get("top_k_per_race"))
    payout = as_dict(ratio_block.get("payout_contribution"))

    top1_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) == 1
    )
    top3_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) == 3
    )

    trimmed = as_list(payout.get("roi_excluding_top_hits"))
    ex3 = next((as_dict(x) for x in trimmed if as_dict(x).get("exclude_top_n_hits") == 3), {})
    base_roi = as_float(as_dict(as_dict(payout.get("baseline")).get("ticket_level")).get("roi"))
    ex3_roi = as_float(as_dict(as_dict(ex3.get("ticket_level")).get("roi")))
    payout_stable = base_roi is not None and ex3_roi is not None and ex3_roi >= base_roi - 0.12

    label = "monitor_only"
    if n_tickets < SPARSE_SAMPLE_THRESHOLD:
        label = "hold_due_to_sparse_sample"
    if supported >= 4 and top3_improves and payout_stable:
        label = "keep_candidate"
    elif (top1_improves or top3_improves) and payout_stable:
        label = "keep_with_topk_constraint"
    elif base_roi is not None and base_roi < 0.75:
        label = "reject_as_ev_main"

    return {
        "quinella": label,
        "sparse_sample": n_tickets < SPARSE_SAMPLE_THRESHOLD,
        "n_tickets": n_tickets,
        "structural_edge_count": supported,
        "top_k_viable": top1_improves or top3_improves,
        "payout_stable_after_top3_exclusion": payout_stable,
    }


def _cross_bet_type_baseline(all_tickets: pd.DataFrame) -> dict[str, object]:
    result: dict[str, object] = {}
    for bet_type in ("quinella", "wide", "exacta", "win"):
        subset = all_tickets[all_tickets["bet_type"] == bet_type]
        result[bet_type] = _summarize_df(subset)
    return result


def build_j34_quinella_deepdive_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J34QuinellaDeepdiveArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        all_tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        all_tickets = ticket_frame
    quin_df = prepare_quinella_deepdive_frame(pool, max_races_per_window=max_races_per_window, ticket_frame=all_tickets)
    baseline = summarize_ticket_and_race(quin_df)
    cross_baseline = _cross_bet_type_baseline(all_tickets)

    by_score: dict[str, object] = {}
    for score_id in QUINELLA_ALL_SCORES:
        by_score[score_id] = analyze_quinella_score_deepdive(quin_df, score_id)

    wide_overlap = analyze_wide_overlap(quin_df, all_tickets)
    hypothesis_judgment = evaluate_hypothesis_judgment(quin_df, by_score, cross_baseline, wide_overlap)
    quinella_verdict = _derive_quinella_verdict(quin_df, hypothesis_judgment, by_score)

    return J34QuinellaDeepdiveArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_4_quinella_score_deepdive",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        hypotheses=HYPOTHESES,
        quinella_ticket_count=len(quin_df),
        quinella_race_count=as_int(as_dict(baseline.get("ticket_level")).get("n_races"), default=0),
        tickets_per_race=as_float(as_dict(baseline.get("ticket_level")).get("tickets_per_race"), default=0.0),
        cross_bet_type_baseline=cross_baseline,
        baseline=baseline,
        by_score=by_score,
        wide_overlap=wide_overlap,
        hypothesis_judgment=hypothesis_judgment,
        quinella_verdict=quinella_verdict,
        next_step_recommendation={
            "quinella_verdict": quinella_verdict.get("quinella"),
            "primary_scores": {k: quinella_verdict.get("quinella") for k in QUINELLA_PRIMARY_SCORES},
            "note": (
                "keep_candidate / keep_with_topk_constraint / monitor_only / "
                "hold_due_to_sparse_sample / reject_as_ev_main"
            ),
        },
        prohibition=[
            "D6_t6 gate 設計",
            "EV 帯閾値チューニング",
            "券種構成確定",
            "実購入ロジック変更",
            "adoption 更新",
            "freeze / shadow run / 本番投入",
        ],
    )


def save_j34_quinella_deepdive_artifact(artifact: J34QuinellaDeepdiveArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_j34_quinella_deepdive_markdown(artifact: J34QuinellaDeepdiveArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.4: quinella score deepdive",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- quinella_tickets: {artifact.get('quinella_ticket_count')}",
        f"- quinella_races: {artifact.get('quinella_race_count')}",
        f"- tickets_per_race: {artifact.get('tickets_per_race'):.1f}",
        "",
        "## 1. 仮説",
        "",
    ]
    for hid, text in HYPOTHESES.items():
        lines.append(f"- **{hid}**: {text}")

    cross = as_dict(artifact.get("cross_bet_type_baseline"))
    lines.extend(["", "## 2. 券種横断 baseline (ticket ROI)", ""])
    for bet_type in ("quinella", "wide", "exacta", "win"):
        item = as_dict(cross.get(bet_type))
        lines.append(f"- {bet_type}: ROI {_pct(item.get('roi'))} (n={item.get('n_bets')})")

    lines.extend(["", "## 3. 仮説判定", ""])
    for hid, block in as_dict(artifact.get("hypothesis_judgment")).items():
        item = as_dict(block)
        lines.append(f"- **{hid}**: supported=`{item.get('supported')}` — {item.get('note')}")

    verdict = as_dict(artifact.get("quinella_verdict"))
    lines.extend(
        [
            "",
            "## 4. quinella verdict (診断ラベル)",
            "",
            f"- **quinella**: `{verdict.get('quinella')}`",
            f"- sparse_sample: `{verdict.get('sparse_sample')}` (n={verdict.get('n_tickets')})",
            f"- top_k_viable: `{verdict.get('top_k_viable')}`",
            f"- payout_stable_after_top3_exclusion: `{verdict.get('payout_stable_after_top3_exclusion')}`",
            "",
            "## 5. baseline",
            "",
        ]
    )
    base = as_dict(artifact.get("baseline"))
    ticket = as_dict(base.get("ticket_level"))
    race = as_dict(base.get("race_level"))
    lines.append(
        f"- ticket ROI: {_pct(ticket.get('roi'))} (n={ticket.get('n_bets')}) · "
        f"race_mean_profit_rate: {_pct(race.get('race_mean_profit_rate'))} · "
        f"race_mean_recovery_rate: {_pct(race.get('race_mean_recovery_rate'))}"
    )

    overlap = as_dict(artifact.get("wide_overlap"))
    lines.extend(
        [
            "",
            "## 6. wide core overlap (Q7)",
            "",
            f"- quinella core structure share: {_pct(overlap.get('quinella_core_structure_share'))}",
            f"- wide core ROI: {_pct(overlap.get('wide_core_baseline_roi'))}",
            f"- role_separation_needed: `{overlap.get('role_separation_needed')}`",
            "",
            "## 7. primary score 深掘り",
            "",
        ]
    )

    by_score = as_dict(artifact.get("by_score"))
    for score_id in QUINELLA_PRIMARY_SCORES:
        block = as_dict(by_score.get(score_id))
        if not block.get("available"):
            continue
        lines.append(f"### {score_id}")
        lines.append("")
        top_k = as_dict(block.get("top_k_per_race"))
        base_t = as_dict(as_dict(top_k.get("baseline")).get("ticket_level"))
        lines.append(f"- baseline ticket ROI: {_pct(base_t.get('roi'))}")
        lines.append("- top-k per race (virtual):")
        for row in as_list(top_k.get("by_top_k")):
            item = as_dict(row)
            t = as_dict(item.get("ticket_level"))
            mark = "↑" if item.get("improves_vs_baseline") else "—"
            lines.append(f"  - top{item.get('top_k')}: ROI {_pct(t.get('roi'))} (n={t.get('n_bets')}) {mark}")
        structure = as_dict(block.get("pair_structure"))
        lines.append("- pair structure:")
        for row in as_list(structure.get("by_structure")):
            item = as_dict(row)
            t = as_dict(item.get("ticket_level"))
            lines.append(f"  - {item.get('pair_structure')}: ROI {_pct(t.get('roi'))} (n={t.get('n_bets')})")
        payout = as_dict(block.get("payout_contribution"))
        lines.append("- payout sensitivity:")
        for row in as_list(payout.get("roi_excluding_top_hits")):
            item = as_dict(row)
            if not item.get("available", True):
                continue
            t = as_dict(item.get("ticket_level"))
            lines.append(
                f"  - top {item.get('exclude_top_n_hits')} excluded: ROI {_pct(t.get('roi'))} (n={t.get('n_bets')})"
            )
        lines.append("")

    lines.extend(["", "## 8. 禁止 (継続)", ""])
    lines.extend([f"- {item}" for item in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
