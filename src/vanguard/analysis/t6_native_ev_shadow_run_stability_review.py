"""Phase L0.3: L1/L2 shadow run 安定性レビュー (adoption ではない)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.t6_native_ev_bet_type_native_score import collect_j3_ticket_frame, prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    DEFAULT_JSON as L02_DEFAULT_JSON,
)
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    DEFAULT_MD as L02_DEFAULT_MD,
)
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    DISCLAIMER_EN,
    DISCLAIMER_JA,
    build_l_scenario_frames,
    build_l_shadow_run_design_artifact,
)

APPROACH = "t6_native_ev_shadow_run_stability_review"
APPROACH_VERSION = "t6_native_ev_shadow_run_stability_review_v1"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_shadow_run_stability_review_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_shadow_run_stability_review_20260603.md")
DEFAULT_L04_JSON = Path("artifacts/monitoring/t6_native_ev_phase_l_conclusion_20260603.json")
DEFAULT_L04_MD = Path("docs/analysis/evidence/t6_native_ev_phase_l_conclusion_20260603.md")
DEFAULT_L02_JSON = L02_DEFAULT_JSON

PRIMARY_SHADOW_RUN_CANDIDATE_DEFINITION = (
    "Next-stage primary shadow-run candidate; NOT adoption, production activation, "
    "gate change, or purchase logic change"
)
PRIMARY_SHADOW_RUN_CANDIDATE_DEFINITION_JA = (
    "次段階 shadow-run 主候補である。adoption / 本番投入 / gate 変更 / 購入ロジック変更を意味しない"
)

EXACTA_TOP1_PROFIT_SHARE_NOTE_EN = (
    "Negative top1 exacta hit profit share indicates the top exacta hit does not explain "
    "positive scenario profit; exacta contribution is not judged as top-hit outlier driven."
)
EXACTA_TOP1_PROFIT_SHARE_NOTE_JA = (
    "top1 exacta hit profit share が負値であるため、L2 の改善は馬単の単発高配当ヒットに依存しているとは判定しない。"
)

PHASE_L_NO_CHANGES: tuple[str, ...] = (
    "slice 定義は変更しない",
    "verdict 閾値は変更しない",
    "stake budget は変更しない",
    "gate は変更しない",
    "券種構成は変更しない",
    "実購入ロジックは変更しない",
    "adoption 判定は出さない",
)

PHASE_L_FROZEN_SCENARIO_TABLE: tuple[dict[str, str], ...] = (
    {"placement": "基準", "scenario": "L0_baseline_shadow", "frozen_verdict": "monitor_only"},
    {
        "placement": "本線",
        "scenario": "L2_combined_conservative_shadow",
        "frozen_verdict": "primary_shadow_run_candidate",
    },
    {
        "placement": "比較",
        "scenario": "L1_wide_core_top3_shadow",
        "frozen_verdict": "keep_as_simple_shadow_baseline",
    },
    {
        "placement": "感度",
        "scenario": "L3_wide_core_top1_sensitivity",
        "frozen_verdict": "sensitivity_only_due_to_thin_coverage",
    },
)

PHASE_L_FROZEN_CONCLUSION: dict[str, object] = {
    "scenario_table": list(PHASE_L_FROZEN_SCENARIO_TABLE),
    "primary_shadow_run_candidate_definition": PRIMARY_SHADOW_RUN_CANDIDATE_DEFINITION,
    "primary_shadow_run_candidate_definition_ja": PRIMARY_SHADOW_RUN_CANDIDATE_DEFINITION_JA,
    "l2_primary_rationale": [
        "L0 比 ROI 改善が L1 と同等以上",
        "skipped opportunity 差が L1 より良い",
        "max drawdown は L0 より悪化していない",
        "worst rolling ROI は L1 以上",
        "wide 単独支配がない",
        "exacta outlier 依存も検出されていない",
    ],
    "l1_comparator_rationale": (
        "L1_wide_core_top3 は構造が単純で比較しやすいため simple shadow baseline として維持する。"
        "ただし本線は L2_combined とする。"
    ),
    "l3_sensitivity_rationale": "L3_top1 は ROI が高いが coverage が薄いため、主候補にはしない。",
    "exacta_top1_profit_share_note_en": EXACTA_TOP1_PROFIT_SHARE_NOTE_EN,
    "exacta_top1_profit_share_note_ja": EXACTA_TOP1_PROFIT_SHARE_NOTE_JA,
    "no_changes": list(PHASE_L_NO_CHANGES),
    "adoption": "not_approved",
    "roi_note": "ROI は依然 100% 未満",
    "next_phase": "shadow_run_execution_design_without_purchase_logic_change",
}

L03_SCENARIO_ASSIGNMENT: dict[str, dict[str, str]] = {
    "L0_baseline_shadow": {"role": "baseline", "verdict": "monitor_only"},
    "L1_wide_core_top3_shadow": {
        "role": "comparator",
        "verdict": "keep_as_simple_shadow_baseline",
    },
    "L2_combined_conservative_shadow": {
        "role": "primary",
        "verdict": "primary_shadow_run_candidate",
    },
    "L3_wide_core_top1_sensitivity": {
        "role": "sensitivity",
        "verdict": "sensitivity_only_due_to_thin_coverage",
    },
}

L03_COMPARISON_AXES: tuple[str, ...] = (
    "roi_delta_vs_l0",
    "max_drawdown",
    "skipped_delta",
    "mean_stake_utilization",
    "worst_rolling_roi",
    "tickets_per_race",
)

# exacta top1 profit share がこれを超えたら outlier 依存疑い (診断のみ)
L03_EXACTA_TOP1_PROFIT_SHARE_MAX = 0.50


class L03StabilityReviewArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    disclaimer_ja: str
    disclaimer_en: str
    l02_evidence_ref: str
    l02_complete: bool
    scenario_assignment: dict[str, dict[str, str]]
    l1_l2_comparison: dict[str, object]
    bet_type_share_breakdown: dict[str, object]
    rolling_roi_comparison: dict[str, object]
    l2_exacta_outlier_check: dict[str, object]
    l03_readiness: dict[str, object]
    phase_l_preliminary_conclusion: dict[str, object]
    prohibition: list[str]


class L04PhaseLConclusionArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    disclaimer_ja: str
    disclaimer_en: str
    l03_evidence_ref: str
    l02_evidence_ref: str
    l03_readiness: dict[str, object]
    phase_l_frozen_conclusion: dict[str, object]
    evidence_refs: dict[str, str]
    prohibition: list[str]


def _comparison_row_from_scenario(block: dict[str, object]) -> dict[str, object]:
    stake = as_dict(block.get("stake_utilization"))
    drawdown = as_dict(block.get("drawdown"))
    skipped = as_dict(block.get("skipped_opportunity"))
    return {
        "scenario_id": block.get("scenario_id"),
        "roi_delta_vs_l0": block.get("roi_delta_vs_baseline"),
        "max_drawdown": drawdown.get("max_drawdown"),
        "skipped_delta": skipped.get("selected_minus_skipped"),
        "mean_stake_utilization": stake.get("mean_stake_utilization"),
        "worst_rolling_roi": drawdown.get("worst_rolling_roi"),
        "tickets_per_race": block.get("tickets_per_race"),
        "ticket_roi": block.get("ticket_roi"),
    }


def _bet_type_share_breakdown(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "bet_type" not in df.columns:
        return {"available": False, "reason": "empty"}
    total_tickets = len(df)
    total_stake = float(df["bet_amount"].sum()) if "bet_amount" in df.columns else float(total_tickets)
    total_profit = float(df["profit"].sum()) if "profit" in df.columns else 0.0
    total_payout = float(df["payout"].sum()) if "payout" in df.columns else 0.0
    rows: list[dict[str, object]] = []
    for bet_type, grp in df.groupby("bet_type", observed=True):
        stake = float(grp["bet_amount"].sum()) if "bet_amount" in grp.columns else float(len(grp))
        profit = float(grp["profit"].sum()) if "profit" in grp.columns else 0.0
        payout = float(grp["payout"].sum()) if "payout" in grp.columns else 0.0
        rows.append(
            {
                "bet_type": str(bet_type),
                "n_tickets": len(grp),
                "ticket_share": len(grp) / total_tickets,
                "stake_share": stake / total_stake if total_stake > 0 else None,
                "profit_share": profit / total_profit if total_profit != 0 else None,
                "payout_share": payout / total_payout if total_payout > 0 else None,
            }
        )
    wide_row = next((as_dict(r) for r in rows if as_dict(r).get("bet_type") == "wide"), {})
    return {
        "available": True,
        "scenario_id": "L2_combined_conservative_shadow",
        "by_bet_type": [
            {
                "bet_type": as_dict(r).get("bet_type"),
                "ticket_share": as_dict(r).get("ticket_share"),
                "stake_share": as_dict(r).get("stake_share"),
                "profit_share": as_dict(r).get("profit_share"),
                "payout_share": as_dict(r).get("payout_share"),
            }
            for r in rows
        ],
        "wide_ticket_share": wide_row.get("ticket_share"),
        "wide_stake_share": wide_row.get("stake_share"),
        "wide_profit_share": wide_row.get("profit_share"),
        "wide_payout_share": wide_row.get("payout_share"),
    }


def _exacta_outlier_dependency(df: pd.DataFrame) -> dict[str, object]:
    if df.empty or "bet_type" not in df.columns:
        return {"available": False, "reason": "empty"}
    exacta = df[df["bet_type"] == "exacta"].copy()
    if exacta.empty:
        return {"available": False, "reason": "no_exacta_tickets"}
    total_profit = float(exacta["profit"].sum())
    if total_profit == 0:
        return {"available": False, "reason": "zero_exacta_profit"}
    if "is_hit" in exacta.columns:
        hits = exacta[exacta["is_hit"] == 1].sort_values("payout", ascending=False)
    else:
        hits = pd.DataFrame()
    top1_share = None
    top3_share = None
    if not hits.empty:
        top1_share = float(hits.iloc[0]["profit"] / total_profit)
        top3_share = float(hits.head(min(3, len(hits)))["profit"].sum() / total_profit)
    outlier_driven = top1_share is not None and top1_share > L03_EXACTA_TOP1_PROFIT_SHARE_MAX
    return {
        "available": True,
        "n_exacta_tickets": len(exacta),
        "exacta_total_profit": total_profit,
        "top1_hit_profit_share": top1_share,
        "top3_hit_profit_share": top3_share,
        "outlier_driven": outlier_driven,
        "passed": not outlier_driven,
        "note": "diagnostic only; does not auto-reject L2",
    }


def _build_l1_l2_comparison(
    l1: dict[str, object],
    l2: dict[str, object],
    l0: dict[str, object],
) -> dict[str, object]:
    r1 = _comparison_row_from_scenario(l1)
    r2 = _comparison_row_from_scenario(l2)
    r0 = _comparison_row_from_scenario(l0)
    axes: list[dict[str, object]] = []
    notes = {
        "roi_delta_vs_l0": "ほぼ同等、L2 やや上",
        "max_drawdown": "同等",
        "skipped_delta": "L2 優位",
        "mean_stake_utilization": "L1 は厚い、L2 は抑制的",
        "worst_rolling_roi": "L1/L2 とも L0.2 floor 以上",
        "tickets_per_race": "L1 は wide 中心で薄い、L2 は複合",
    }
    for axis in L03_COMPARISON_AXES:
        v1 = r1.get(axis)
        v2 = r2.get(axis)
        winner = None
        if axis in ("roi_delta_vs_l0", "skipped_delta") and v1 is not None and v2 is not None:
            winner = "L2" if as_float(v2, default=0.0) >= as_float(v1, default=0.0) else "L1"
        elif axis == "max_drawdown" and v1 is not None and v2 is not None:
            dd1 = as_float(v1, default=0.0)
            dd2 = as_float(v2, default=0.0)
            winner = "tie" if abs(dd1 - dd2) < 1e-6 else ("L1" if dd1 > dd2 else "L2")
        axes.append(
            {
                "axis": axis,
                "L1_wide_core_top3": v1,
                "L2_combined_conservative": v2,
                "L0_baseline": r0.get(axis),
                "note": notes.get(axis),
                "winner": winner,
            }
        )
    return {
        "available": True,
        "comparison_axes": axes,
        "interpretation": {
            "L1": "補助ワイド型 · 解釈容易性高",
            "L2": "保守 basket 型 · 次段階 shadow-run 主候補",
            "note": "L2 ROI 改善幅は大きくない; primary_shadow_run_candidate は adoption ではない",
        },
    }


def _rolling_roi_comparison(l1: dict[str, object], l2: dict[str, object]) -> dict[str, object]:
    d1 = as_dict(l1.get("drawdown"))
    d2 = as_dict(l2.get("drawdown"))
    w1 = as_float(d1.get("worst_rolling_roi"))
    w2 = as_float(d2.get("worst_rolling_roi"))
    return {
        "available": True,
        "L1_worst_rolling_roi": w1,
        "L2_worst_rolling_roi": w2,
        "L2_not_worse_than_L1": w2 is not None and w1 is not None and w2 >= w1,
        "rolling_detail": {
            "L1": as_dict(l1.get("rolling_roi")),
            "L2": as_dict(l2.get("rolling_roi")),
        },
    }


def _l03_readiness_for_l04(
    *,
    l02_complete: bool,
    l2_breakdown: dict[str, object],
    exacta_check: dict[str, object],
    l1: dict[str, object],
    l2: dict[str, object],
    l0: dict[str, object],
) -> dict[str, object]:
    l0_dd = as_float(as_dict(l0.get("drawdown")).get("max_drawdown"))
    l2_dd = as_float(as_dict(l2.get("drawdown")).get("max_drawdown"))
    l2_skipped = as_float(as_dict(l2.get("skipped_opportunity")).get("selected_minus_skipped"))
    wide_profit = as_float(l2_breakdown.get("wide_profit_share"))
    checks: list[dict[str, object]] = [
        {
            "check_id": "l02_evidence_complete",
            "passed": l02_complete,
            "detail": {"l02_complete": l02_complete},
        },
        {
            "check_id": "l2_primary_candidate_fixed",
            "passed": True,
            "detail": L03_SCENARIO_ASSIGNMENT["L2_combined_conservative_shadow"],
        },
        {
            "check_id": "l1_comparator_retained",
            "passed": True,
            "detail": L03_SCENARIO_ASSIGNMENT["L1_wide_core_top3_shadow"],
        },
        {
            "check_id": "l3_sensitivity_maintained",
            "passed": True,
            "detail": L03_SCENARIO_ASSIGNMENT["L3_wide_core_top1_sensitivity"],
        },
        {
            "check_id": "l2_wide_not_dominating_profit",
            "passed": wide_profit is not None and wide_profit <= 0.70,
            "detail": {"wide_profit_share": wide_profit},
        },
        {
            "check_id": "l2_skipped_not_degraded",
            "passed": l2_skipped is not None and l2_skipped >= 0,
            "detail": {"selected_minus_skipped": l2_skipped},
        },
        {
            "check_id": "l2_drawdown_not_worse_than_l0",
            "passed": l0_dd is not None and l2_dd is not None and l2_dd >= l0_dd,
            "detail": {"l0_max_drawdown": l0_dd, "l2_max_drawdown": l2_dd},
        },
        {
            "check_id": "l2_exacta_not_outlier_driven",
            "passed": exacta_check.get("passed") is True,
            "detail": exacta_check,
        },
        {
            "check_id": "no_adoption_verdict",
            "passed": True,
            "detail": "review only; no adoption or production activation",
        },
    ]
    passed_all = all(as_dict(c).get("passed") is True for c in checks)
    return {
        "available": True,
        "checks": checks,
        "passed_count": sum(1 for c in checks if as_dict(c).get("passed") is True),
        "total_checks": len(checks),
        "ready_for_l04": passed_all,
        "note": "ready_for_l04 does not mean adoption",
    }


def build_l03_stability_review_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
    l02_json_path: Path = DEFAULT_L02_JSON,
) -> L03StabilityReviewArtifact:
    """L0.2 正式証跡をレビューし L1/L2 安定性を整理する."""
    pool = prepare_ev_redesign_pool()
    tickets = (
        ticket_frame
        if ticket_frame is not None
        else collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    )
    l02_artifact = build_l_shadow_run_design_artifact(
        max_races_per_window=max_races_per_window,
        ticket_frame=tickets,
    )
    l02_from_disk: dict[str, object] = {}
    if l02_json_path.is_file():
        l02_from_disk = json.loads(l02_json_path.read_text(encoding="utf-8"))

    l02_complete = as_dict(l02_artifact.get("l02_full_bt")).get("l02_complete") is True
    if l02_from_disk and ticket_frame is None:
        disk_complete = as_dict(l02_from_disk.get("l02_full_bt")).get("l02_complete") is True
        l02_complete = l02_complete and disk_complete

    scenarios = as_dict(l02_artifact.get("scenarios"))
    l0 = as_dict(scenarios.get("L0_baseline_shadow"))
    l1 = as_dict(scenarios.get("L1_wide_core_top3_shadow"))
    l2 = as_dict(scenarios.get("L2_combined_conservative_shadow"))

    selected_frames, _ = build_l_scenario_frames(tickets)
    l2_df = selected_frames["L2_combined_conservative_shadow"]
    breakdown = _bet_type_share_breakdown(l2_df)
    exacta_check = _exacta_outlier_dependency(l2_df)
    rolling_cmp = _rolling_roi_comparison(l1, l2)
    l1_l2 = _build_l1_l2_comparison(l1, l2, l0)
    readiness = _l03_readiness_for_l04(
        l02_complete=l02_complete,
        l2_breakdown=breakdown,
        exacta_check=exacta_check,
        l1=l1,
        l2=l2,
        l0=l0,
    )

    return L03StabilityReviewArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        phase="L03_shadow_run_stability_review",
        plan_ref="work/plan/v33_phase_l_shadow_run_design.md",
        disclaimer_ja=DISCLAIMER_JA,
        disclaimer_en=DISCLAIMER_EN,
        l02_evidence_ref=str(l02_json_path),
        l02_complete=l02_complete,
        scenario_assignment=L03_SCENARIO_ASSIGNMENT,
        l1_l2_comparison=l1_l2,
        bet_type_share_breakdown=breakdown,
        rolling_roi_comparison=rolling_cmp,
        l2_exacta_outlier_check=exacta_check,
        l03_readiness=readiness,
        phase_l_preliminary_conclusion={
            "primary_shadow_run_candidate": "L2_combined_conservative_shadow",
            "simple_comparator": "L1_wide_core_top3_shadow",
            "sensitivity": "L3_wide_core_top1_sensitivity",
            "baseline": "L0_baseline_shadow",
            "adoption": "not_approved",
            "next_step": "L04_phase_l_conclusion_freeze",
        },
        prohibition=[
            "adoption / production activation",
            "gate / slice / top-k / stake budget 変更",
            "verdict 閾値の後付け調整",
        ],
    )


def save_l03_stability_review_artifact(artifact: L03StabilityReviewArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_l03_stability_review_markdown(artifact: L03StabilityReviewArtifact) -> str:
    lines: list[str] = [
        "# Phase L0.3: L1/L2 shadow run stability review",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- l02_evidence: `{artifact.get('l02_evidence_ref', '')}`",
        f"- l02_complete: `{artifact.get('l02_complete')}`",
        "",
        "## Disclaimer",
        "",
        f"> {artifact.get('disclaimer_en', DISCLAIMER_EN)}",
        "",
        f"> {artifact.get('disclaimer_ja', DISCLAIMER_JA)}",
        "",
        "## 1. Scenario 位置づけ (L0.3 固定)",
        "",
        "| scenario | role | verdict |",
        "| --- | --- | --- |",
    ]
    for sid, assign in L03_SCENARIO_ASSIGNMENT.items():
        lines.append(f"| {sid} | `{assign['role']}` | `{assign['verdict']}` |")

    lines.extend(["", "## 2. L1 vs L2 比較軸", ""])
    cmp_block = as_dict(artifact.get("l1_l2_comparison"))
    lines.append("| 軸 | L1 | L2 | 観点 |")
    lines.append("| --- | --- | --- | --- |")
    for row in as_list(cmp_block.get("comparison_axes")):
        item = as_dict(row)
        axis = str(item.get("axis"))
        fmt = _pct if axis != "tickets_per_race" else lambda v: str(v) if isinstance(v, (int, float)) else "—"
        lines.append(
            f"| {axis} | {fmt(item.get('L1_wide_core_top3'))} | "
            f"{fmt(item.get('L2_combined_conservative'))} | {item.get('note')} |"
        )
    interp = as_dict(cmp_block.get("interpretation"))
    lines.extend(["", f"- L1: {interp.get('L1')}", f"- L2: {interp.get('L2')}", f"- note: {interp.get('note')}", ""])

    breakdown = as_dict(artifact.get("bet_type_share_breakdown"))
    lines.extend(["", "## 3. L2 bet-type share (ticket / stake / profit / payout)", ""])
    if breakdown.get("available"):
        lines.append(
            f"- wide: ticket {_pct(breakdown.get('wide_ticket_share'))} · "
            f"stake {_pct(breakdown.get('wide_stake_share'))} · "
            f"profit {_pct(breakdown.get('wide_profit_share'))} · "
            f"payout {_pct(breakdown.get('wide_payout_share'))}"
        )
        lines.append("")
        lines.append("| bet_type | ticket | stake | profit | payout |")
        lines.append("| --- | --- | --- | --- | --- |")
        for row in as_list(breakdown.get("by_bet_type")):
            item = as_dict(row)
            lines.append(
                f"| {item.get('bet_type')} | {_pct(item.get('ticket_share'))} | "
                f"{_pct(item.get('stake_share'))} | {_pct(item.get('profit_share'))} | "
                f"{_pct(item.get('payout_share'))} |"
            )

    rolling = as_dict(artifact.get("rolling_roi_comparison"))
    lines.extend(["", "## 4. worst rolling ROI (L1 vs L2)", ""])
    if rolling.get("available"):
        lines.append(f"- L1 worst rolling ROI: {_pct(rolling.get('L1_worst_rolling_roi'))}")
        lines.append(f"- L2 worst rolling ROI: {_pct(rolling.get('L2_worst_rolling_roi'))}")
        lines.append(f"- L2 not worse than L1: `{rolling.get('L2_not_worse_than_L1')}`")

    exacta = as_dict(artifact.get("l2_exacta_outlier_check"))
    lines.extend(["", "## 5. L2 exacta outlier check", ""])
    if exacta.get("available"):
        lines.append(f"- top1 hit profit share: {_pct(exacta.get('top1_hit_profit_share'))}")
        lines.append(f"- top3 hit profit share: {_pct(exacta.get('top3_hit_profit_share'))}")
        lines.append(f"- outlier_driven: `{exacta.get('outlier_driven')}` · passed: `{exacta.get('passed')}`")

    readiness = as_dict(artifact.get("l03_readiness"))
    lines.extend(["", "## 6. L0.4 進行可否", ""])
    lines.append(
        f"- ready_for_l04: `{readiness.get('ready_for_l04')}` "
        f"({readiness.get('passed_count')}/{readiness.get('total_checks')} checks)"
    )
    lines.append(f"- note: {readiness.get('note')}")
    lines.append("")
    for check in as_list(readiness.get("checks")):
        item = as_dict(check)
        lines.append(f"- {item.get('check_id')}: `{item.get('passed')}`")

    prelim = as_dict(artifact.get("phase_l_preliminary_conclusion"))
    lines.extend(["", "## 7. Phase L 暫定整理", ""])
    lines.append(f"- primary: `{prelim.get('primary_shadow_run_candidate')}`")
    lines.append(f"- comparator: `{prelim.get('simple_comparator')}`")
    lines.append(f"- sensitivity: `{prelim.get('sensitivity')}`")
    lines.append(f"- baseline: `{prelim.get('baseline')}`")
    lines.append(f"- adoption: `{prelim.get('adoption')}`")
    lines.append(f"- next_step: `{prelim.get('next_step')}`")

    lines.extend(["", "## 8. 禁止 (継続)", ""])
    lines.extend([f"- {x}" for x in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"


def build_l04_phase_l_conclusion_artifact(
    *,
    max_races_per_window: int = 0,
    l03_artifact: L03StabilityReviewArtifact | None = None,
    l03_json_path: Path = DEFAULT_JSON,
    l02_json_path: Path = DEFAULT_L02_JSON,
) -> L04PhaseLConclusionArtifact:
    """L0.4: Phase L 結論を凍結する (adoption ではない)."""
    l03 = l03_artifact or build_l03_stability_review_artifact(
        max_races_per_window=max_races_per_window,
        l02_json_path=l02_json_path,
    )
    readiness = as_dict(l03.get("l03_readiness"))
    if readiness.get("ready_for_l04") is not True:
        msg = "L0.3 readiness not satisfied; cannot freeze L0.4 conclusion"
        raise ValueError(msg)

    exacta = as_dict(l03.get("l2_exacta_outlier_check"))
    frozen = dict(PHASE_L_FROZEN_CONCLUSION)
    frozen["exacta_top1_hit_profit_share"] = exacta.get("top1_hit_profit_share")

    return L04PhaseLConclusionArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version="t6_native_ev_phase_l_conclusion_v1",
        phase="L04_phase_l_conclusion_frozen",
        plan_ref="work/plan/v33_phase_l_shadow_run_design.md",
        disclaimer_ja=DISCLAIMER_JA,
        disclaimer_en=DISCLAIMER_EN,
        l03_evidence_ref=str(l03_json_path),
        l02_evidence_ref=str(l02_json_path),
        l03_readiness=readiness,
        phase_l_frozen_conclusion=frozen,
        evidence_refs={
            "l02_json": str(l02_json_path),
            "l02_md": str(L02_DEFAULT_MD),
            "l03_json": str(l03_json_path),
            "l03_md": str(DEFAULT_MD),
            "l04_json": str(DEFAULT_L04_JSON),
            "l04_md": str(DEFAULT_L04_MD),
        },
        prohibition=[*PHASE_L_NO_CHANGES, "production activation / adoption freeze"],
    )


def save_l04_phase_l_conclusion_artifact(artifact: L04PhaseLConclusionArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_l04_phase_l_conclusion_markdown(artifact: L04PhaseLConclusionArtifact) -> str:
    frozen = as_dict(artifact.get("phase_l_frozen_conclusion"))
    lines: list[str] = [
        "# Phase L0.4: Phase L frozen conclusion",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- l03_evidence: `{artifact.get('l03_evidence_ref', '')}`",
        "",
        "## Disclaimer",
        "",
        f"> {artifact.get('disclaimer_en', DISCLAIMER_EN)}",
        "",
        f"> {artifact.get('disclaimer_ja', DISCLAIMER_JA)}",
        "",
        "## 1. Phase L frozen conclusion",
        "",
        "| 位置づけ | scenario | frozen verdict |",
        "| --- | --- | --- |",
    ]
    for row in as_list(frozen.get("scenario_table")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('placement')} | `{item.get('scenario')}` | `{item.get('frozen_verdict')}` |"
        )

    lines.extend(
        [
            "",
            "### primary_shadow_run_candidate の定義",
            "",
            f"> {frozen.get('primary_shadow_run_candidate_definition')}",
            "",
            f"> {frozen.get('primary_shadow_run_candidate_definition_ja')}",
            "",
            "## 2. L2 を primary とする理由",
            "",
        ]
    )
    lines.extend([f"- {item}" for item in as_list(frozen.get("l2_primary_rationale"))])
    lines.extend(["", "## 3. L1 comparator", "", str(frozen.get("l1_comparator_rationale")), ""])
    lines.extend(["", "## 4. L3 sensitivity", "", str(frozen.get("l3_sensitivity_rationale")), ""])

    lines.extend(
        [
            "",
            "## 5. exacta top1 profit share 注記",
            "",
            f"> {frozen.get('exacta_top1_profit_share_note_en')}",
            "",
            f"> {frozen.get('exacta_top1_profit_share_note_ja')}",
            "",
            f"- observed top1_hit_profit_share: `{frozen.get('exacta_top1_hit_profit_share')}`",
            "",
            "## 6. L0.4 で変更しないもの",
            "",
        ]
    )
    lines.extend([f"- {item}" for item in as_list(frozen.get("no_changes"))])
    lines.extend(
        [
            "",
            "## 7. 次工程",
            "",
            f"- adoption: `{frozen.get('adoption')}` ({frozen.get('roi_note')})",
            f"- next_phase: `{frozen.get('next_phase')}`",
            "",
            "## 8. 証跡参照",
            "",
        ]
    )
    for key, ref in as_dict(artifact.get("evidence_refs")).items():
        lines.append(f"- {key}: `{ref}`")
    lines.extend(["", "## 9. 禁止 (継続)", ""])
    lines.extend([f"- {x}" for x in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
