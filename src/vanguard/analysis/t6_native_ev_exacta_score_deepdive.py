"""Phase J3.3: 馬単 native EV score 深掘り診断 (ordered EV / formation / reverse gap)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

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

APPROACH = "t6_native_ev_exacta_score_deepdive"
APPROACH_VERSION = "t6_native_ev_exacta_score_deepdive_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_exacta_score_deepdive_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_exacta_score_deepdive_20260603.md")

EXACTA_PRIMARY_SCORES: tuple[str, ...] = (
    "exacta_ordered_ev_gap",
    "exacta_ordered_ev_ratio",
    "exacta_formation_score",
    "exacta_reverse_penalty",
)
EXACTA_SECONDARY_SCORES: tuple[str, ...] = (
    "exacta_first_prob",
    "exacta_second_prob",
    "exacta_ordered_joint_prob",
    "exacta_market_pair_prob",
    "exacta_favorite_head_score",
    "exacta_upset_head_score",
)
EXACTA_ALL_SCORES: tuple[str, ...] = EXACTA_PRIMARY_SCORES + EXACTA_SECONDARY_SCORES

TOP_K_PER_RACE: tuple[int, ...] = (1, 3, 5, 10)
PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 3, 5, 10)

HYPOTHESES: dict[str, str] = {
    "E1": "馬単は unordered pair / product score では復活しない",
    "E2": "1着側の人気・モデル順位・市場順位が ROI を強く左右する",
    "E3": "2着側は「強い馬」より「相手として残る馬」の条件が重要",
    "E4": "A→B と B→A の reverse gap に EV 情報がある",
    "E5": "favorite head / upset head で別 regime が存在する",
    "E6": "formation 制約を入れると top-k per race の ROI が改善する",
}

POPULARITY_BANDS: tuple[tuple[str, float, float], ...] = (
    ("fav", 1.0, 3.0),
    ("mid", 4.0, 6.0),
    ("long", 7.0, 18.0),
)


class J33ExactaDeepdiveArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    hypotheses: dict[str, str]
    exacta_ticket_count: int
    exacta_race_count: int
    tickets_per_race: float
    baseline: dict[str, object]
    by_score: dict[str, object]
    hypothesis_judgment: dict[str, object]
    exacta_verdict: dict[str, object]
    next_step_recommendation: dict[str, object]
    prohibition: list[str]


def _score_col(score_id: str) -> str:
    return f"score_{score_id}"


def _popularity_band(pop: float) -> str:
    if pop <= 3:
        return "fav"
    if pop <= 6:
        return "mid"
    return "long"


def _formation_pattern(head_pop: float, tail_pop: float) -> str:
    return f"{_popularity_band(head_pop)}_to_{_popularity_band(tail_pop)}"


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
        n_tickets=("profit", "count"),
    )
    by_race["profit_rate"] = by_race["profit"] / by_race["bet_amount"].replace(0, pd.NA)
    by_race["recovery_rate"] = 1.0 + by_race["profit_rate"]
    valid_profit_rate = by_race["profit_rate"].dropna()
    valid_recovery = by_race["recovery_rate"].dropna()
    return {
        "available": True,
        "n_races": len(by_race),
        "race_mean_profit_rate": float(valid_profit_rate.mean()) if not valid_profit_rate.empty else None,
        "race_mean_recovery_rate": float(valid_recovery.mean()) if not valid_recovery.empty else None,
        "positive_race_share": float((by_race["profit"] > 0).mean()) if len(by_race) else None,
    }


def summarize_ticket_and_race(df: pd.DataFrame) -> dict[str, object]:
    return {
        "available": True,
        "ticket_level": _summarize_df(df),
        "race_level": _race_level_metrics(df),
    }


def prepare_exacta_deepdive_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """馬単 ticket + ordered pair 観測列付き DataFrame を返す."""
    all_tickets = (
        ticket_frame
        if ticket_frame is not None
        else collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    )
    if all_tickets.empty:
        return pd.DataFrame()
    exacta = all_tickets[all_tickets["bet_type"] == "exacta"].copy()
    if exacta.empty:
        return exacta

    exacta["race_id"] = exacta["race_id"].astype(str)
    head_pop = pd.to_numeric(exacta.get("head_popularity"), errors="coerce")
    tail_pop = pd.to_numeric(exacta.get("tail_popularity"), errors="coerce")
    exacta["head_popularity_band"] = head_pop.map(lambda v: _popularity_band(float(v)) if pd.notna(v) else "unknown")
    exacta["tail_popularity_band"] = tail_pop.map(lambda v: _popularity_band(float(v)) if pd.notna(v) else "unknown")
    exacta["formation_pattern"] = [
        _formation_pattern(float(h), float(t)) if pd.notna(h) and pd.notna(t) else "unknown"
        for h, t in zip(head_pop, tail_pop, strict=True)
    ]

    race_counts = exacta.groupby("race_id", observed=True).size()
    race_counts.name = "race_candidate_count"
    exacta = exacta.merge(race_counts, left_on="race_id", right_index=True, how="left")
    return exacta


def decompose_by_head_popularity(exacta_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for band, grp in exacta_df.groupby("head_popularity_band", observed=True):
        rows.append({"head_popularity_band": str(band), **summarize_ticket_and_race(grp)})
    return {"available": True, "by_head_band": rows}


def decompose_by_tail_popularity(exacta_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for band, grp in exacta_df.groupby("tail_popularity_band", observed=True):
        rows.append({"tail_popularity_band": str(band), **summarize_ticket_and_race(grp)})
    return {"available": True, "by_tail_band": rows}


def decompose_by_formation(exacta_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for pattern, grp in exacta_df.groupby("formation_pattern", observed=True):
        rows.append({"formation_pattern": str(pattern), **summarize_ticket_and_race(grp)})
    rows.sort(key=lambda r: as_float(as_dict(r.get("ticket_level")).get("roi"), default=0.0), reverse=True)
    return {"available": True, "by_formation": rows}


def analyze_reverse_comparison(exacta_df: pd.DataFrame) -> dict[str, object]:
    col = _score_col("exacta_reverse_penalty")
    if col not in exacta_df.columns:
        return {"available": False, "reason": "missing_reverse_penalty"}
    penalty = pd.to_numeric(exacta_df[col], errors="coerce")
    work = exacta_df.loc[penalty.notna()].copy()
    if work.empty:
        return {"available": False, "reason": "all_nan"}
    work["_penalty"] = penalty.loc[work.index]
    median = float(work["_penalty"].median())
    high = work[work["_penalty"] >= median]
    low = work[work["_penalty"] < median]
    return {
        "available": True,
        "median_reverse_penalty": median,
        "high_penalty": summarize_ticket_and_race(high),
        "low_penalty": summarize_ticket_and_race(low),
        "high_minus_low_roi": (
            as_float(as_dict(summarize_ticket_and_race(high).get("ticket_level")).get("roi"), default=0.0)
            - as_float(as_dict(summarize_ticket_and_race(low).get("ticket_level")).get("roi"), default=0.0)
        ),
    }


def analyze_regime_scores(exacta_df: pd.DataFrame) -> dict[str, object]:
    fav_col = _score_col("exacta_favorite_head_score")
    upset_col = _score_col("exacta_upset_head_score")
    if fav_col in exacta_df.columns:
        fav = exacta_df[pd.to_numeric(exacta_df[fav_col], errors="coerce").notna()]
    else:
        fav = pd.DataFrame()
    if upset_col in exacta_df.columns:
        upset = exacta_df[pd.to_numeric(exacta_df[upset_col], errors="coerce").notna()]
    else:
        upset = pd.DataFrame()
    return {
        "available": True,
        "favorite_head_regime": summarize_ticket_and_race(fav),
        "upset_head_regime": summarize_ticket_and_race(upset),
    }


def select_top_k_per_race(exacta_df: pd.DataFrame, score_id: str, k: int) -> pd.DataFrame:
    col = _score_col(score_id)
    if col not in exacta_df.columns or exacta_df.empty:
        return pd.DataFrame()
    higher = SCORE_HIGHER_IS_BETTER.get(score_id, True)
    scores = pd.to_numeric(exacta_df[col], errors="coerce")
    work = exacta_df.loc[scores.notna()].copy()
    if work.empty:
        return pd.DataFrame()
    work["_score"] = scores.loc[work.index]
    chunks: list[pd.DataFrame] = []
    for _, grp in work.groupby("race_id", observed=True):
        ordered = grp.sort_values("_score", ascending=not higher)
        chunks.append(ordered.head(k))
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()


def analyze_top_k_per_race(exacta_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    baseline = summarize_ticket_and_race(exacta_df)
    baseline_roi = as_float(as_dict(baseline.get("ticket_level")).get("roi"))
    rows: list[dict[str, object]] = []
    for k in TOP_K_PER_RACE:
        subset = select_top_k_per_race(exacta_df, score_id, k)
        summary = summarize_ticket_and_race(subset)
        subset_roi = as_float(as_dict(summary.get("ticket_level")).get("roi"))
        rows.append(
            {
                "top_k": k,
                "label": f"exacta_top{k}_per_race",
                "improves_vs_baseline": (
                    subset_roi is not None and baseline_roi is not None and subset_roi > baseline_roi + 0.03
                ),
                **summary,
            }
        )
    return {"available": True, "score_id": score_id, "baseline": baseline, "by_top_k": rows}


def analyze_payout_contribution(exacta_df: pd.DataFrame) -> dict[str, object]:
    if exacta_df.empty or "payout" not in exacta_df.columns:
        return {"available": False, "reason": "empty"}
    base = summarize_ticket_and_race(exacta_df)
    hits = exacta_df[exacta_df["is_hit"] == 1].copy().sort_values("payout", ascending=False)
    trimmed: list[dict[str, object]] = []
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            trimmed.append({"exclude_top_n_hits": n, "available": False, "reason": "insufficient_hits"})
            continue
        exclude_ids = hits.head(n).index
        remaining = exacta_df.drop(index=exclude_ids, errors="ignore")
        trimmed.append({"exclude_top_n_hits": n, **summarize_ticket_and_race(remaining)})
    top_hit_share = None
    total_profit = float(exacta_df["profit"].sum())
    if not hits.empty and total_profit != 0:
        top_hit_share = float(hits.head(3)["profit"].sum() / total_profit)
    return {
        "available": True,
        "baseline": base,
        "roi_excluding_top_hits": trimmed,
        "top3_hit_profit_share": top_hit_share,
    }


def analyze_race_level_aggregation(exacta_df: pd.DataFrame) -> dict[str, object]:
    if exacta_df.empty:
        return {"available": False, "reason": "empty"}
    by_race = exacta_df.groupby("race_id", observed=True).agg(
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
        "top10_race_profit_share": top10_share if total_profit != 0 else None,
        "race_mean_profit_rate": float(by_race["profit_rate"].mean()),
        "race_mean_recovery_rate": float(by_race["recovery_rate"].mean()),
    }


def analyze_unordered_vs_ordered(exacta_df: pd.DataFrame) -> dict[str, object]:
    """E1: ordered EV ratio vs product-style joint prob score."""
    ordered_col = _score_col("exacta_ordered_ev_ratio")
    product_col = _score_col("exacta_ordered_joint_prob")
    if ordered_col not in exacta_df.columns or product_col not in exacta_df.columns:
        return {"available": False, "reason": "missing_columns"}
    ordered_funnel = compute_top_percentile_funnel(exacta_df, score_col=ordered_col)
    product_funnel = compute_top_percentile_funnel(exacta_df, score_col=product_col)
    ordered_top30 = _top30_screening(ordered_funnel)
    product_top30 = _top30_screening(product_funnel)
    return {
        "available": True,
        "ordered_ev_ratio_top30": ordered_top30,
        "joint_prob_top30": product_top30,
        "ordered_screening_effective": ordered_top30.get("screening_effective"),
        "product_screening_effective": product_top30.get("screening_effective"),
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


def analyze_exacta_score_deepdive(exacta_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    col = _score_col(score_id)
    if col not in exacta_df.columns:
        return {"available": False, "score_id": score_id, "reason": "missing_column"}

    finite = exacta_df[pd.to_numeric(exacta_df[col], errors="coerce").notna()].copy()
    if finite.empty:
        return {"available": False, "score_id": score_id, "reason": "all_nan"}

    decile_rows = _decile_rows_for_group(finite, score_col=col)
    bottom_anomaly = detect_bottom_decile_anomaly(decile_rows)
    funnel = compute_top_percentile_funnel(finite, score_col=col)
    top30 = _top30_screening(funnel)

    block: dict[str, object] = {
        "available": True,
        "score_id": score_id,
        "score_column": col,
        "higher_is_better": SCORE_HIGHER_IS_BETTER.get(score_id, True),
        "intentionally_sparse": score_id in INTENTIONALLY_SPARSE_SCORES,
        "priority": "primary" if score_id in EXACTA_PRIMARY_SCORES else "secondary",
        "role": "ev_score" if score_id in EXACTA_PRIMARY_SCORES else "diagnostic_component",
        "decile_summary": {
            "by_decile": decile_rows,
            "bottom_decile_anomaly_detected": bottom_anomaly.get("anomaly_detected"),
            "bottom_decile_anomaly": bottom_anomaly,
        },
        "top30_funnel": top30,
        "head_popularity": decompose_by_head_popularity(finite),
        "tail_popularity": decompose_by_tail_popularity(finite),
        "formation": decompose_by_formation(finite),
        "top_k_per_race": analyze_top_k_per_race(finite, score_id),
        "payout_contribution": analyze_payout_contribution(finite),
        "race_aggregation": analyze_race_level_aggregation(finite),
    }
    if score_id == "exacta_reverse_penalty":
        block["reverse_comparison"] = analyze_reverse_comparison(finite)
    if score_id in EXACTA_PRIMARY_SCORES:
        block["unordered_vs_ordered"] = analyze_unordered_vs_ordered(finite)
    if score_id in {"exacta_favorite_head_score", "exacta_upset_head_score", "exacta_formation_score"}:
        block["regime_scores"] = analyze_regime_scores(finite)
    return block


def _best_formation_roi(formation_block: dict[str, object]) -> tuple[str | None, float | None]:
    best_pattern: str | None = None
    best_roi: float | None = None
    for row in as_list(formation_block.get("by_formation")):
        item = as_dict(row)
        roi = as_float(as_dict(item.get("ticket_level")).get("roi"))
        n_bets = as_int(as_dict(item.get("ticket_level")).get("n_bets"), default=0)
        if roi is None or n_bets < 30:
            continue
        if best_roi is None or roi > best_roi:
            best_roi = roi
            best_pattern = str(item.get("formation_pattern"))
    return best_pattern, best_roi


def evaluate_hypothesis_judgment(by_score: dict[str, object], exacta_df: pd.DataFrame) -> dict[str, object]:
    baseline_roi = as_float(as_dict(summarize_ticket_and_race(exacta_df).get("ticket_level")).get("roi"), default=0.0)

    ratio_block = as_dict(by_score.get("exacta_ordered_ev_ratio"))
    formation_block = as_dict(ratio_block.get("formation"))
    head_block = as_dict(ratio_block.get("head_popularity"))
    tail_block = as_dict(ratio_block.get("tail_popularity"))
    reverse_block = as_dict(as_dict(by_score.get("exacta_reverse_penalty")).get("reverse_comparison"))
    regime_block = as_dict(as_dict(by_score.get("exacta_formation_score")).get("regime_scores"))
    unordered = as_dict(ratio_block.get("unordered_vs_ordered"))
    top_k = as_dict(ratio_block.get("top_k_per_race"))

    head_rois = {
        str(as_dict(r).get("head_popularity_band")): as_float(as_dict(as_dict(r).get("ticket_level")).get("roi"))
        for r in as_list(head_block.get("by_head_band"))
    }
    tail_rois = {
        str(as_dict(r).get("tail_popularity_band")): as_float(as_dict(as_dict(r).get("ticket_level")).get("roi"))
        for r in as_list(tail_block.get("by_tail_band"))
    }
    best_pattern, best_pattern_roi = _best_formation_roi(formation_block)

    top3_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) in {3, 5}
    )

    fav_regime = as_dict(regime_block.get("favorite_head_regime"))
    upset_regime = as_dict(regime_block.get("upset_head_regime"))
    fav_roi = as_float(as_dict(fav_regime.get("ticket_level")).get("roi"))
    upset_roi = as_float(as_dict(upset_regime.get("ticket_level")).get("roi"))

    return {
        "E1_unordered_pair_fails": {
            "supported": not unordered.get("product_screening_effective")
            and not unordered.get("ordered_screening_effective"),
            "note": "ordered vs joint_prob top30 screening",
        },
        "E2_head_popularity_drives_roi": {
            "supported": len({v for v in head_rois.values() if v is not None}) >= 2
            and max(v for v in head_rois.values() if v is not None)
            - min(v for v in head_rois.values() if v is not None)
            > 0.05,
            "note": f"head band ROIs={head_rois}",
        },
        "E3_tail_partner_conditions": {
            "supported": len({v for v in tail_rois.values() if v is not None}) >= 2
            and max(v for v in tail_rois.values() if v is not None)
            - min(v for v in tail_rois.values() if v is not None)
            > 0.05,
            "note": f"tail band ROIs={tail_rois}",
        },
        "E4_reverse_gap_signal": {
            "supported": as_float(reverse_block.get("high_minus_low_roi"), default=0.0) > 0.05,
            "note": f"high-low reverse penalty ROI diff={reverse_block.get('high_minus_low_roi')}",
        },
        "E5_regime_split": {
            "supported": fav_roi is not None and upset_roi is not None and abs(fav_roi - upset_roi) > 0.10,
            "note": f"fav_head ROI={fav_roi}, upset_head ROI={upset_roi}",
        },
        "E6_formation_topk_improves": {
            "supported": top3_improves or (best_pattern_roi is not None and best_pattern_roi > baseline_roi + 0.05),
            "note": f"top3_improves={top3_improves}, best_formation={best_pattern} ROI={best_pattern_roi}",
        },
    }


def _derive_exacta_verdict(hypothesis_judgment: dict[str, object], by_score: dict[str, object]) -> dict[str, object]:
    supported_count = sum(1 for block in hypothesis_judgment.values() if as_dict(block).get("supported") is True)
    ratio_top_k = as_dict(as_dict(by_score.get("exacta_ordered_ev_ratio")).get("top_k_per_race"))
    top3_improves = any(
        as_dict(r).get("improves_vs_baseline") is True
        for r in as_list(ratio_top_k.get("by_top_k"))
        if as_int(as_dict(r).get("top_k")) == 3
    )
    payout = as_dict(as_dict(by_score.get("exacta_ordered_ev_ratio")).get("payout_contribution"))
    trimmed = as_list(payout.get("roi_excluding_top_hits"))
    ex3 = next((as_dict(x) for x in trimmed if as_dict(x).get("exclude_top_n_hits") == 3), {})
    base_ticket = as_dict(as_dict(payout.get("baseline")).get("ticket_level"))
    base_roi = as_float(base_ticket.get("roi"))
    ex3_roi = as_float(as_dict(as_dict(ex3.get("ticket_level")).get("roi")))

    if supported_count >= 3 and top3_improves:
        label = "redesign_candidate"
    elif supported_count >= 2:
        label = "hold_with_constraints"
    elif base_roi is not None and ex3_roi is not None and base_roi > 1.0 and ex3_roi < 0.85:
        label = "reject_outlier_driven"
    else:
        label = "hold_or_demote"

    return {
        "exacta": label,
        "structural_edge_found": supported_count >= 2,
        "top_k_per_race_viable": top3_improves,
        "payout_outlier_sensitive": base_roi is not None and ex3_roi is not None and base_roi - ex3_roi > 0.15,
    }


def build_j33_exacta_deepdive_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J33ExactaDeepdiveArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        all_tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        all_tickets = ticket_frame
    exacta_df = prepare_exacta_deepdive_frame(pool, max_races_per_window=max_races_per_window, ticket_frame=all_tickets)
    baseline = summarize_ticket_and_race(exacta_df)

    by_score: dict[str, object] = {}
    for score_id in EXACTA_ALL_SCORES:
        by_score[score_id] = analyze_exacta_score_deepdive(exacta_df, score_id)

    hypothesis_judgment = evaluate_hypothesis_judgment(by_score, exacta_df)
    exacta_verdict = _derive_exacta_verdict(hypothesis_judgment, by_score)

    return J33ExactaDeepdiveArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_3_exacta_score_deepdive",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        hypotheses=HYPOTHESES,
        exacta_ticket_count=len(exacta_df),
        exacta_race_count=as_int(as_dict(baseline.get("ticket_level")).get("n_races"), default=0),
        tickets_per_race=as_float(as_dict(baseline.get("ticket_level")).get("tickets_per_race"), default=0.0),
        baseline=baseline,
        by_score=by_score,
        hypothesis_judgment=hypothesis_judgment,
        exacta_verdict=exacta_verdict,
        next_step_recommendation={
            "exacta_verdict": exacta_verdict.get("exacta"),
            "primary_scores": {k: exacta_verdict.get("exacta") for k in EXACTA_PRIMARY_SCORES},
            "note": "redesign_candidate / hold_with_constraints / hold_or_demote / reject_outlier_driven",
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


def save_j33_exacta_deepdive_artifact(artifact: J33ExactaDeepdiveArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_j33_exacta_deepdive_markdown(artifact: J33ExactaDeepdiveArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.3: exacta score deepdive",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- exacta_tickets: {artifact.get('exacta_ticket_count')}",
        f"- exacta_races: {artifact.get('exacta_race_count')}",
        f"- tickets_per_race: {artifact.get('tickets_per_race'):.1f}",
        "",
        "## 1. 仮説",
        "",
    ]
    for hid, text in HYPOTHESES.items():
        lines.append(f"- **{hid}**: {text}")

    lines.extend(["", "## 2. 仮説判定", ""])
    for hid, block in as_dict(artifact.get("hypothesis_judgment")).items():
        item = as_dict(block)
        lines.append(f"- **{hid}**: supported=`{item.get('supported')}` — {item.get('note')}")

    verdict = as_dict(artifact.get("exacta_verdict"))
    lines.extend(
        [
            "",
            "## 3. exacta verdict (診断ラベル)",
            "",
            f"- **exacta**: `{verdict.get('exacta')}`",
            f"- structural_edge_found: `{verdict.get('structural_edge_found')}`",
            f"- top_k_per_race_viable: `{verdict.get('top_k_per_race_viable')}`",
            f"- payout_outlier_sensitive: `{verdict.get('payout_outlier_sensitive')}`",
            "",
            "## 4. baseline",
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

    lines.extend(["", "## 5. primary score 深掘り", ""])
    by_score = as_dict(artifact.get("by_score"))
    for score_id in EXACTA_PRIMARY_SCORES:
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
        formation = as_dict(block.get("formation"))
        lines.append("- top formations:")
        for row in as_list(formation.get("by_formation"))[:5]:
            item = as_dict(row)
            t = as_dict(item.get("ticket_level"))
            lines.append(f"  - {item.get('formation_pattern')}: ROI {_pct(t.get('roi'))} (n={t.get('n_bets')})")
        payout = as_dict(block.get("payout_contribution"))
        lines.append("- payout sensitivity (exclude top hits):")
        for row in as_list(payout.get("roi_excluding_top_hits")):
            item = as_dict(row)
            if not item.get("available", True):
                continue
            t = as_dict(item.get("ticket_level"))
            lines.append(
                f"  - top {item.get('exclude_top_n_hits')} excluded: ROI {_pct(t.get('roi'))} (n={t.get('n_bets')})"
            )
        lines.append("")

    lines.extend(["", "## 6. 禁止 (継続)", ""])
    lines.extend([f"- {item}" for item in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
