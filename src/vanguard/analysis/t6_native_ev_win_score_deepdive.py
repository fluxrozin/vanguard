"""Phase J3.1: 単勝 native EV score 深掘り診断 (D1 高 ROI 構造分解)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import _decile_rows_for_group
from vanguard.analysis.t6_native_ev_bet_type_native_score import (
    INTENTIONALLY_SPARSE_SCORES,
    SCORE_HIGHER_IS_BETTER,
    collect_j3_ticket_frame,
    detect_bottom_decile_anomaly,
    prepare_ev_redesign_pool,
)
from vanguard.analysis.t6_native_ev_redesign import _assign_score_decile

APPROACH = "t6_native_ev_win_score_deepdive"
APPROACH_VERSION = "t6_native_ev_win_score_deepdive_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_win_score_deepdive_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_win_score_deepdive_20260603.md")

WIN_PRIMARY_SCORES: tuple[str, ...] = (
    "win_ev_gap",
    "win_longshot_distortion_score",
    "win_ev_ratio",
)
WIN_SECONDARY_SCORES: tuple[str, ...] = (
    "win_logit_gap",
    "win_rank_gap",
    "win_favorite_overbet_penalty_score",
)
WIN_ALL_SCORES: tuple[str, ...] = WIN_PRIMARY_SCORES + WIN_SECONDARY_SCORES

HYPOTHESES: dict[str, str] = {
    "H1": "現行 score が市場過小評価馬を下位 decile に落としている",
    "H2": "longshot / 中穴帯の払戻外れ値で D1 ROI が膨らんでいる",
    "H3": "特定 race 条件・odds 帯・人気帯にだけ D1 高 ROI が集中している",
    "H4": "win_ev_gap と win_longshot_distortion_score は逆方向 signal を拾っている",
    "H5": "単勝では ratio 系より gap / distortion / rank gap 系を別設計すべき",
}

POPULARITY_BUCKETS: tuple[tuple[str, float, float], ...] = (
    ("fav_1_3", 1.0, 3.0),
    ("mid_4_6", 4.0, 6.0),
    ("long_7_plus", 7.0, 18.0),
)

PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 3, 5, 10)


class J31WinDeepdiveArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    hypotheses: dict[str, str]
    win_ticket_count: int
    by_score: dict[str, object]
    cross_score: dict[str, object]
    hypothesis_judgment: dict[str, object]
    next_step_recommendation: dict[str, object]
    prohibition: list[str]


def _score_col(score_id: str) -> str:
    return f"score_{score_id}"


def _summarize_df(df: pd.DataFrame) -> dict[str, object]:
    if df.empty:
        return {"available": False, "n_bets": 0, "roi": None, "hit_rate": None}
    summary = _summarize_simulation_tickets(df)
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "roi": float(summary["roi"]),
        "hit_rate": float(summary["hit_rate"]),
        "total_profit": float(df["profit"].sum()) if "profit" in df.columns else None,
    }


def prepare_win_deepdive_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """単勝 ticket + horse 観測列付き DataFrame を返す."""
    all_tickets = (
        ticket_frame
        if ticket_frame is not None
        else collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    )
    if all_tickets.empty:
        return pd.DataFrame()
    win = all_tickets[all_tickets["bet_type"] == "win"].copy()
    if win.empty:
        return win

    win["race_id"] = win["race_id"].astype(str)
    pool_work = pool.copy()
    pool_work["race_id"] = pool_work["race_id"].astype(str)
    field_sizes = pool_work.groupby("race_id", observed=True).size()
    field_sizes.name = "field_size"
    win = win.merge(field_sizes, left_on="race_id", right_index=True, how="left")

    if "pre_race_odds_t6" in win.columns:
        win["horse_odds_band"] = pd.to_numeric(win["pre_race_odds_t6"], errors="coerce").map(
            lambda v: _assign_odds_band(float(v)) if pd.notna(v) and float(v) > 0 else "不明"
        )
    else:
        win["horse_odds_band"] = win.get("odds_band", "不明")

    model = pd.to_numeric(win["model_prob_raw"], errors="coerce")
    market = pd.to_numeric(win["market_prob"], errors="coerce")
    win["model_prob_decile"] = _assign_score_decile(model.fillna(0.0))
    win["market_prob_decile"] = _assign_score_decile(market.fillna(0.0))
    win["popularity_rank"] = pd.to_numeric(win["popularity"], errors="coerce")
    return win


def _subset_by_score_decile(win_df: pd.DataFrame, score_id: str, decile: int) -> pd.DataFrame:
    col = _score_col(score_id)
    if col not in win_df.columns:
        return pd.DataFrame()
    scores = pd.to_numeric(win_df[col], errors="coerce")
    valid = win_df.loc[scores.notna()].copy()
    if valid.empty:
        return pd.DataFrame()
    valid["_score_decile"] = _assign_score_decile(pd.to_numeric(valid[col], errors="coerce"))
    return valid[valid["_score_decile"] == decile].copy()


def decompose_by_odds_band(d1_df: pd.DataFrame, d10_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    band_col = "horse_odds_band" if "horse_odds_band" in d1_df.columns else "odds_band"
    for band, grp in d1_df.groupby(band_col, observed=True):
        rows.append({"odds_band": str(band), "decile": 1, **_summarize_df(grp)})
    d10_rows: list[dict[str, object]] = []
    for band, grp in d10_df.groupby(band_col, observed=True):
        d10_rows.append({"odds_band": str(band), "decile": 10, **_summarize_df(grp)})
    pop_rank = pd.to_numeric(d1_df.get("popularity_rank"), errors="coerce")
    longshot_share = float((pop_rank >= 7).mean()) if len(d1_df) else 0.0
    return {
        "available": True,
        "d1_by_odds_band": rows,
        "d10_by_odds_band": d10_rows,
        "d1_longshot_popularity_share": longshot_share,
    }


def decompose_by_popularity_rank(d1_df: pd.DataFrame) -> dict[str, object]:
    rows: list[dict[str, object]] = []
    pop = pd.to_numeric(d1_df.get("popularity_rank"), errors="coerce")
    work = d1_df.copy()
    work["_pop"] = pop
    for label, lo, hi in POPULARITY_BUCKETS:
        mask = (work["_pop"] >= lo) & (work["_pop"] <= hi)
        rows.append({"popularity_bucket": label, **_summarize_df(work.loc[mask])})
    mispricing = work[(work["model_prob_raw"] > work["market_prob"]) & (work["_pop"] >= 7)]
    return {
        "available": True,
        "d1_by_popularity_bucket": rows,
        "d1_model_gt_market_longshot": _summarize_df(mispricing),
    }


def decompose_model_market_grid(d1_df: pd.DataFrame) -> dict[str, object]:
    if d1_df.empty:
        return {"available": False, "reason": "empty"}
    cells: list[dict[str, object]] = []
    for key, grp in d1_df.groupby(["model_prob_decile", "market_prob_decile"], observed=True):
        m_dec, k_dec = cast(tuple[int, int], key)
        cells.append(
            {
                "model_prob_decile": int(m_dec),
                "market_prob_decile": int(k_dec),
                **_summarize_df(grp),
            }
        )
    high_model_low_market = d1_df[(d1_df["model_prob_decile"] >= 8) & (d1_df["market_prob_decile"] <= 3)]
    return {
        "available": True,
        "cells": cells,
        "high_model_low_market_d1": _summarize_df(high_model_low_market),
    }


def analyze_payout_contribution(d1_df: pd.DataFrame) -> dict[str, object]:
    if d1_df.empty or "payout" not in d1_df.columns:
        return {"available": False, "reason": "empty"}
    base = _summarize_df(d1_df)
    hits = d1_df[d1_df["is_hit"] == 1].copy()
    hits = hits.sort_values("payout", ascending=False)
    trimmed: list[dict[str, object]] = []
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            trimmed.append({"exclude_top_n_hits": n, "available": False, "reason": "insufficient_hits"})
            continue
        exclude_ids = hits.head(n).index
        remaining = d1_df.drop(index=exclude_ids, errors="ignore")
        trimmed.append({"exclude_top_n_hits": n, **_summarize_df(remaining)})
    top_hit_share = None
    if not hits.empty and float(d1_df["profit"].sum()) != 0:
        top_hit_share = float(hits.head(3)["profit"].sum() / d1_df["profit"].sum())
    return {
        "available": True,
        "baseline_d1": base,
        "roi_excluding_top_hits": trimmed,
        "top3_hit_profit_share_of_d1": top_hit_share,
    }


def analyze_race_clustering(d1_df: pd.DataFrame) -> dict[str, object]:
    if d1_df.empty:
        return {"available": False, "reason": "empty"}
    by_race = d1_df.groupby("race_id", observed=True).agg(
        n_bets=("profit", "count"),
        profit=("profit", "sum"),
        hits=("is_hit", "sum"),
    )
    by_race = by_race.sort_values("profit", ascending=False)
    total_profit = float(d1_df["profit"].sum())
    top10_profit = float(by_race.head(10)["profit"].sum()) if len(by_race) else 0.0
    return {
        "available": True,
        "unique_races": len(by_race),
        "top10_race_profit_share": top10_profit / total_profit if total_profit != 0 else None,
        "top_races": [
            {
                "race_id": str(idx),
                "n_bets": int(row["n_bets"]),
                "profit": float(row["profit"]),
                "hits": int(row["hits"]),
            }
            for idx, row in by_race.head(10).iterrows()
        ],
    }


def decompose_race_conditions(d1_df: pd.DataFrame) -> dict[str, object]:
    if d1_df.empty or "field_size" not in d1_df.columns:
        return {"available": False, "reason": "missing_field_size"}
    work = d1_df.copy()
    work["_field_bin"] = pd.cut(
        pd.to_numeric(work["field_size"], errors="coerce"),
        bins=[0, 12, 14, 16, 99],
        labels=["small_le12", "mid_13_14", "mid_15_16", "large_ge17"],
    )
    rows: list[dict[str, object]] = []
    for label, grp in work.groupby("_field_bin", observed=True):
        rows.append({"field_size_bucket": str(label), **_summarize_df(grp)})
    by_window: list[dict[str, object]] = []
    if "window" in work.columns:
        for window, grp in work.groupby("window", observed=True):
            by_window.append({"window": str(window), **_summarize_df(grp)})
    return {
        "available": True,
        "d1_by_field_size": rows,
        "d1_by_window": by_window,
        "note": "surface/distance/class は OOF プールに未同梱のため field_size / window のみ",
    }


def analyze_win_score_deepdive(win_df: pd.DataFrame, score_id: str) -> dict[str, object]:
    """単一 win score の D1/D10 構造分解."""
    col = _score_col(score_id)
    if col not in win_df.columns:
        return {"available": False, "score_id": score_id, "reason": "missing_column"}

    finite = win_df[pd.to_numeric(win_df[col], errors="coerce").notna()].copy()
    if finite.empty:
        return {"available": False, "score_id": score_id, "reason": "all_nan"}

    decile_rows = _decile_rows_for_group(finite, score_col=col)
    bottom_anomaly = detect_bottom_decile_anomaly(decile_rows)
    d1 = _subset_by_score_decile(finite, score_id, 1)
    d10 = _subset_by_score_decile(finite, score_id, 10)

    d1_summary = _summarize_df(d1)
    d10_summary = _summarize_df(d10)

    return {
        "available": True,
        "score_id": score_id,
        "score_column": col,
        "higher_is_better": SCORE_HIGHER_IS_BETTER.get(score_id, True),
        "intentionally_sparse": score_id in INTENTIONALLY_SPARSE_SCORES,
        "priority": "primary" if score_id in WIN_PRIMARY_SCORES else "secondary",
        "decile_summary": {
            "by_decile": decile_rows,
            "d1": d1_summary,
            "d10": d10_summary,
            "bottom_decile_anomaly_detected": bottom_anomaly.get("anomaly_detected"),
            "bottom_decile_anomaly": bottom_anomaly,
        },
        "odds_band": decompose_by_odds_band(d1, d10),
        "popularity": decompose_by_popularity_rank(d1),
        "model_market_grid": decompose_model_market_grid(d1),
        "payout_contribution": analyze_payout_contribution(d1),
        "race_clustering": analyze_race_clustering(d1),
        "race_conditions": decompose_race_conditions(d1),
    }


def analyze_cross_score_signals(win_df: pd.DataFrame) -> dict[str, object]:
    """H4: gap vs longshot distortion の D1 相関."""
    gap_col = _score_col("win_ev_gap")
    long_col = _score_col("win_longshot_distortion_score")
    if gap_col not in win_df.columns or long_col not in win_df.columns:
        return {"available": False, "reason": "missing_scores"}

    d1_gap = _subset_by_score_decile(win_df, "win_ev_gap", 1)
    d1_long = _subset_by_score_decile(win_df, "win_longshot_distortion_score", 1)
    overlap = pd.merge(
        d1_gap[["race_id", "horse_number", gap_col, long_col, "profit", "is_hit"]],
        d1_long[["race_id", "horse_number"]],
        on=["race_id", "horse_number"],
        how="inner",
        suffixes=("_gap_d1", "_long_d1"),
    )
    gap_s = pd.to_numeric(win_df[gap_col], errors="coerce")
    long_s = pd.to_numeric(win_df[long_col], errors="coerce")
    valid = gap_s.notna() & long_s.notna()
    corr = float(gap_s[valid].corr(long_s[valid])) if valid.sum() > 2 else None

    return {
        "available": True,
        "full_sample_correlation": corr,
        "d1_overlap_n": len(overlap),
        "d1_gap_only": _summarize_df(d1_gap),
        "d1_long_only": _summarize_df(d1_long),
        "d1_overlap": _summarize_df(overlap) if not overlap.empty else {"available": False},
    }


def _score_next_step(block: dict[str, object]) -> str:
    anomaly = as_dict(as_dict(block.get("decile_summary")).get("bottom_decile_anomaly"))
    if not anomaly.get("anomaly_detected"):
        return "hold_monitor"

    payout = as_dict(block.get("payout_contribution"))
    trimmed = as_list(payout.get("roi_excluding_top_hits"))
    ex3 = next((as_dict(x) for x in trimmed if as_dict(x).get("exclude_top_n_hits") == 3), {})
    base_roi = as_float(as_dict(payout.get("baseline_d1")).get("roi"))
    ex3_roi = as_float(ex3.get("roi"))
    if base_roi is not None and ex3_roi is not None and base_roi > 1.0 and ex3_roi < 0.9:
        return "reject_outlier_driven"

    mispricing = as_dict(as_dict(block.get("model_market_grid")).get("high_model_low_market_d1"))
    if as_float(mispricing.get("roi"), default=0.0) > 1.0 and as_int(mispricing.get("n_bets")) >= 20:
        return "redesign_candidate"

    return "hold_pending_structure"


def evaluate_hypothesis_judgment(by_score: dict[str, object], cross: dict[str, object]) -> dict[str, object]:
    primary = {k: as_dict(by_score.get(k)) for k in WIN_PRIMARY_SCORES}
    long_block = primary.get("win_longshot_distortion_score", {})
    gap_block = primary.get("win_ev_gap", {})
    ratio_block = primary.get("win_ev_ratio", {})

    long_d1 = as_dict(as_dict(long_block.get("decile_summary")).get("d1"))
    gap_d1 = as_dict(as_dict(gap_block.get("decile_summary")).get("d1"))
    ratio_d1 = as_dict(as_dict(ratio_block.get("decile_summary")).get("d1"))

    long_odds = as_dict(long_block.get("odds_band"))
    long_pop = as_dict(long_block.get("popularity"))

    judgments: dict[str, object] = {
        "H1_market_undervalued_in_d1": {
            "supported": as_float(
                as_dict(as_dict(gap_block.get("model_market_grid")).get("high_model_low_market_d1")).get("roi"),
                default=0.0,
            )
            > 1.0,
            "note": "model decile 高 x market decile 低 の D1 ROI を確認",
        },
        "H2_longshot_payout_outlier": {
            "supported": as_float(long_odds.get("d1_longshot_popularity_share"), default=0.0) > 0.5
            or _score_next_step(long_block) == "reject_outlier_driven",
            "note": "D1 longshot シェア / top hit 除外後 ROI",
        },
        "H3_conditional_concentration": {
            "supported": any(
                as_float(as_dict(r).get("roi"), default=0.0) > 1.2
                for r in as_list(as_dict(long_pop.get("d1_by_popularity_bucket")))
            ),
            "note": "odds 帯 / 人気帯 / field_size 別偏り",
        },
        "H4_gap_vs_longshot_divergence": {
            "supported": cross.get("available")
            and as_float(cross.get("full_sample_correlation")) is not None
            and abs(as_float(cross.get("full_sample_correlation"), default=0.0)) < 0.3,
            "note": "gap-longshot 相関が低い = 逆方向 signal の可能性",
        },
        "H5_ratio_vs_gap_redesign": {
            "supported": as_float(gap_d1.get("roi"), default=0.0) > as_float(ratio_d1.get("roi"), default=0.0)
            and as_float(long_d1.get("roi"), default=0.0) > as_float(ratio_d1.get("roi"), default=0.0),
            "note": "D1 ROI: gap/longshot > ratio なら ratio 単独設計は非優先",
        },
    }
    return judgments


def build_j31_win_deepdive_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J31WinDeepdiveArtifact:
    """J3.1 artifact を構築する."""
    pool = prepare_ev_redesign_pool()
    win_df = prepare_win_deepdive_frame(pool, max_races_per_window=max_races_per_window, ticket_frame=ticket_frame)

    by_score: dict[str, object] = {}
    for score_id in WIN_ALL_SCORES:
        by_score[score_id] = analyze_win_score_deepdive(win_df, score_id)

    cross = analyze_cross_score_signals(win_df)
    hypothesis_judgment = evaluate_hypothesis_judgment(by_score, cross)
    next_steps = {score_id: _score_next_step(as_dict(by_score.get(score_id))) for score_id in WIN_ALL_SCORES}

    return J31WinDeepdiveArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_1_win_score_deepdive",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        hypotheses=HYPOTHESES,
        win_ticket_count=len(win_df),
        by_score=by_score,
        cross_score=cross,
        hypothesis_judgment=hypothesis_judgment,
        next_step_recommendation={
            "by_score": next_steps,
            "primary_summary": {k: next_steps[k] for k in WIN_PRIMARY_SCORES},
            "note": "reject_outlier_driven / redesign_candidate / hold_monitor / hold_pending_structure",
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


def save_j31_win_deepdive_artifact(artifact: J31WinDeepdiveArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_j31_win_deepdive_markdown(artifact: J31WinDeepdiveArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.1: win score deepdive",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- win_tickets: {artifact.get('win_ticket_count')}",
        "",
        "## 1. 仮説",
        "",
    ]
    for hid, text in HYPOTHESES.items():
        lines.append(f"- **{hid}**: {text}")

    lines.extend(["", "## 2. 仮説判定 (構造分解)", ""])
    for hid, block in as_dict(artifact.get("hypothesis_judgment")).items():
        item = as_dict(block)
        lines.append(f"- **{hid}**: supported=`{item.get('supported')}` — {item.get('note')}")

    lines.extend(["", "## 3. 次工程 (score 単位)", ""])
    rec = as_dict(artifact.get("next_step_recommendation"))
    for score_id, step in as_dict(rec.get("by_score")).items():
        lines.append(f"- `{score_id}`: **{step}**")

    lines.extend(["", "## 4. primary score 深掘り", ""])
    by_score = as_dict(artifact.get("by_score"))
    for score_id in WIN_PRIMARY_SCORES:
        block = as_dict(by_score.get(score_id))
        if not block.get("available"):
            continue
        dec = as_dict(block.get("decile_summary"))
        d1 = as_dict(dec.get("d1"))
        anomaly = dec.get("bottom_decile_anomaly_detected")
        lines.append(f"### {score_id}")
        lines.append("")
        lines.append(
            f"- D1 ROI: {_pct(d1.get('roi'))} (n={d1.get('n_bets')}) · "
            f"D10 ROI: {_pct(as_dict(dec.get('d10')).get('roi'))} · "
            f"bottom_decile_anomaly_detected=`{anomaly}` · higher_is_better=`{block.get('higher_is_better')}`"
        )

        payout = as_dict(block.get("payout_contribution"))
        lines.append("- payout sensitivity (exclude top hits):")
        for row in as_list(payout.get("roi_excluding_top_hits")):
            item = as_dict(row)
            if not item.get("available", True) and item.get("reason"):
                continue
            lines.append(
                f"  - top {item.get('exclude_top_n_hits')} excluded: "
                f"ROI {_pct(item.get('roi'))} (n={item.get('n_bets')})"
            )

        pop = as_dict(block.get("popularity"))
        lines.append("- D1 by popularity:")
        for row in as_list(pop.get("d1_by_popularity_bucket")):
            item = as_dict(row)
            lines.append(f"  - {item.get('popularity_bucket')}: ROI {_pct(item.get('roi'))} (n={item.get('n_bets')})")

        odds = as_dict(block.get("odds_band"))
        lines.append(f"- D1 longshot popularity share: {_pct(odds.get('d1_longshot_popularity_share'))}")
        lines.append("")

    cross = as_dict(artifact.get("cross_score"))
    lines.extend(
        [
            "## 5. H4 cross-score (gap vs longshot)",
            "",
            f"- correlation: {cross.get('full_sample_correlation')}",
            f"- D1 overlap n: {cross.get('d1_overlap_n')}",
            "",
            "## 6. 禁止 (継続)",
            "",
            *[f"- {item}" for item in as_list(artifact.get("prohibition"))],
        ]
    )
    return "\n".join(lines) + "\n"
