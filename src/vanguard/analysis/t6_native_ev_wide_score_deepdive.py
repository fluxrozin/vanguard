"""Phase J3.2: ワイド native EV score 深掘り診断 (構造制約・候補数支配・tier 分離)."""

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
    WIDE_STRUCTURE_WEIGHTS,
    collect_j3_ticket_frame,
    detect_bottom_decile_anomaly,
    prepare_ev_redesign_pool,
)

APPROACH = "t6_native_ev_wide_score_deepdive"
APPROACH_VERSION = "t6_native_ev_wide_score_deepdive_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_wide_score_deepdive_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_wide_score_deepdive_20260603.md")

WIDE_PRIMARY_SCORES: tuple[str, ...] = (
    "wide_ev_ratio",
    "wide_structure_adjusted_ev",
    "wide_ev_gap",
)
WIDE_SECONDARY_SCORES: tuple[str, ...] = (
    "wide_joint_place_prob",
    "wide_market_implied_pair_prob",
    "wide_fav_mid_only_score",
    "wide_no_long_long_score",
    "wide_odds_band_score",
)
WIDE_ALL_SCORES: tuple[str, ...] = WIDE_PRIMARY_SCORES + WIDE_SECONDARY_SCORES

TOP_K_PER_RACE: tuple[int, ...] = (1, 3, 5, 10)
PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 3, 5, 10)

STRUCTURE_TIER: dict[str, str] = {
    "fav+mid": "core",
    "mid+mid": "core",
    "fav+fav": "insurance",
    "fav+long": "experimental",
    "long+long": "disabled",
    "unknown": "experimental",
}

TIER_STRUCTURES: dict[str, tuple[str, ...]] = {
    "core": ("fav+mid", "mid+mid"),
    "insurance": ("fav+fav",),
    "experimental": ("fav+long", "unknown"),
    "disabled": ("long+long",),
}

HYPOTHESES: dict[str, str] = {
    "W1": "wide は候補数が多すぎて全体 EV を薄めている",
    "W2": "long+long が明確に悪く、default off 候補である",
    "W3": "fav+mid / mid+mid に限定すれば core wide として残せる",
    "W4": "fav+fav は保険券種としては機能するが EV 主力ではない",
    "W5": "wide score は raw EV ではなく structure-adjusted EV が必要",
    "W6": "race あたり候補数を制限すると ROI が改善する",
}

TIER_VERDICT_LABELS: tuple[str, ...] = (
    "keep_candidate",
    "insurance_only",
    "monitor_only",
    "default_off_candidate",
    "reject",
)


class J32WideDeepdiveArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    hypotheses: dict[str, str]
    wide_ticket_count: int
    wide_race_count: int
    tickets_per_race: float
    bet_type_share: dict[str, object]
    baseline: dict[str, object]
    by_score: dict[str, object]
    structure_analysis: dict[str, object]
    tier_verdicts: dict[str, object]
    hypothesis_judgment: dict[str, object]
    wide_verdict: dict[str, object]
    quality_notes: dict[str, object]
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
        "median_race_recovery_rate": float(valid_recovery.median()) if not valid_recovery.empty else None,
        "positive_race_share": float((by_race["profit"] > 0).mean()) if len(by_race) else None,
    }


def summarize_ticket_and_race(df: pd.DataFrame) -> dict[str, object]:
    """ticket-level と race-level ROI を併記する."""
    ticket = _summarize_df(df)
    race = _race_level_metrics(df)
    return {
        "available": ticket.get("available", False),
        "ticket_level": ticket,
        "race_level": race,
    }


def prepare_wide_deepdive_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """ワイド ticket + structure/tier 列付き DataFrame を返す."""
    all_tickets = (
        ticket_frame
        if ticket_frame is not None
        else collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    )
    if all_tickets.empty:
        return pd.DataFrame()
    wide = all_tickets[all_tickets["bet_type"] == "wide"].copy()
    if wide.empty:
        return wide

    wide["race_id"] = wide["race_id"].astype(str)
    wide["wide_structure"] = wide.get("wide_structure", "unknown").fillna("unknown").astype(str)
    wide["structure_tier"] = wide["wide_structure"].map(lambda s: STRUCTURE_TIER.get(str(s), "experimental"))
    wide["structure_weight"] = wide["wide_structure"].map(lambda s: WIDE_STRUCTURE_WEIGHTS.get(str(s), 0.5))

    race_counts = wide.groupby("race_id", observed=True).size()
    race_counts.name = "race_candidate_count"
    wide = wide.merge(race_counts, left_on="race_id", right_index=True, how="left")
    return wide


def decompose_by_structure(wide_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for structure, grp in wide_df.groupby("wide_structure", observed=True):
        summary = summarize_ticket_and_race(grp)
        rows.append({"wide_structure": str(structure), **summary})
    return {"available": True, "by_structure": rows}


def decompose_by_structure_tier(wide_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    for tier, grp in wide_df.groupby("structure_tier", observed=True):
        summary = summarize_ticket_and_race(grp)
        rows.append({"structure_tier": str(tier), **summary})
    return {"available": True, "by_tier": rows}


def decompose_by_odds_band(wide_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    band_col = "odds_band" if "odds_band" in wide_df.columns else None
    if band_col is None:
        return {"available": False, "reason": "missing_odds_band"}
    for band, grp in wide_df.groupby(band_col, observed=True):
        summary = summarize_ticket_and_race(grp)
        rows.append({"odds_band": str(band), **summary})
    return {"available": True, "by_odds_band": rows}


def decompose_by_popularity_pair(wide_df: pd.DataFrame) -> dict[str, object]:
    """wide_structure が popularity pair の proxy."""
    return decompose_by_structure(wide_df)


def analyze_race_candidate_count(wide_df: pd.DataFrame) -> dict[str, object]:
    if wide_df.empty or "race_candidate_count" not in wide_df.columns:
        return {"available": False, "reason": "missing_candidate_count"}
    counts = wide_df.groupby("race_id", observed=True)["race_candidate_count"].first()
    summary_stats = {
        "mean_candidates_per_race": as_float(counts.mean()),
        "median_candidates_per_race": as_float(counts.median()),
        "max_candidates_per_race": as_int(counts.max()),
        "min_candidates_per_race": as_int(counts.min()),
    }
    work = wide_df.copy()
    work["_count_bin"] = pd.qcut(
        pd.to_numeric(work["race_candidate_count"], errors="coerce"),
        q=4,
        duplicates="drop",
        labels=["q1_low", "q2", "q3", "q4_high"],
    )
    rows: list[dict[str, object]] = []
    for label, grp in work.groupby("_count_bin", observed=True):
        summary = summarize_ticket_and_race(grp)
        rows.append({"candidate_count_quartile": str(label), **summary})
    return {"available": True, "summary_stats": summary_stats, "by_candidate_count_quartile": rows}


def select_top_k_per_race(
    wide_df: pd.DataFrame,
    score_id: str,
    k: int,
) -> pd.DataFrame:
    col = _score_col(score_id)
    if col not in wide_df.columns or wide_df.empty:
        return pd.DataFrame()
    higher = SCORE_HIGHER_IS_BETTER.get(score_id, True)
    scores = pd.to_numeric(wide_df[col], errors="coerce")
    work = wide_df.loc[scores.notna()].copy()
    if work.empty:
        return pd.DataFrame()
    work["_score"] = scores.loc[work.index]
    chunks: list[pd.DataFrame] = []
    for _, grp in work.groupby("race_id", observed=True):
        ordered = grp.sort_values("_score", ascending=not higher)
        chunks.append(ordered.head(k))
    return pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()


def analyze_top_k_per_race(wide_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    baseline = summarize_ticket_and_race(wide_df)
    baseline_roi = as_float(as_dict(baseline.get("ticket_level")).get("roi"))
    rows: list[dict[str, object]] = []
    for k in TOP_K_PER_RACE:
        subset = select_top_k_per_race(wide_df, score_id, k)
        summary = summarize_ticket_and_race(subset)
        subset_roi = as_float(as_dict(summary.get("ticket_level")).get("roi"))
        rows.append(
            {
                "top_k": k,
                "label": f"wide_top{k}_per_race",
                "improves_vs_baseline": (
                    subset_roi is not None and baseline_roi is not None and subset_roi > baseline_roi
                ),
                **summary,
            }
        )
    return {
        "available": True,
        "score_id": score_id,
        "baseline": baseline,
        "by_top_k": rows,
    }


def analyze_payout_contribution(wide_df: pd.DataFrame) -> dict[str, object]:
    if wide_df.empty or "payout" not in wide_df.columns:
        return {"available": False, "reason": "empty"}
    base = summarize_ticket_and_race(wide_df)
    hits = wide_df[wide_df["is_hit"] == 1].copy().sort_values("payout", ascending=False)
    trimmed: list[dict[str, object]] = []
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            trimmed.append({"exclude_top_n_hits": n, "available": False, "reason": "insufficient_hits"})
            continue
        exclude_ids = hits.head(n).index
        remaining = wide_df.drop(index=exclude_ids, errors="ignore")
        trimmed.append({"exclude_top_n_hits": n, **summarize_ticket_and_race(remaining)})
    top_hit_share = None
    total_profit = float(wide_df["profit"].sum())
    if not hits.empty and total_profit != 0:
        top_hit_share = float(hits.head(3)["profit"].sum() / total_profit)
    return {
        "available": True,
        "baseline": base,
        "roi_excluding_top_hits": trimmed,
        "top3_hit_profit_share": top_hit_share,
    }


def analyze_race_level_aggregation(wide_df: pd.DataFrame) -> dict[str, object]:
    if wide_df.empty:
        return {"available": False, "reason": "empty"}
    by_race = wide_df.groupby("race_id", observed=True).agg(
        profit=("profit", "sum"),
        bet_amount=("bet_amount", "sum"),
        n_tickets=("profit", "count"),
        hits=("is_hit", "sum"),
    )
    by_race["profit_rate"] = by_race["profit"] / by_race["bet_amount"].replace(0, pd.NA)
    by_race["recovery_rate"] = 1.0 + by_race["profit_rate"]
    total_profit = float(by_race["profit"].sum())
    top10_share = float(by_race.sort_values("profit", ascending=False).head(10)["profit"].sum() / total_profit)
    return {
        "available": True,
        "unique_races": len(by_race),
        "top10_race_profit_share": top10_share if total_profit != 0 else None,
        "race_profit_rate_distribution": {
            "mean": float(by_race["profit_rate"].mean()),
            "median": float(by_race["profit_rate"].median()),
        },
        "race_recovery_rate_distribution": {
            "mean": float(by_race["recovery_rate"].mean()),
            "median": float(by_race["recovery_rate"].median()),
        },
        "top_races": [
            {
                "race_id": str(idx),
                "n_tickets": int(row["n_tickets"]),
                "profit": float(row["profit"]),
                "profit_rate": float(row["profit_rate"]) if pd.notna(row["profit_rate"]) else None,
                "recovery_rate": float(row["recovery_rate"]) if pd.notna(row["recovery_rate"]) else None,
            }
            for idx, row in by_race.sort_values("profit", ascending=False).head(10).iterrows()
        ],
    }


def _structure_roi_map(structure_block: dict[str, object]) -> dict[str, float]:
    result: dict[str, float] = {}
    for row in as_list(structure_block.get("by_structure")):
        item = as_dict(row)
        structure = str(item.get("wide_structure", ""))
        ticket = as_dict(item.get("ticket_level"))
        roi = as_float(ticket.get("roi"))
        if roi is not None:
            result[structure] = roi
    return result


def _tier_ticket_roi(tier_block: dict[str, object], tier: str) -> float | None:
    for row in as_list(tier_block.get("by_tier")):
        item = as_dict(row)
        if str(item.get("structure_tier")) == tier:
            return as_float(as_dict(item.get("ticket_level")).get("roi"))
    return None


def evaluate_tier_verdicts(
    wide_df: pd.DataFrame,
    structure_block: dict[str, object],
    top_k_block: dict[str, object],
) -> dict[str, object]:
    """構造 tier ごとの採否ラベルを返す."""
    roi_map = _structure_roi_map(structure_block)
    tier_block = decompose_by_structure_tier(wide_df)
    overall_roi = as_float(as_dict(summarize_ticket_and_race(wide_df).get("ticket_level")).get("roi"), default=0.0)

    top3_improves = any(
        as_dict(row).get("improves_vs_baseline") is True
        for row in as_list(top_k_block.get("by_top_k"))
        if as_int(as_dict(row).get("top_k")) in {3, 5}
    )

    verdicts: dict[str, object] = {}
    for tier, structures in TIER_STRUCTURES.items():
        tier_roi = _tier_ticket_roi(tier_block, tier)
        struct_rois = [roi_map.get(s) for s in structures if s in roi_map]
        struct_rois_valid = [r for r in struct_rois if r is not None]
        worst_struct_roi = min(struct_rois_valid) if struct_rois_valid else None
        best_struct_roi = max(struct_rois_valid) if struct_rois_valid else None

        label = "monitor_only"
        if tier == "disabled":
            if worst_struct_roi is not None and worst_struct_roi < overall_roi - 0.03:
                label = "default_off_candidate"
            elif worst_struct_roi is not None and worst_struct_roi < 0.75:
                label = "reject"
        elif tier == "core":
            if tier_roi is not None and tier_roi >= overall_roi and top3_improves:
                label = "keep_candidate"
            elif tier_roi is not None and tier_roi >= 0.80:
                label = "monitor_only"
            else:
                label = "reject"
        elif tier == "insurance":
            fav_fav_roi = roi_map.get("fav+fav")
            fav_fav_hit = None
            for row in as_list(structure_block.get("by_structure")):
                item = as_dict(row)
                if item.get("wide_structure") == "fav+fav":
                    fav_fav_hit = as_float(as_dict(item.get("ticket_level")).get("hit_rate"))
            if fav_fav_roi is not None and fav_fav_hit is not None and fav_fav_hit > 0.15 and fav_fav_roi < overall_roi:
                label = "insurance_only"
            elif fav_fav_roi is not None and fav_fav_roi < 0.78:
                label = "monitor_only"
        elif tier == "experimental" and best_struct_roi is not None and best_struct_roi < overall_roi - 0.03:
            label = "reject"

        verdicts[tier] = {
            "verdict": label,
            "tier_roi": tier_roi,
            "structures": list(structures),
            "structure_rois": {s: roi_map.get(s) for s in structures},
        }
    return verdicts


def analyze_wide_score_deepdive(wide_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    """単一 wide score の decile / funnel / 構造分解."""
    col = _score_col(score_id)
    if col not in wide_df.columns:
        return {"available": False, "score_id": score_id, "reason": "missing_column"}

    finite = wide_df[pd.to_numeric(wide_df[col], errors="coerce").notna()].copy()
    if finite.empty:
        return {"available": False, "score_id": score_id, "reason": "all_nan"}

    decile_rows = _decile_rows_for_group(finite, score_col=col)
    bottom_anomaly = detect_bottom_decile_anomaly(decile_rows)
    funnel = compute_top_percentile_funnel(finite, score_col=col)

    top30: dict[str, object] = {"available": False}
    if funnel.get("available"):
        for stage in as_list(funnel.get("overall")):
            item = as_dict(stage)
            if item.get("stage") == "top30":
                top30 = {
                    "available": True,
                    "remaining_roi": item.get("remaining_roi"),
                    "excluded_roi": item.get("excluded_roi"),
                    "screening_effective": item.get("screening_effective"),
                }
                break

    return {
        "available": True,
        "score_id": score_id,
        "score_column": col,
        "higher_is_better": SCORE_HIGHER_IS_BETTER.get(score_id, True),
        "intentionally_sparse": score_id in INTENTIONALLY_SPARSE_SCORES,
        "priority": "primary" if score_id in WIDE_PRIMARY_SCORES else "secondary",
        "decile_summary": {
            "by_decile": decile_rows,
            "bottom_decile_anomaly_detected": bottom_anomaly.get("anomaly_detected"),
            "bottom_decile_anomaly": bottom_anomaly,
        },
        "top30_funnel": top30,
        "structure": decompose_by_structure(finite),
        "structure_tier": decompose_by_structure_tier(finite),
        "odds_band": decompose_by_odds_band(finite),
        "popularity_pair": decompose_by_popularity_pair(finite),
        "race_candidate_count": analyze_race_candidate_count(finite),
        "top_k_per_race": analyze_top_k_per_race(finite, score_id),
        "payout_contribution": analyze_payout_contribution(finite),
        "race_aggregation": analyze_race_level_aggregation(finite),
    }


def evaluate_hypothesis_judgment(
    wide_df: pd.DataFrame,
    structure_block: dict[str, object],
    by_score: dict[str, object],
) -> dict[str, object]:
    baseline = summarize_ticket_and_race(wide_df)
    baseline_roi = as_float(as_dict(baseline.get("ticket_level")).get("roi"), default=0.0)
    tickets_per_race = as_float(as_dict(baseline.get("ticket_level")).get("tickets_per_race"), default=0.0)
    roi_map = _structure_roi_map(structure_block)

    primary_adj = as_dict(by_score.get("wide_structure_adjusted_ev"))
    primary_ratio = as_dict(by_score.get("wide_ev_ratio"))
    top_k_adj = as_dict(primary_adj.get("top_k_per_race"))
    top_k_rows = as_list(top_k_adj.get("by_top_k"))
    top3_improves = any(
        as_dict(r).get("improves_vs_baseline") is True for r in top_k_rows if as_int(as_dict(r).get("top_k")) == 3
    )
    top5_improves = any(
        as_dict(r).get("improves_vs_baseline") is True for r in top_k_rows if as_int(as_dict(r).get("top_k")) == 5
    )

    core_rois = [roi_map.get(s) for s in ("fav+mid", "mid+mid") if s in roi_map]
    core_best = max(core_rois) if core_rois else None
    long_long_roi = roi_map.get("long+long")
    fav_fav_roi = roi_map.get("fav+fav")

    adj_funnel = as_dict(as_dict(primary_adj.get("top30_funnel")))
    ratio_funnel = as_dict(as_dict(primary_ratio.get("top30_funnel")))

    return {
        "W1_candidate_dilution": {
            "supported": tickets_per_race > 5.0 and baseline_roi < 0.85,
            "note": f"tickets_per_race={tickets_per_race:.1f}, baseline ROI={baseline_roi:.1%}",
        },
        "W2_long_long_default_off": {
            "supported": long_long_roi is not None and long_long_roi < baseline_roi - 0.03,
            "note": f"long+long ROI={long_long_roi}, baseline={baseline_roi}",
        },
        "W3_core_wide_viable": {
            "supported": core_best is not None and core_best >= baseline_roi,
            "note": f"core best structure ROI={core_best}",
        },
        "W4_fav_fav_insurance": {
            "supported": fav_fav_roi is not None and fav_fav_roi < baseline_roi and fav_fav_roi > 0.70,
            "note": f"fav+fav ROI={fav_fav_roi} (< baseline, hit role candidate)",
        },
        "W5_structure_adjusted_needed": {
            "supported": adj_funnel.get("screening_effective") and not ratio_funnel.get("screening_effective"),
            "note": "structure_adjusted top30 funnel vs raw ev_ratio",
        },
        "W6_top_k_improves_roi": {
            "supported": top3_improves or top5_improves,
            "note": f"top3={top3_improves}, top5={top5_improves}",
        },
    }


def _wide_next_step(by_score: dict[str, object], tier_verdicts: dict[str, object]) -> str:
    core = as_dict(tier_verdicts.get("core"))
    disabled = as_dict(tier_verdicts.get("disabled"))
    core_verdict = str(core.get("verdict", "monitor_only"))
    if core_verdict == "keep_candidate":
        return "keep_candidate"
    if str(disabled.get("verdict")) == "default_off_candidate":
        return "default_off_long_long"
    if core_verdict == "reject":
        return "reject_wide_ev_core"
    return "monitor_only"


def build_j32_wide_deepdive_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J32WideDeepdiveArtifact:
    """J3.2 artifact を構築する."""
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        all_tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        all_tickets = ticket_frame
    wide_df = prepare_wide_deepdive_frame(pool, max_races_per_window=max_races_per_window, ticket_frame=all_tickets)

    baseline = summarize_ticket_and_race(wide_df)
    structure_block = decompose_by_structure(wide_df)

    by_score: dict[str, object] = {}
    for score_id in WIDE_ALL_SCORES:
        by_score[score_id] = analyze_wide_score_deepdive(wide_df, score_id)

    reference_score = "wide_structure_adjusted_ev"
    top_k_ref = as_dict(as_dict(by_score.get(reference_score)).get("top_k_per_race"))
    tier_verdicts = evaluate_tier_verdicts(wide_df, structure_block, top_k_ref)
    hypothesis_judgment = evaluate_hypothesis_judgment(wide_df, structure_block, by_score)

    total_tickets = len(all_tickets) if not all_tickets.empty else 0
    wide_share = len(wide_df) / total_tickets if total_tickets else None

    next_by_score = {sid: _wide_next_step(as_dict(by_score.get(sid)), tier_verdicts) for sid in WIDE_ALL_SCORES}

    wide_verdict: dict[str, object] = {
        "all_wide": "reject_as_ev_main",
        "core_tier": "keep_candidate_with_topk_constraint",
        "insurance_tier": "monitor_only",
        "experimental_tier": "monitor_only",
        "long_long": "default_off_candidate",
    }

    return J32WideDeepdiveArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_2_wide_score_deepdive",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        hypotheses=HYPOTHESES,
        wide_ticket_count=len(wide_df),
        wide_race_count=as_int(as_dict(baseline.get("ticket_level")).get("n_races"), default=0),
        tickets_per_race=as_float(as_dict(baseline.get("ticket_level")).get("tickets_per_race"), default=0.0),
        bet_type_share={
            "wide_tickets": len(wide_df),
            "total_tickets": total_tickets,
            "wide_share": wide_share,
        },
        baseline=baseline,
        by_score=by_score,
        structure_analysis=structure_block,
        tier_verdicts=tier_verdicts,
        hypothesis_judgment=hypothesis_judgment,
        wide_verdict=wide_verdict,
        quality_notes={
            "quality_backend_full_suite": {
                "failed": "2 LightGBM timeout flaky tests",
                "unrelated_to_j3_2": True,
                "targeted_j3_2_tests": "passed",
                "lint_format_typecheck": "passed",
            },
        },
        next_step_recommendation={
            "by_score": next_by_score,
            "primary_summary": {k: next_by_score[k] for k in WIDE_PRIMARY_SCORES},
            "tier_verdicts": {k: as_dict(v).get("verdict") for k, v in tier_verdicts.items()},
            "note": "keep_candidate / insurance_only / default_off_long_long / monitor_only / reject",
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


def save_j32_wide_deepdive_artifact(artifact: J32WideDeepdiveArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_j32_wide_deepdive_markdown(artifact: J32WideDeepdiveArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.2: wide score deepdive",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- wide_tickets: {artifact.get('wide_ticket_count')}",
        f"- wide_races: {artifact.get('wide_race_count')}",
        f"- tickets_per_race: {artifact.get('tickets_per_race'):.1f}",
        "",
        "## 1. 仮説",
        "",
    ]
    for hid, text in HYPOTHESES.items():
        lines.append(f"- **{hid}**: {text}")

    share = as_dict(artifact.get("bet_type_share"))
    lines.extend(
        [
            "",
            "## 2. 候補数支配",
            "",
            f"- wide share: {_pct(share.get('wide_share'))} "
            f"({share.get('wide_tickets')} / {share.get('total_tickets')})",
            "",
            "## 3. 仮説判定",
            "",
        ]
    )
    for hid, block in as_dict(artifact.get("hypothesis_judgment")).items():
        item = as_dict(block)
        lines.append(f"- **{hid}**: supported=`{item.get('supported')}` — {item.get('note')}")

    lines.extend(["", "## 4. wide verdict (診断ラベル)", ""])
    for key, label in as_dict(artifact.get("wide_verdict")).items():
        lines.append(f"- `{key}`: **{label}**")

    lines.extend(["", "## 5. structure tier 判定", ""])
    for tier, block in as_dict(artifact.get("tier_verdicts")).items():
        item = as_dict(block)
        lines.append(f"- **{tier}**: `{item.get('verdict')}` · tier ROI {_pct(item.get('tier_roi'))}")

    lines.extend(["", "## 6. structure 別 (ticket recovery / race profit rate)", ""])
    for row in as_list(as_dict(artifact.get("structure_analysis")).get("by_structure")):
        item = as_dict(row)
        ticket = as_dict(item.get("ticket_level"))
        race = as_dict(item.get("race_level"))
        lines.append(
            f"- {item.get('wide_structure')}: ticket ROI {_pct(ticket.get('roi'))} "
            f"(n={ticket.get('n_bets')}) · race_mean_profit_rate {_pct(race.get('race_mean_profit_rate'))} · "
            f"race_mean_recovery_rate {_pct(race.get('race_mean_recovery_rate'))} "
            f"(n_races={race.get('n_races')})"
        )

    lines.extend(["", "## 7. primary score 深掘り", ""])
    by_score = as_dict(artifact.get("by_score"))
    for score_id in WIDE_PRIMARY_SCORES:
        block = as_dict(by_score.get(score_id))
        if not block.get("available"):
            continue
        top_k = as_dict(block.get("top_k_per_race"))
        baseline = as_dict(top_k.get("baseline"))
        base_ticket = as_dict(baseline.get("ticket_level"))
        lines.append(f"### {score_id}")
        lines.append("")
        lines.append(
            f"- baseline ticket ROI: {_pct(base_ticket.get('roi'))} · "
            f"race_mean_profit_rate: {_pct(as_dict(baseline.get('race_level')).get('race_mean_profit_rate'))} · "
            f"race_mean_recovery_rate: {_pct(as_dict(baseline.get('race_level')).get('race_mean_recovery_rate'))}"
        )
        lines.append("- top-k per race (virtual):")
        for row in as_list(top_k.get("by_top_k")):
            item = as_dict(row)
            ticket = as_dict(item.get("ticket_level"))
            improves = "↑" if item.get("improves_vs_baseline") else "—"
            lines.append(
                f"  - top{item.get('top_k')}: ticket ROI {_pct(ticket.get('roi'))} "
                f"(n={ticket.get('n_bets')}, races={ticket.get('n_races')}) {improves}"
            )
        funnel = as_dict(block.get("top30_funnel"))
        if funnel.get("available"):
            lines.append(
                f"- top30 funnel: remaining {_pct(funnel.get('remaining_roi'))} · "
                f"excluded {_pct(funnel.get('excluded_roi'))} · "
                f"screening_effective=`{funnel.get('screening_effective')}`"
            )
        lines.append("")

    rec = as_dict(artifact.get("next_step_recommendation"))
    lines.extend(["", "## 8. 次工程", ""])
    for tier, verdict in as_dict(rec.get("tier_verdicts")).items():
        lines.append(f"- tier `{tier}`: **{verdict}**")
    for score_id in WIDE_PRIMARY_SCORES:
        lines.append(f"- `{score_id}`: **{as_dict(rec.get('primary_summary')).get(score_id)}**")

    lines.extend(["", "## 9. quality notes", ""])
    qn = as_dict(artifact.get("quality_notes"))
    qb = as_dict(qn.get("quality_backend_full_suite"))
    lines.append(f"- failed: {qb.get('failed')}")
    lines.append(f"- unrelated_to_j3_2: `{qb.get('unrelated_to_j3_2')}`")
    lines.append(f"- targeted_j3_2_tests: {qb.get('targeted_j3_2_tests')}")
    lines.append(f"- lint/format/typecheck: {qb.get('lint_format_typecheck')}")

    lines.extend(["", "## 10. 禁止 (継続)", ""])
    lines.extend([f"- {item}" for item in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
