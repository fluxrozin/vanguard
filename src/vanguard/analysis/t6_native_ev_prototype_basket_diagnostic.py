"""Phase J3.5: 券種別 prototype basket 横断診断 (top-k / 制約付き候補比較)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import compute_top_percentile_funnel
from vanguard.analysis.t6_native_ev_bet_type_native_score import collect_j3_ticket_frame, prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    prepare_exacta_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    select_top_k_per_race as select_exacta_top_k,
)
from vanguard.analysis.t6_native_ev_quinella_score_deepdive import (
    SPARSE_SAMPLE_THRESHOLD,
    prepare_quinella_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    prepare_wide_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    select_top_k_per_race as select_wide_top_k,
)

APPROACH = "t6_native_ev_prototype_basket_diagnostic"
APPROACH_VERSION = "t6_native_ev_prototype_basket_diagnostic_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_prototype_basket_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_prototype_basket_diagnostic_20260603.md")

WIDE_CORE_STRUCTURES: frozenset[str] = frozenset({"fav+mid", "mid+mid"})
WIDE_SCORE_REF = "wide_structure_adjusted_ev"
EXACTA_SCORE_REF = "exacta_formation_score"

VERDICT_LABELS: tuple[str, ...] = (
    "candidate_for_shadow_diagnostic",
    "keep_candidate_with_topk_constraint",
    "hold_with_constraints",
    "monitor_only",
    "default_off_candidate",
    "reject_as_ev_main",
    "reject_outlier_driven",
    "hold_due_to_sparse_sample",
)

BET_TYPE_J3_VERDICT: dict[str, str] = {
    "win": "monitor_only",
    "wide": "keep_candidate_with_topk_constraint",
    "exacta": "hold_with_constraints",
    "quinella": "hold_due_to_sparse_sample",
}

PAYOUT_EXCLUDE_TOP_N: tuple[int, ...] = (1, 3)


class J35PrototypeBasketArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    bet_type_j3_verdicts: dict[str, str]
    prototypes: dict[str, object]
    comparison_table: list[dict[str, object]]
    shadow_diagnostic_candidates: list[str]
    reject_prototypes: list[str]
    summary: dict[str, object]
    prohibition: list[str]


def _score_col(score_id: str) -> str:
    return f"score_{score_id}"


def _race_level_metrics(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "race_id" not in df.columns:
        return {"available": False}
    by_race = df.groupby("race_id", observed=True).agg(
        profit=("profit", "sum"),
        bet_amount=("bet_amount", "sum"),
    )
    by_race["profit_rate"] = by_race["profit"] / by_race["bet_amount"].replace(0, pd.NA)
    by_race["recovery_rate"] = 1.0 + by_race["profit_rate"]
    return {
        "available": True,
        "n_races": len(by_race),
        "race_mean_profit_rate": float(by_race["profit_rate"].mean()),
        "race_mean_recovery_rate": float(by_race["recovery_rate"].mean()),
    }


def _payout_sensitivity(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "payout" not in df.columns:
        return {"available": False}
    hits = df[df["is_hit"] == 1].sort_values("payout", ascending=False)
    total_profit = float(df["profit"].sum())
    max_payout_share = None
    if not hits.empty and total_profit != 0:
        max_payout_share = float(hits.iloc[0]["profit"] / total_profit)
    top_hit_share_top3 = None
    if not hits.empty and total_profit != 0:
        top_hit_share_top3 = float(hits.head(3)["profit"].sum() / total_profit)
    excluded: dict[str, object] = {}
    for n in PAYOUT_EXCLUDE_TOP_N:
        if len(hits) <= n:
            excluded[f"exclude_top_{n}"] = None
            continue
        remaining = df.drop(index=hits.head(n).index, errors="ignore")
        summary = _summarize_simulation_tickets(remaining) if not remaining.empty else {"roi": None}
        roi_val = as_float(summary.get("roi"))
        excluded[f"exclude_top_{n}"] = roi_val
    base_roi = float(_summarize_simulation_tickets(df)["roi"]) if not df.empty else None
    ex3 = as_float(excluded.get("exclude_top_3"))
    return {
        "available": True,
        "baseline_ticket_roi": base_roi,
        "exclude_top_1_roi": excluded.get("exclude_top_1"),
        "exclude_top_3_roi": ex3,
        "max_payout_profit_share": max_payout_share,
        "top3_hit_profit_share": top_hit_share_top3,
        "outlier_sensitive": (base_roi is not None and ex3 is not None and base_roi - ex3 > 0.10),
    }


def _score_selection_effectiveness(
    df: pd.DataFrame,
    *,
    score_id: str | None,
    baseline_roi: float | None,
) -> dict[str, object]:
    if score_id is None or df.empty:
        return {"available": False, "note": "no_score_selection"}
    col = _score_col(score_id)
    if col not in df.columns:
        return {"available": False, "reason": "missing_score"}
    funnel = compute_top_percentile_funnel(df, score_col=col)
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
    rem = as_float(top30.get("remaining_roi"))
    improves = rem is not None and baseline_roi is not None and rem > baseline_roi + 0.02
    return {
        "available": True,
        "score_id": score_id,
        "top30_screening_effective": top30.get("screening_effective"),
        "top30_remaining_roi": rem,
        "improves_vs_baseline": improves,
    }


def evaluate_prototype_slice(
    df: pd.DataFrame,
    *,
    prototype_id: str,
    variant_id: str,
    bet_types: list[str],
    score_id: str | None = None,
    baseline_roi: float | None = None,
) -> dict[str, object]:
    """prototype スライスの横断指標を返す."""
    if df.empty:
        return {
            "available": False,
            "prototype_id": prototype_id,
            "variant_id": variant_id,
            "bet_types": bet_types,
            "reason": "empty",
        }
    summary = _summarize_simulation_tickets(df)
    race = _race_level_metrics(df)
    payout = _payout_sensitivity(df)
    selection = _score_selection_effectiveness(df, score_id=score_id, baseline_roi=baseline_roi)
    n_races = as_int(race.get("n_races"), default=0)
    ticket_roi = float(summary["roi"])
    verdict = _assign_slice_verdict(
        prototype_id=prototype_id,
        variant_id=variant_id,
        bet_types=bet_types,
        ticket_roi=ticket_roi,
        n_tickets=int(summary["n_bets"]),
        payout=payout,
        selection=selection,
    )
    return {
        "available": True,
        "prototype_id": prototype_id,
        "variant_id": variant_id,
        "bet_types": bet_types,
        "ticket_roi": ticket_roi,
        "hit_rate": float(summary["hit_rate"]),
        "n_tickets": int(summary["n_bets"]),
        "n_races": n_races,
        "tickets_per_race": float(len(df) / n_races) if n_races else None,
        "race_mean_profit_rate": race.get("race_mean_profit_rate"),
        "race_mean_recovery_rate": race.get("race_mean_recovery_rate"),
        "payout_sensitivity": payout,
        "score_selection": selection,
        "verdict": verdict,
    }


def _assign_slice_verdict(
    *,
    prototype_id: str,
    variant_id: str,
    bet_types: list[str],
    ticket_roi: float,
    n_tickets: int,
    payout: dict[str, object],
    selection: dict[str, object],
) -> str:
    outlier = payout.get("outlier_sensitive") is True
    if prototype_id == "P0_baseline_by_bet_type":
        if "win" in bet_types:
            return "reject_outlier_driven" if outlier else "monitor_only"
        if "wide" in bet_types:
            return "reject_as_ev_main"
        if "exacta" in bet_types:
            return "hold_with_constraints"
        if "quinella" in bet_types:
            return "hold_due_to_sparse_sample" if n_tickets < SPARSE_SAMPLE_THRESHOLD else "monitor_only"
    if prototype_id == "P1_wide_core_topk":
        if outlier:
            return "reject_outlier_driven"
        if selection.get("improves_vs_baseline") or ticket_roi > 0.85:
            return "candidate_for_shadow_diagnostic" if variant_id == "top3" else "keep_candidate_with_topk_constraint"
        return "monitor_only"
    if prototype_id == "P2_exacta_constrained":
        if outlier:
            return "reject_outlier_driven"
        return "hold_with_constraints"
    if prototype_id == "P3_quinella_favfav_baseline":
        return "hold_due_to_sparse_sample"
    if prototype_id == "P4_combined_conservative":
        if outlier:
            return "monitor_only"
        return "candidate_for_shadow_diagnostic"
    return "monitor_only"


def _filter_exacta_constrained(exacta_df: pd.DataFrame) -> pd.DataFrame:
    if exacta_df.empty:
        return exacta_df
    head = pd.to_numeric(exacta_df.get("head_popularity"), errors="coerce")
    formation = exacta_df.get("formation_pattern", pd.Series(dtype=str)).astype(str)
    penalty = pd.to_numeric(exacta_df.get(_score_col("exacta_reverse_penalty")), errors="coerce")
    median_pen = float(penalty.median()) if penalty.notna().any() else 0.0
    mask = formation.isin(["fav_to_long", "fav_to_fav"]) | (head <= 3) | (penalty >= median_pen)
    return exacta_df.loc[mask].copy()


def build_prototype_slices(
    ticket_frame: pd.DataFrame,
) -> dict[str, object]:
    """P0〜P4 の prototype スライスを構築する."""
    wide_df = prepare_wide_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)
    exacta_df = prepare_exacta_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)
    quin_df = prepare_quinella_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)
    win_df = ticket_frame[ticket_frame["bet_type"] == "win"].copy()

    wide_core = wide_df[wide_df["wide_structure"].isin(WIDE_CORE_STRUCTURES)].copy()
    quin_fav_fav = quin_df[quin_df["pair_structure"] == "fav+fav"].copy()
    exacta_constrained = _filter_exacta_constrained(exacta_df)

    p0_variants: list[dict[str, object]] = []
    for bet_type, subset in (
        ("win", win_df),
        ("wide", wide_df),
        ("exacta", exacta_df),
        ("quinella", quin_df),
    ):
        metrics = evaluate_prototype_slice(
            subset,
            prototype_id="P0_baseline_by_bet_type",
            variant_id=f"{bet_type}_baseline",
            bet_types=[bet_type],
        )
        p0_variants.append(metrics)

    p1_variants: list[dict[str, object]] = []
    wide_base_roi = as_float(as_dict(p0_variants[1]).get("ticket_roi"))
    for k in (1, 3, 5):
        subset = select_wide_top_k(wide_core, WIDE_SCORE_REF, k)
        p1_variants.append(
            evaluate_prototype_slice(
                subset,
                prototype_id="P1_wide_core_topk",
                variant_id=f"top{k}",
                bet_types=["wide"],
                score_id=WIDE_SCORE_REF,
                baseline_roi=wide_base_roi,
            )
        )

    exacta_base_roi = as_float(as_dict(p0_variants[2]).get("ticket_roi"))
    p2_subset = select_exacta_top_k(exacta_constrained, EXACTA_SCORE_REF, 1)
    p2_variant = evaluate_prototype_slice(
        p2_subset,
        prototype_id="P2_exacta_constrained",
        variant_id="top1_per_race",
        bet_types=["exacta"],
        score_id=EXACTA_SCORE_REF,
        baseline_roi=exacta_base_roi,
    )

    p3_variant = evaluate_prototype_slice(
        quin_fav_fav,
        prototype_id="P3_quinella_favfav_baseline",
        variant_id="fav_fav_no_score_filter",
        bet_types=["quinella"],
    )

    p4_parts = [
        select_wide_top_k(wide_core, WIDE_SCORE_REF, 3),
        quin_fav_fav,
        p2_subset,
    ]
    p4_combined = pd.concat(p4_parts, ignore_index=True) if p4_parts else pd.DataFrame()
    p4_variant = evaluate_prototype_slice(
        p4_combined,
        prototype_id="P4_combined_conservative",
        variant_id="wide_top3_quin_favfav_exacta_top1",
        bet_types=["wide", "quinella", "exacta"],
    )

    return {
        "P0_baseline_by_bet_type": {
            "description": "各券種現行 baseline",
            "variants": p0_variants,
        },
        "P1_wide_core_topk": {
            "description": "wide core tier + top1/top3/top5 per race",
            "variants": p1_variants,
        },
        "P2_exacta_constrained": {
            "description": "exacta fav_head / fav_to_long / reverse_gap + top1 per race",
            "variants": [p2_variant],
        },
        "P3_quinella_favfav_baseline": {
            "description": "quinella fav+fav score 選別なし (sparse 注意)",
            "variants": [p3_variant],
        },
        "P4_combined_conservative": {
            "description": "wide core top3 + quinella fav+fav + exacta constrained top1 (win 除外)",
            "variants": [p4_variant],
        },
    }


def _flatten_comparison_table(prototypes: dict[str, object]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for proto_id, block in prototypes.items():
        for variant in as_list(as_dict(block).get("variants")):
            item = as_dict(variant)
            if not item.get("available"):
                continue
            payout = as_dict(item.get("payout_sensitivity"))
            selection = as_dict(item.get("score_selection"))
            rows.append(
                {
                    "prototype_id": proto_id,
                    "variant_id": item.get("variant_id"),
                    "bet_types": item.get("bet_types"),
                    "ticket_roi": item.get("ticket_roi"),
                    "race_mean_recovery_rate": item.get("race_mean_recovery_rate"),
                    "race_mean_profit_rate": item.get("race_mean_profit_rate"),
                    "n_tickets": item.get("n_tickets"),
                    "n_races": item.get("n_races"),
                    "tickets_per_race": item.get("tickets_per_race"),
                    "exclude_top_3_roi": payout.get("exclude_top_3_roi"),
                    "max_payout_profit_share": payout.get("max_payout_profit_share"),
                    "score_selection_effective": selection.get("top30_screening_effective"),
                    "verdict": item.get("verdict"),
                }
            )
    return rows


def _summarize_shadow_candidates(comparison_table: list[dict[str, object]]) -> tuple[list[str], list[str]]:
    candidates: list[str] = []
    rejects: list[str] = []
    for row in comparison_table:
        key = f"{row.get('prototype_id')}:{row.get('variant_id')}"
        verdict = str(row.get("verdict", ""))
        if verdict == "candidate_for_shadow_diagnostic":
            candidates.append(key)
        if verdict in {"reject_as_ev_main", "reject_outlier_driven", "default_off_candidate"}:
            rejects.append(key)
    return candidates, rejects


def build_j35_prototype_basket_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> J35PrototypeBasketArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        tickets = ticket_frame
    prototypes = build_prototype_slices(tickets)
    comparison_table = _flatten_comparison_table(prototypes)
    shadow_candidates, reject_prototypes = _summarize_shadow_candidates(comparison_table)

    return J35PrototypeBasketArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="J3_5_prototype_basket_diagnostic",
        plan_ref="docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md",
        bet_type_j3_verdicts=BET_TYPE_J3_VERDICT,
        prototypes=prototypes,
        comparison_table=comparison_table,
        shadow_diagnostic_candidates=shadow_candidates,
        reject_prototypes=reject_prototypes,
        summary={
            "prototype_count": len(prototypes),
            "comparison_rows": len(comparison_table),
            "shadow_candidate_count": len(shadow_candidates),
            "note": "gate/券種構成/購入ロジック変更前の prototype basket 整理",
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


def save_j35_prototype_basket_artifact(artifact: J35PrototypeBasketArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_j35_prototype_basket_markdown(artifact: J35PrototypeBasketArtifact) -> str:
    lines: list[str] = [
        "# Phase J3.5: prototype basket diagnostic",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        "",
        "## 1. J3 券種別 verdict (深掘り整理)",
        "",
    ]
    for bet_type, verdict in BET_TYPE_J3_VERDICT.items():
        lines.append(f"- **{bet_type}**: `{verdict}`")

    lines.extend(["", "## 2. shadow 診断候補", ""])
    for key in as_list(artifact.get("shadow_diagnostic_candidates")):
        lines.append(f"- `{key}`")
    if not as_list(artifact.get("shadow_diagnostic_candidates")):
        lines.append("- (none)")

    lines.extend(["", "## 3. 横断比較表", ""])
    lines.append("| prototype | variant | bet_types | ticket ROI | race recovery | n | exclude top3 | verdict |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in as_list(artifact.get("comparison_table")):
        item = as_dict(row)
        bet_types = ",".join(str(x) for x in as_list(item.get("bet_types")))
        lines.append(
            f"| {item.get('prototype_id')} | {item.get('variant_id')} | {bet_types} | "
            f"{_pct(item.get('ticket_roi'))} | {_pct(item.get('race_mean_recovery_rate'))} | "
            f"{item.get('n_tickets')} | {_pct(item.get('exclude_top_3_roi'))} | `{item.get('verdict')}` |"
        )

    lines.extend(["", "## 4. prototype 詳細", ""])
    for proto_id, block in as_dict(artifact.get("prototypes")).items():
        item = as_dict(block)
        lines.append(f"### {proto_id}")
        lines.append("")
        lines.append(f"- {item.get('description')}")
        for variant in as_list(item.get("variants")):
            v = as_dict(variant)
            if not v.get("available"):
                continue
            payout = as_dict(v.get("payout_sensitivity"))
            lines.append(
                f"- **{v.get('variant_id')}**: ROI {_pct(v.get('ticket_roi'))} · "
                f"race_mean_profit_rate {_pct(v.get('race_mean_profit_rate'))} · "
                f"n={v.get('n_tickets')} · max_payout_share {_pct(payout.get('max_payout_profit_share'))} · "
                f"`{v.get('verdict')}`"
            )
        lines.append("")

    lines.extend(["", "## 5. 棄却 prototype", ""])
    for key in as_list(artifact.get("reject_prototypes")):
        lines.append(f"- `{key}`")

    lines.extend(["", "## 6. 禁止 (継続)", ""])
    lines.extend([f"- {x}" for x in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
