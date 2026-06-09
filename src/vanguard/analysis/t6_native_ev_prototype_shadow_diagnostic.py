"""Phase K: prototype basket shadow 診断 (再現性・外れ値耐性・期間安定性)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.t6_native_ev_bet_type_native_score import collect_j3_ticket_frame, prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    prepare_exacta_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    select_top_k_per_race as select_exacta_top_k,
)
from vanguard.analysis.t6_native_ev_prototype_basket_diagnostic import (
    BET_TYPE_J3_VERDICT,
    EXACTA_SCORE_REF,
    WIDE_CORE_STRUCTURES,
    WIDE_SCORE_REF,
    _filter_exacta_constrained,
    evaluate_prototype_slice,
)
from vanguard.analysis.t6_native_ev_quinella_score_deepdive import prepare_quinella_deepdive_frame
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    prepare_wide_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    select_top_k_per_race as select_wide_top_k,
)

APPROACH = "t6_native_ev_prototype_shadow_diagnostic"
APPROACH_VERSION = "t6_native_ev_prototype_shadow_diagnostic_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_prototype_shadow_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_prototype_shadow_diagnostic_20260603.md")

J3_FINAL_CONCLUSION: dict[str, object] = {
    "bet_type_verdicts": BET_TYPE_J3_VERDICT,
    "shadow_candidates_from_j3": [
        "P1_wide_core_topk:top3",
        "P4_combined_conservative:wide_top3_quin_favfav_exacta_top1",
    ],
    "rejected": [
        "all-wide baseline as EV main",
        "win bottom-decile signal as outlier-driven",
    ],
    "note": "P1/P4 are diagnostic candidates only, not production adoption",
}

SHADOW_VERDICT_LABELS: tuple[str, ...] = (
    "candidate_for_shadow_run",
    "monitor_only",
    "reject",
)

# candidate_for_shadow_run は adoption ではなく Phase L shadow run 設計対象を指す
CANDIDATE_FOR_SHADOW_RUN_NOTE = (
    "Proceed to Phase L production-like shadow run design; NOT adoption or production deployment"
)

PHASE_K_FROZEN_CONCLUSION: dict[str, object] = {
    "K1_wide_core_top3": "candidate_for_shadow_run",
    "K2_combined_conservative": "candidate_for_shadow_run",
    "K3_wide_core_top1": "sensitivity_only_monitor_only",
    "K0_baseline": "monitor_only",
    "adoption": "not_approved_roi_below_100pct",
    "verdict_threshold_policy": "unchanged_no_post_hoc_tuning",
    "next_phase": "Phase_L_production_like_shadow_run_design",
    "next_phase_is_not": "purchase_logic_change",
}

PRIMARY_SCENARIOS: tuple[str, ...] = (
    "K0_baseline",
    "K0_non_win_baseline",
    "K1_wide_core_top3",
    "K2_combined_conservative",
)

SENSITIVITY_SCENARIOS: tuple[str, ...] = (
    "K3_wide_core_top1",
    "K3_wide_core_top5",
    "K3_combined_top1_wide",
)


class KShadowDiagnosticArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    j3_final_conclusion: dict[str, object]
    scenarios: dict[str, object]
    comparison_table: list[dict[str, object]]
    sensitivity: dict[str, object]
    phase_k_conclusion: dict[str, object]
    prohibition: list[str]


def build_k_scenario_frames(ticket_frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """K0〜K3 の scenario DataFrame を構築する."""
    wide_df = prepare_wide_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)
    exacta_df = prepare_exacta_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)
    quin_df = prepare_quinella_deepdive_frame(pd.DataFrame(), ticket_frame=ticket_frame)

    wide_core = wide_df[wide_df["wide_structure"].isin(WIDE_CORE_STRUCTURES)].copy()
    quin_fav_fav = quin_df[quin_df["pair_structure"] == "fav+fav"].copy()
    exacta_constrained = _filter_exacta_constrained(exacta_df)
    exacta_top1 = select_exacta_top_k(exacta_constrained, EXACTA_SCORE_REF, 1)

    wide_top1 = select_wide_top_k(wide_core, WIDE_SCORE_REF, 1)
    wide_top3 = select_wide_top_k(wide_core, WIDE_SCORE_REF, 3)
    wide_top5 = select_wide_top_k(wide_core, WIDE_SCORE_REF, 5)

    combined_top3 = pd.concat([wide_top3, quin_fav_fav, exacta_top1], ignore_index=True)
    combined_top1_wide = pd.concat([wide_top1, quin_fav_fav, exacta_top1], ignore_index=True)

    non_win = ticket_frame[ticket_frame["bet_type"] != "win"].copy()

    return {
        "K0_baseline": ticket_frame.copy(),
        "K0_non_win_baseline": non_win,
        "K1_wide_core_top3": wide_top3,
        "K2_combined_conservative": combined_top3,
        "K3_wide_core_top1": wide_top1,
        "K3_wide_core_top5": wide_top5,
        "K3_combined_top1_wide": combined_top1_wide,
    }


def _analyze_by_window(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "window" not in df.columns:
        return {"available": False, "reason": "missing_window"}
    rows: list[dict[str, object]] = []
    for window, grp in df.groupby("window", observed=True):
        block = evaluate_prototype_slice(
            grp,
            prototype_id="window_slice",
            variant_id=str(window),
            bet_types=sorted(grp["bet_type"].astype(str).unique().tolist()),
        )
        rows.append({"window": str(window), **block})
    rois = [as_float(as_dict(r).get("ticket_roi")) for r in rows]
    rois_valid = [r for r in rois if r is not None]
    spread = (max(rois_valid) - min(rois_valid)) if len(rois_valid) >= 2 else 0.0
    return {"available": True, "by_window": rows, "roi_spread_across_windows": spread}


def _bet_type_contribution(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "bet_type" not in df.columns:
        return {"available": False}
    total_profit = float(df["profit"].sum())
    rows: list[dict[str, object]] = []
    for bet_type, grp in df.groupby("bet_type", observed=True):
        profit = float(grp["profit"].sum())
        block = evaluate_prototype_slice(
            grp,
            prototype_id="bet_type_slice",
            variant_id=str(bet_type),
            bet_types=[str(bet_type)],
        )
        rows.append(
            {
                "bet_type": str(bet_type),
                "profit_share": profit / total_profit if total_profit != 0 else None,
                **block,
            }
        )
    wide_dominates = any(
        as_dict(r).get("bet_type") == "wide" and as_float(as_dict(r).get("profit_share"), default=0.0) > 0.70
        for r in rows
    )
    return {
        "available": True,
        "by_bet_type": rows,
        "wide_profit_dominates": wide_dominates,
    }


def _recovery_ticket_gap(ticket_roi: float | None, recovery: float | None) -> float | None:
    if ticket_roi is None or recovery is None:
        return None
    return abs(ticket_roi - recovery)


def _assign_shadow_verdict(
    *,
    scenario_id: str,
    ticket_roi: float | None,
    baseline_roi: float | None,
    payout: dict[str, object],
    recovery_gap: float | None,
    window_spread: float | None,
    wide_dominates: bool | None,
) -> str:
    if scenario_id.startswith("K0"):
        return "monitor_only"
    if scenario_id.startswith("K3"):
        return "monitor_only"

    outlier = payout.get("outlier_sensitive") is True
    ex3 = as_float(payout.get("exclude_top_3_roi"))
    delta = (ticket_roi - baseline_roi) if ticket_roi is not None and baseline_roi is not None else None

    if outlier and ex3 is not None and ticket_roi is not None and ticket_roi - ex3 > 0.15:
        return "monitor_only"
    if delta is not None and delta < 0:
        return "reject"
    if recovery_gap is not None and recovery_gap > 0.08:
        return "monitor_only"
    if window_spread is not None and window_spread > 0.15:
        return "monitor_only"
    if scenario_id == "K2_combined_conservative" and wide_dominates is True:
        return "monitor_only"

    if scenario_id == "K1_wide_core_top3" and delta is not None and delta >= 0.005 and not outlier:
        return "candidate_for_shadow_run"
    if (
        scenario_id == "K2_combined_conservative"
        and delta is not None
        and delta >= 0.0
        and not outlier
        and wide_dominates is not True
    ):
        return "candidate_for_shadow_run"

    return "monitor_only"


def evaluate_shadow_scenario(
    df: pd.DataFrame,
    *,
    scenario_id: str,
    baseline_roi: float | None,
    bet_types: list[str],
) -> dict[str, object]:
    """単一 scenario の shadow 診断指標."""
    core = evaluate_prototype_slice(
        df,
        prototype_id=scenario_id,
        variant_id=scenario_id,
        bet_types=bet_types,
        baseline_roi=baseline_roi,
    )
    if not core.get("available"):
        return core

    payout = as_dict(core.get("payout_sensitivity"))
    ticket_roi = as_float(core.get("ticket_roi"))
    recovery = as_float(core.get("race_mean_recovery_rate"))
    gap = _recovery_ticket_gap(ticket_roi, recovery)
    by_window = _analyze_by_window(df)
    contribution = _bet_type_contribution(df) if len(bet_types) > 1 else {"available": False}

    wide_dom_raw = contribution.get("wide_profit_dominates") if contribution.get("available") else None
    wide_dominates = wide_dom_raw if isinstance(wide_dom_raw, bool) else None

    verdict = _assign_shadow_verdict(
        scenario_id=scenario_id,
        ticket_roi=ticket_roi,
        baseline_roi=baseline_roi,
        payout=payout,
        recovery_gap=gap,
        window_spread=as_float(by_window.get("roi_spread_across_windows")),
        wide_dominates=wide_dominates,
    )

    delta = (ticket_roi - baseline_roi) if ticket_roi is not None and baseline_roi is not None else None
    return {
        **core,
        "scenario_id": scenario_id,
        "baseline_roi": baseline_roi,
        "roi_delta_vs_baseline": delta,
        "recovery_ticket_gap": gap,
        "by_window": by_window,
        "bet_type_contribution": contribution,
        "shadow_verdict": verdict,
    }


def build_k_shadow_diagnostic(
    ticket_frame: pd.DataFrame,
) -> tuple[dict[str, object], dict[str, object], list[dict[str, object]]]:
    frames = build_k_scenario_frames(ticket_frame)
    k0_non_win_roi = as_float(
        evaluate_prototype_slice(
            frames["K0_non_win_baseline"],
            prototype_id="K0_non_win_baseline",
            variant_id="non_win",
            bet_types=["wide", "exacta", "quinella"],
        ).get("ticket_roi")
    )
    wide_baseline_roi = as_float(
        evaluate_prototype_slice(
            ticket_frame[ticket_frame["bet_type"] == "wide"],
            prototype_id="baseline",
            variant_id="wide",
            bet_types=["wide"],
        ).get("ticket_roi")
    )

    scenarios: dict[str, object] = {}
    comparison: list[dict[str, object]] = []

    primary_specs: list[tuple[str, list[str], float | None]] = [
        ("K0_baseline", ["win", "wide", "exacta", "quinella"], None),
        ("K0_non_win_baseline", ["wide", "exacta", "quinella"], None),
        ("K1_wide_core_top3", ["wide"], wide_baseline_roi),
        ("K2_combined_conservative", ["wide", "quinella", "exacta"], k0_non_win_roi),
    ]
    for sid, bet_types, baseline in primary_specs:
        block = evaluate_shadow_scenario(frames[sid], scenario_id=sid, baseline_roi=baseline, bet_types=bet_types)
        scenarios[sid] = block
        comparison.append(_comparison_row(block))

    sensitivity: dict[str, object] = {}
    sens_specs: list[tuple[str, list[str], float | None]] = [
        ("K3_wide_core_top1", ["wide"], wide_baseline_roi),
        ("K3_wide_core_top5", ["wide"], wide_baseline_roi),
        ("K3_combined_top1_wide", ["wide", "quinella", "exacta"], k0_non_win_roi),
    ]
    for sid, bet_types, baseline in sens_specs:
        block = evaluate_shadow_scenario(frames[sid], scenario_id=sid, baseline_roi=baseline, bet_types=bet_types)
        sensitivity[sid] = block
        comparison.append(_comparison_row(block))

    return scenarios, sensitivity, comparison


def _comparison_row(block: dict[str, object]) -> dict[str, object]:
    payout = as_dict(block.get("payout_sensitivity"))
    return {
        "scenario_id": block.get("scenario_id"),
        "ticket_roi": block.get("ticket_roi"),
        "baseline_roi": block.get("baseline_roi"),
        "roi_delta_vs_baseline": block.get("roi_delta_vs_baseline"),
        "race_mean_recovery_rate": block.get("race_mean_recovery_rate"),
        "race_mean_profit_rate": block.get("race_mean_profit_rate"),
        "recovery_ticket_gap": block.get("recovery_ticket_gap"),
        "n_tickets": block.get("n_tickets"),
        "n_races": block.get("n_races"),
        "tickets_per_race": block.get("tickets_per_race"),
        "exclude_top_3_roi": payout.get("exclude_top_3_roi"),
        "outlier_sensitive": payout.get("outlier_sensitive"),
        "shadow_verdict": block.get("shadow_verdict"),
    }


def _phase_k_conclusion(scenarios: dict[str, object], sensitivity: dict[str, object]) -> dict[str, object]:
    primary = as_dict(scenarios.get("K1_wide_core_top3"))
    combined = as_dict(scenarios.get("K2_combined_conservative"))
    candidates = [
        sid
        for sid in ("K1_wide_core_top3", "K2_combined_conservative")
        if as_dict(scenarios.get(sid)).get("shadow_verdict") == "candidate_for_shadow_run"
    ]
    return {
        "K1_wide_core_top3": primary.get("shadow_verdict"),
        "K2_combined_conservative": combined.get("shadow_verdict"),
        "K3_wide_core_top1": "monitor_only_sensitivity_only",
        "K0_baseline": "monitor_only",
        "sensitivity_note": "K3_wide_core_top1 is high ROI but thin coverage; use as sensitivity only",
        "candidate_for_shadow_run": candidates,
        "candidate_for_shadow_run_definition": CANDIDATE_FOR_SHADOW_RUN_NOTE,
        "adoption": "not_approved",
        "verdict_threshold_policy": "unchanged",
        "next_step": "phase_l_shadow_run_design" if candidates else "hold_monitor",
        "next_step_is_not": "purchase_logic_change_or_adoption",
        "note": "ROI still below 100%; adoption not approved — proceed to Phase L shadow run design only",
        "frozen": PHASE_K_FROZEN_CONCLUSION,
    }


def build_k_shadow_diagnostic_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> KShadowDiagnosticArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        tickets = ticket_frame
    scenarios, sensitivity, comparison = build_k_shadow_diagnostic(tickets)
    conclusion = _phase_k_conclusion(scenarios, sensitivity)

    return KShadowDiagnosticArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="K_prototype_shadow_diagnostic",
        plan_ref="docs/history/plans/phase-remediation/v32_phase_k_prototype_shadow_diagnostic.md",
        j3_final_conclusion=J3_FINAL_CONCLUSION,
        scenarios=scenarios,
        comparison_table=comparison,
        sensitivity=sensitivity,
        phase_k_conclusion=conclusion,
        prohibition=[
            "D6_t6 gate 設計",
            "EV 帯閾値チューニング",
            "券種構成確定",
            "実購入ロジック変更",
            "adoption 更新",
            "freeze / 本番 shadow run / 本番投入",
        ],
    )


def save_k_shadow_diagnostic_artifact(artifact: KShadowDiagnosticArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_k_shadow_diagnostic_markdown(artifact: KShadowDiagnosticArtifact) -> str:
    lines: list[str] = [
        "# Phase K: prototype shadow diagnostic",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        "",
        "## 1. J3 最終結論 (参照)",
        "",
    ]
    j3 = as_dict(artifact.get("j3_final_conclusion"))
    for bet_type, verdict in as_dict(j3.get("bet_type_verdicts")).items():
        lines.append(f"- **{bet_type}**: `{verdict}`")
    lines.extend(["", "### shadow 候補 (J3.5)", ""])
    for key in as_list(j3.get("shadow_candidates_from_j3")):
        lines.append(f"- `{key}`")
    lines.extend(["", "### 棄却", ""])
    for item in as_list(j3.get("rejected")):
        lines.append(f"- {item}")

    lines.extend(["", "## 2. 横断比較", ""])
    lines.append("| scenario | ticket ROI | Δ baseline | race recovery | gap | exclude top3 | tickets/race | verdict |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for row in as_list(artifact.get("comparison_table")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('scenario_id')} | {_pct(item.get('ticket_roi'))} | "
            f"{_pct(item.get('roi_delta_vs_baseline'))} | {_pct(item.get('race_mean_recovery_rate'))} | "
            f"{_pct(item.get('recovery_ticket_gap'))} | {_pct(item.get('exclude_top_3_roi'))} | "
            f"{item.get('tickets_per_race')} | `{item.get('shadow_verdict')}` |"
        )

    lines.extend(["", "## 3. primary scenario 詳細", ""])
    for sid in PRIMARY_SCENARIOS:
        block = as_dict(as_dict(artifact.get("scenarios")).get(sid))
        if not block.get("available"):
            continue
        lines.append(f"### {sid}")
        lines.append("")
        lines.append(f"- shadow_verdict: `{block.get('shadow_verdict')}`")
        by_window = as_dict(block.get("by_window"))
        if by_window.get("available"):
            lines.append(f"- window ROI spread: {_pct(by_window.get('roi_spread_across_windows'))}")
            for wrow in as_list(by_window.get("by_window")):
                w = as_dict(wrow)
                lines.append(f"  - {w.get('window')}: ROI {_pct(w.get('ticket_roi'))} (n={w.get('n_tickets')})")
        contrib = as_dict(block.get("bet_type_contribution"))
        if contrib.get("available"):
            lines.append("- bet-type contribution:")
            for brow in as_list(contrib.get("by_bet_type")):
                b = as_dict(brow)
                lines.append(
                    f"  - {b.get('bet_type')}: profit share {_pct(b.get('profit_share'))} · "
                    f"ROI {_pct(b.get('ticket_roi'))}"
                )
        lines.append("")

    lines.extend(["", "## 4. sensitivity (K3)", ""])
    for sid, block in as_dict(artifact.get("sensitivity")).items():
        item = as_dict(block)
        lines.append(
            f"- **{sid}**: ROI {_pct(item.get('ticket_roi'))} · Δ {_pct(item.get('roi_delta_vs_baseline'))} · "
            f"`{item.get('shadow_verdict')}`"
        )

    conclusion = as_dict(artifact.get("phase_k_conclusion"))
    lines.extend(
        [
            "",
            "## 5. Phase K 結論 (K0.4 凍結)",
            "",
            f"> {conclusion.get('candidate_for_shadow_run_definition', CANDIDATE_FOR_SHADOW_RUN_NOTE)}",
            "",
            f"- K1: `{conclusion.get('K1_wide_core_top3')}`",
            f"- K2: `{conclusion.get('K2_combined_conservative')}`",
            f"- K3_wide_core_top1: sensitivity 扱い · `{conclusion.get('K3_wide_core_top1')}`",
            f"- K0_baseline: `{conclusion.get('K0_baseline')}`",
            f"- candidate_for_shadow_run: {conclusion.get('candidate_for_shadow_run')}",
            f"- adoption: `{conclusion.get('adoption')}` (ROI 100% 未満)",
            f"- verdict 閾値: `{conclusion.get('verdict_threshold_policy')}` (変更しない)",
            f"- next_step: `{conclusion.get('next_step')}`",
            f"- next_step_is_not: `{conclusion.get('next_step_is_not')}`",
            f"- note: {conclusion.get('note')}",
            "",
            "## 6. 禁止 (継続)",
            "",
        ]
    )
    lines.extend([f"- {x}" for x in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
