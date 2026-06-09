"""Phase N2: I5 凍結 OOF 上の D6 basket overlay オフライン BT (診断専用)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd

from vanguard.analysis.layer1_t6_i5_preset_backtest import DEFAULT_I5_OOF_ROOT, DEFAULT_SETTLEMENT_SUBDIR
from vanguard.analysis.layer1_t6_n1_funnel_counterfactual import collect_i5_d6_funnel_n1, load_d6_gate_reference
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.t6_native_ev_bet_type_native_score import collect_j3_ticket_frame, prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    build_l_scenario_frames,
    evaluate_l_scenario,
)
from vanguard.analysis.t6_native_ev_prototype_basket_diagnostic import (
    WIDE_CORE_STRUCTURES,
    WIDE_SCORE_REF,
    evaluate_prototype_slice,
)
from vanguard.analysis.t6_native_ev_wide_score_deepdive import prepare_wide_deepdive_frame
from vanguard.analysis.t6_native_ev_wide_score_deepdive import select_top_k_per_race as select_wide_top_k

APPROACH = "layer1_t6_n2_basket_overlay"
APPROACH_VERSION = "layer1_t6_n2_basket_overlay_v1"

SOURCE_PHASE = "I5"
ANALYSIS_PHASE = "N2"
INPUT_OOF = "frozen_i5"

DEFAULT_I5_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_n2_basket_overlay_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_n2_basket_overlay_20260603.md")

D6_ROI_GATE_MINIMUM = 1.0
D6_WINDOW_ROI_MINIMUM_PCT = 90.0
D6_PURCHASE_RATE_MINIMUM = 0.05

L2_SCENARIO_ID = "L2_combined_conservative_shadow"
P1_SCENARIO_ID = "P1_wide_core_top3_overlay"

PRIMARY_SCENARIOS: tuple[str, ...] = (
    "N2_D6_i5_baseline",
    "N2_D6_i5_L2_overlay",
    "N2_D6_i5_P1_wide_top3_overlay",
)

SENSITIVITY_SCENARIOS: tuple[str, ...] = (
    "N2_D6_i5_L2_without_exacta",
    "N2_D6_i5_win_only",
    "N2_D6_i5_win_plus_wide",
)

N2Verdict = Literal[
    "overlay_improves_d6_counterfactual",
    "overlay_insufficient_for_d6_gate",
    "overlay_unstable_due_to_window_or_outlier",
]


class N2BasketOverlayArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    analysis_phase: str
    source_phase: str
    input_oof: str
    plan_ref: str
    overlay_universe: dict[str, object]
    d6_gate_reference: dict[str, object]
    v3_reference: dict[str, object]
    scenarios: dict[str, object]
    comparison: list[dict[str, object]]
    n2_verdict: str
    verdict_rationale: str
    diagnostic_only: bool
    next_step: str
    prohibition: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _load_v3_reference(*, i5_json_path: Path = DEFAULT_I5_JSON) -> dict[str, object]:
    if not i5_json_path.is_file():
        return {"max_drawdown_pct": None, "source": "missing"}
    doc = _load_json(i5_json_path)
    unified_path = Path(str(doc.get("unified_json", "")))
    if not unified_path.is_file():
        return {"max_drawdown_pct": None, "source": "missing_unified"}
    unified = _load_json(unified_path)
    for row in as_list(unified.get("presets")):
        item = as_dict(row)
        if str(item.get("key", "")) == "candidate_standard_v3":
            max_dd = as_float(item.get("max_drawdown"))
            roi = as_float(item.get("roi"))
            return {
                "max_drawdown_pct": max_dd * 100.0 if max_dd is not None else None,
                "roi_pct": roi * 100.0 if roi is not None else None,
                "source": str(unified_path),
            }
    return {"max_drawdown_pct": None, "source": str(unified_path)}


def _filter_by_race_ticket_keys(df: pd.DataFrame, keys: set[str]) -> pd.DataFrame:
    if df.empty or "race_ticket_key" not in df.columns:
        return df.iloc[0:0].copy()
    return df[df["race_ticket_key"].astype(str).isin(keys)].copy()


def _race_ticket_keys(df: pd.DataFrame) -> set[str]:
    if df.empty or "race_ticket_key" not in df.columns:
        return set()
    return set(df["race_ticket_key"].astype(str))


def _count_eval_races(pool: pd.DataFrame) -> int:
    if pool.empty or "race_id" not in pool.columns:
        return 0
    return int(pool["race_id"].nunique())


def _purchase_rate_race(selected: pd.DataFrame, total_races: int) -> float | None:
    if total_races <= 0 or selected.empty or "race_id" not in selected.columns:
        return None
    races_with_bets = int(selected["race_id"].nunique())
    return races_with_bets / total_races


def _baseline_overlap(selected_keys: set[str], baseline_keys: set[str]) -> dict[str, object]:
    if not baseline_keys:
        return {
            "baseline_n": 0,
            "selected_n": len(selected_keys),
            "overlap_n": 0,
            "overlap_pct_of_baseline": None,
            "overlap_pct_of_selected": None,
        }
    overlap = selected_keys & baseline_keys
    return {
        "baseline_n": len(baseline_keys),
        "selected_n": len(selected_keys),
        "overlap_n": len(overlap),
        "overlap_pct_of_baseline": len(overlap) / len(baseline_keys),
        "overlap_pct_of_selected": (len(overlap) / len(selected_keys)) if selected_keys else None,
    }


def _window_rois_pct(block: dict[str, object]) -> list[float]:
    by_window = as_dict(block.get("by_window"))
    rows = as_list(by_window.get("by_window"))
    values: list[float] = []
    for row in rows:
        roi = as_float(as_dict(row).get("ticket_roi"))
        if roi is not None:
            values.append(roi * 100.0)
    return values


def _build_gate_proxy(
    block: dict[str, object],
    *,
    purchase_rate: float | None,
    v3_max_dd_pct: float | None,
) -> dict[str, object]:
    ticket_roi = as_float(block.get("ticket_roi"))
    roi_pct = ticket_roi * 100.0 if ticket_roi is not None else None
    window_rois = _window_rois_pct(block)
    window_min = min(window_rois) if window_rois else None
    if len(window_rois) >= 2:
        window_ok = window_min is not None and window_min >= D6_WINDOW_ROI_MINIMUM_PCT
    elif window_rois:
        window_ok = window_rois[0] >= D6_WINDOW_ROI_MINIMUM_PCT
    else:
        window_ok = None

    drawdown = as_dict(block.get("drawdown"))
    max_dd = as_float(drawdown.get("max_drawdown"))
    max_dd_pct = max_dd * 100.0 if max_dd is not None else None
    dd_ok: bool | None = None
    if max_dd_pct is not None and v3_max_dd_pct is not None:
        dd_ok = max_dd_pct >= v3_max_dd_pct

    pr_ok = purchase_rate is not None and purchase_rate >= D6_PURCHASE_RATE_MINIMUM

    checks = [
        roi_pct is not None and roi_pct >= 100.0,
        window_ok,
        pr_ok,
        dd_ok,
    ]
    defined_checks = [check for check in checks if check is not None]
    proxy_all = all(defined_checks) if defined_checks else None

    return {
        "ticket_roi_pct": roi_pct,
        "ticket_roi_passed": roi_pct is not None and roi_pct >= D6_ROI_GATE_MINIMUM * 100.0,
        "window_min_roi_pct": window_min,
        "window_roi_passed": window_ok,
        "purchase_rate": purchase_rate,
        "purchase_rate_passed": pr_ok,
        "max_drawdown_pct": max_dd_pct,
        "max_dd_vs_v3_passed": dd_ok,
        "proxy_all_passed": proxy_all,
        "note": "N2 gate proxy only; not adoption",
    }


def _bet_type_stake_share(block: dict[str, object]) -> list[dict[str, object]]:
    contrib = as_dict(block.get("bet_type_contribution"))
    rows = as_list(contrib.get("by_bet_type"))
    total_n = sum(as_int(as_dict(row).get("n_tickets")) or 0 for row in rows)
    result: list[dict[str, object]] = []
    for row in rows:
        item = as_dict(row)
        n_tickets = as_int(item.get("n_tickets")) or 0
        ticket_roi = as_float(item.get("ticket_roi"))
        result.append(
            {
                "bet_type": item.get("bet_type"),
                "stake_share": (n_tickets / total_n) if total_n > 0 else None,
                "roi": ticket_roi,
                "n_tickets": n_tickets,
            }
        )
    return result


def _evaluate_n2_scenario(
    selected: pd.DataFrame,
    *,
    scenario_id: str,
    universe: pd.DataFrame,
    baseline_roi: float | None,
    baseline_purchased_keys: set[str],
    total_eval_races: int,
    v3_max_dd_pct: float | None,
) -> dict[str, object]:
    block = evaluate_l_scenario(
        selected,
        scenario_id=scenario_id,
        universe=universe,
        baseline_roi=baseline_roi,
    )
    selected_keys = (
        set(selected["race_ticket_key"].astype(str))
        if not selected.empty and "race_ticket_key" in selected.columns
        else set()
    )
    purchase_rate = _purchase_rate_race(selected, total_eval_races)
    block["scenario_key"] = scenario_id
    block["baseline_overlap"] = _baseline_overlap(selected_keys, baseline_purchased_keys)
    block["purchase_rate_race"] = purchase_rate
    block["gate_proxy"] = _build_gate_proxy(block, purchase_rate=purchase_rate, v3_max_dd_pct=v3_max_dd_pct)
    block["bet_type_stake_share"] = _bet_type_stake_share(block)
    return block


def _comparison_row(scenario_key: str, block: dict[str, object]) -> dict[str, object]:
    gate = as_dict(block.get("gate_proxy"))
    payout = as_dict(block.get("payout_sensitivity"))
    skipped = as_dict(block.get("skipped_opportunity"))
    overlap = as_dict(block.get("baseline_overlap"))
    ticket_roi = as_float(block.get("ticket_roi"))
    return {
        "scenario_key": scenario_key,
        "scenario_id": block.get("scenario_id"),
        "ticket_roi_pct": ticket_roi * 100.0 if ticket_roi is not None else None,
        "roi_delta_vs_baseline_pct": (as_float(block.get("roi_delta_vs_baseline")) or 0.0) * 100.0
        if block.get("roi_delta_vs_baseline") is not None
        else None,
        "window_min_roi_pct": gate.get("window_min_roi_pct"),
        "purchase_rate_race": block.get("purchase_rate_race"),
        "max_drawdown_pct": gate.get("max_drawdown_pct"),
        "exclude_top_3_roi_pct": (as_float(payout.get("exclude_top_3_roi")) or 0.0) * 100.0
        if payout.get("exclude_top_3_roi") is not None
        else None,
        "outlier_sensitive": payout.get("outlier_sensitive"),
        "skipped_roi_pct": (as_float(skipped.get("skipped_roi")) or 0.0) * 100.0
        if skipped.get("skipped_roi") is not None
        else None,
        "overlap_pct_of_baseline": overlap.get("overlap_pct_of_baseline"),
        "n_tickets": block.get("n_tickets"),
        "gate_proxy_all_passed": gate.get("proxy_all_passed"),
    }


def _build_p1_overlay(overlay_universe: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    wide_df = prepare_wide_deepdive_frame(pd.DataFrame(), ticket_frame=overlay_universe)
    wide_core = wide_df[wide_df["wide_structure"].isin(WIDE_CORE_STRUCTURES)].copy()
    selected = select_wide_top_k(wide_core, WIDE_SCORE_REF, 3)
    return selected, wide_core


def build_n2_scenarios(
    *,
    j3_df: pd.DataFrame,
    purchased_df: pd.DataFrame,
    after_gate_df: pd.DataFrame,
    total_eval_races: int,
    v3_max_dd_pct: float | None,
) -> tuple[dict[str, object], dict[str, object]]:
    """N2 scenario 群を構築する (after_gate universe 上で overlay)."""
    purchased_keys = _race_ticket_keys(purchased_df)
    after_gate_keys = _race_ticket_keys(after_gate_df)
    overlay_universe = _filter_by_race_ticket_keys(j3_df, after_gate_keys)

    baseline_selected = purchased_df.copy()
    baseline_bet_types = (
        sorted(baseline_selected["bet_type"].astype(str).unique().tolist()) if not baseline_selected.empty else []
    )
    baseline_roi = as_float(
        evaluate_prototype_slice(
            baseline_selected,
            prototype_id="N2_D6_i5_baseline",
            variant_id="purchased_keys",
            bet_types=baseline_bet_types,
        ).get("ticket_roi")
    )

    selected_frames, universe_frames = build_l_scenario_frames(overlay_universe)
    l2_selected = selected_frames[L2_SCENARIO_ID]
    l2_universe = universe_frames[L2_SCENARIO_ID]
    p1_selected, p1_universe = _build_p1_overlay(overlay_universe)

    scenarios: dict[str, object] = {}

    scenarios["N2_D6_i5_baseline"] = _evaluate_n2_scenario(
        baseline_selected,
        scenario_id="N2_D6_i5_baseline",
        universe=baseline_selected,
        baseline_roi=None,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    scenarios["N2_D6_i5_L2_overlay"] = _evaluate_n2_scenario(
        l2_selected,
        scenario_id=L2_SCENARIO_ID,
        universe=l2_universe,
        baseline_roi=baseline_roi,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    scenarios["N2_D6_i5_P1_wide_top3_overlay"] = _evaluate_n2_scenario(
        p1_selected,
        scenario_id=P1_SCENARIO_ID,
        universe=p1_universe,
        baseline_roi=baseline_roi,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    l2_no_exacta = l2_selected[l2_selected["bet_type"].astype(str) != "exacta"].copy()
    scenarios["N2_D6_i5_L2_without_exacta"] = _evaluate_n2_scenario(
        l2_no_exacta,
        scenario_id="N2_D6_i5_L2_without_exacta",
        universe=l2_universe[l2_universe["bet_type"].astype(str) != "exacta"].copy(),
        baseline_roi=baseline_roi,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    win_only = overlay_universe[overlay_universe["bet_type"].astype(str) == "win"].copy()
    scenarios["N2_D6_i5_win_only"] = _evaluate_n2_scenario(
        win_only,
        scenario_id="N2_D6_i5_win_only",
        universe=win_only,
        baseline_roi=baseline_roi,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    win_plus_wide = overlay_universe[overlay_universe["bet_type"].astype(str).isin(["win", "wide"])].copy()
    scenarios["N2_D6_i5_win_plus_wide"] = _evaluate_n2_scenario(
        win_plus_wide,
        scenario_id="N2_D6_i5_win_plus_wide",
        universe=win_plus_wide,
        baseline_roi=baseline_roi,
        baseline_purchased_keys=purchased_keys,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd_pct,
    )

    overlay_meta: dict[str, object] = {
        "after_gate_n": len(after_gate_df),
        "purchased_n": len(purchased_df),
        "after_gate_unique_keys": len(after_gate_keys),
        "purchased_unique_keys": len(purchased_keys),
        "overlay_universe_n": len(overlay_universe),
        "j3_frame_n": len(j3_df),
        "j3_matched_after_gate_n": len(overlay_universe),
        "total_eval_races": total_eval_races,
        "baseline_ticket_roi": baseline_roi,
        "note": "overlay universe = after_gate passed tickets (race_ticket_key) on I5-calibrated J3 frame",
    }
    return scenarios, overlay_meta


def resolve_n2_verdict(
    scenarios: dict[str, object],
    *,
    baseline_roi: float | None,
) -> tuple[N2Verdict, str]:
    """N2 診断 verdict を決定する (adoption ではない)."""
    overlays = [as_dict(scenarios.get(key)) for key in PRIMARY_SCENARIOS[1:]]
    overlays = [block for block in overlays if block.get("available") is not False]

    if not overlays:
        return "overlay_insufficient_for_d6_gate", "primary overlay scenario が空"

    best = max(overlays, key=lambda block: as_float(block.get("ticket_roi")) or 0.0)
    best_roi = as_float(best.get("ticket_roi"))
    best_key = str(best.get("scenario_key", ""))

    window_rois = _window_rois_pct(best)
    min_window = min(window_rois) if window_rois else None
    payout = as_dict(best.get("payout_sensitivity"))
    outlier = payout.get("outlier_sensitive") is True
    ex_top3 = as_float(payout.get("exclude_top_3_roi"))
    roi_drop = (best_roi - ex_top3) if best_roi is not None and ex_top3 is not None else None

    baseline_pct = (baseline_roi or 0.0) * 100.0
    best_pct = (best_roi or 0.0) * 100.0
    improves_aggregate = best_roi is not None and baseline_roi is not None and best_roi > baseline_roi

    if not improves_aggregate:
        reason = (
            f"primary overlays below D6 baseline: L2/P1 best={best_key} {best_pct:.1f}% "
            f"vs baseline {baseline_pct:.1f}% (delta {best_pct - baseline_pct:+.1f}pt)"
        )
        return "overlay_insufficient_for_d6_gate", reason

    unstable = False
    unstable_reasons: list[str] = []
    if min_window is not None and min_window < D6_WINDOW_ROI_MINIMUM_PCT:
        unstable = True
        unstable_reasons.append(f"window min {min_window:.1f}% < {D6_WINDOW_ROI_MINIMUM_PCT}%")
    if outlier and roi_drop is not None and roi_drop > 0.10:
        unstable = True
        unstable_reasons.append(f"top payout sensitivity drop {roi_drop * 100:.1f}pt")
    spread = as_float(as_dict(best.get("by_window")).get("roi_spread_across_windows"))
    if spread is not None and spread > 0.15:
        unstable = True
        unstable_reasons.append(f"window roi spread {spread * 100:.1f}pt")

    if unstable:
        reason = f"best={best_key} ({best_pct:.1f}% vs baseline {baseline_pct:.1f}%): " + "; ".join(unstable_reasons)
        return "overlay_unstable_due_to_window_or_outlier", reason

    gate = as_dict(best.get("gate_proxy"))
    if improves_aggregate and (
        best_pct >= 100.0
        or (gate.get("proxy_all_passed") is True)
        or (best_pct - baseline_pct >= 5.0 and min_window is not None and min_window >= baseline_pct - 5.0)
    ):
        reason = (
            f"best={best_key}: ticket ROI {best_pct:.1f}% vs D6 baseline {baseline_pct:.1f}% "
            f"(delta {best_pct - baseline_pct:+.1f}pt); window min {min_window}%"
        )
        return "overlay_improves_d6_counterfactual", reason

    reason = f"best={best_key}: ticket ROI {best_pct:.1f}% vs baseline {baseline_pct:.1f}% — D6 gate proxy 未到達"
    return "overlay_insufficient_for_d6_gate", reason


def build_n2_basket_overlay_artifact(
    *,
    oof_root: Path = DEFAULT_I5_OOF_ROOT,
    settlement_dir: Path = DEFAULT_SETTLEMENT_SUBDIR,
    i5_json_path: Path = DEFAULT_I5_JSON,
    json_path: Path = DEFAULT_JSON,
) -> N2BasketOverlayArtifact:
    """N2 basket overlay artifact を構築し JSON に保存する."""
    funnel = collect_i5_d6_funnel_n1(oof_root=oof_root, settlement_dir=settlement_dir)
    internal = as_dict(funnel.pop("n1_internal_frames", {}))
    purchased_df = cast(pd.DataFrame, internal.get("purchased", pd.DataFrame()))
    after_gate_df = cast(pd.DataFrame, internal.get("after_gate", pd.DataFrame()))

    pool = prepare_ev_redesign_pool()
    j3_df = collect_j3_ticket_frame(pool)
    total_eval_races = _count_eval_races(pool)

    gate_ref = load_d6_gate_reference(i5_json_path=i5_json_path)
    v3_ref = _load_v3_reference(i5_json_path=i5_json_path)
    v3_max_dd = as_float(v3_ref.get("max_drawdown_pct"))

    scenarios, overlay_meta = build_n2_scenarios(
        j3_df=j3_df,
        purchased_df=purchased_df,
        after_gate_df=after_gate_df,
        total_eval_races=total_eval_races,
        v3_max_dd_pct=v3_max_dd,
    )

    baseline_block = as_dict(scenarios.get("N2_D6_i5_baseline"))
    baseline_roi = as_float(baseline_block.get("ticket_roi"))
    n2_verdict, rationale = resolve_n2_verdict(scenarios, baseline_roi=baseline_roi)

    comparison = [_comparison_row(key, as_dict(scenarios[key])) for key in scenarios]

    artifact: N2BasketOverlayArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "analysis_phase": ANALYSIS_PHASE,
        "source_phase": SOURCE_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "overlay_universe": overlay_meta,
        "d6_gate_reference": gate_ref,
        "v3_reference": v3_ref,
        "scenarios": scenarios,
        "comparison": comparison,
        "n2_verdict": n2_verdict,
        "verdict_rationale": rationale,
        "diagnostic_only": True,
        "next_step": "N3 strategy-layer integrated 4-preset re-backtest",
        "prohibition": [
            "本番 TOML 変更",
            "portfolio 差替",
            "gate 閾値採用",
            "purchase logic 変更",
            "adoption 判定",
            "本番 shadow run 本番化",
        ],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return artifact


def render_layer1_t6_n2_basket_overlay_markdown(artifact: N2BasketOverlayArtifact) -> str:
    """N2 evidence Markdown を生成する."""
    gate_ref = as_dict(artifact.get("d6_gate_reference"))
    overlay = as_dict(artifact.get("overlay_universe"))
    lines = [
        "# Phase N2: I5 OOF + basket overlay offline backtest",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- source_phase: `{artifact.get('source_phase')}`",
        f"- analysis_phase: `{artifact.get('analysis_phase')}`",
        f"- input_oof: `{artifact.get('input_oof')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- n2_verdict: `{artifact.get('n2_verdict')}`",
        f"- diagnostic_only: `{artifact.get('diagnostic_only')}`",
        "",
        "## 1. Overlay universe",
        "",
        "| metric | value |",
        "| --- | ---: |",
        f"| after_gate tickets | {overlay.get('after_gate_n')} |",
        f"| D6 purchased tickets | {overlay.get('purchased_n')} |",
        f"| overlay universe (J3 matched) | {overlay.get('j3_matched_after_gate_n')} |",
        f"| eval races | {overlay.get('total_eval_races')} |",
        f"| baseline ticket ROI | {as_float(overlay.get('baseline_ticket_roi')) * 100:.1f}% |",
        "",
        "## 2. D6 gate reference (I5 fixed)",
        "",
        "| metric | value |",
        "| --- | ---: |",
        f"| D6 ROI (I5 preset) | {as_float(gate_ref.get('d6_roi_pct')):.1f}% |",
        f"| window min ROI | {as_float(gate_ref.get('d6_window_min_roi_pct')):.1f}% |",
        "",
        "## 3. Scenario comparison",
        "",
        "| scenario | ticket ROI | vs baseline | window min | purchase rate | overlap | gate proxy |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in artifact.get("comparison", []):
        overlap = row.get("overlap_pct_of_baseline")
        overlap_fmt = f"{as_float(overlap) * 100:.1f}%" if overlap is not None else "-"
        pr = row.get("purchase_rate_race")
        pr_fmt = f"{as_float(pr) * 100:.1f}%" if pr is not None else "-"
        lines.append(
            f"| {row.get('scenario_key')} | {as_float(row.get('ticket_roi_pct')):.1f}% | "
            f"{as_float(row.get('roi_delta_vs_baseline_pct')):+.1f}pt | "
            f"{as_float(row.get('window_min_roi_pct')):.1f}% | {pr_fmt} | {overlap_fmt} | "
            f"`{row.get('gate_proxy_all_passed')}` |"
        )

    lines.extend(
        [
            "",
            "## 4. Primary overlays — bet type stake share",
            "",
        ]
    )
    for key in PRIMARY_SCENARIOS:
        block = as_dict(as_dict(artifact.get("scenarios")).get(key))
        lines.append(f"### {key}")
        lines.append("")
        lines.append("| bet_type | stake_share | roi | n |")
        lines.append("| --- | ---: | ---: | ---: |")
        for row in as_list(block.get("bet_type_stake_share")):
            item = as_dict(row)
            share = as_float(item.get("stake_share"))
            roi = as_float(item.get("roi"))
            lines.append(
                f"| {item.get('bet_type')} | {share * 100:.1f}% | {roi * 100:.1f}% | {item.get('n_tickets')} |"
            )
        lines.append("")

    lines.extend(
        [
            "## 5. Skipped opportunity (overlay universe)",
            "",
            "| scenario | selected ROI | skipped ROI | delta |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for key in PRIMARY_SCENARIOS[1:]:
        block = as_dict(as_dict(artifact.get("scenarios")).get(key))
        skipped = as_dict(block.get("skipped_opportunity"))
        sel = as_float(skipped.get("selected_roi"))
        sk = as_float(skipped.get("skipped_roi"))
        delta = as_float(skipped.get("selected_minus_skipped"))
        if skipped.get("available") is False:
            lines.append(f"| {key} | - | - | - |")
        elif sel is not None and sk is not None and delta is not None:
            lines.append(f"| {key} | {sel * 100:.1f}% | {sk * 100:.1f}% | {delta * 100:+.1f}pt |")
        else:
            lines.append(f"| {key} | - | - | - |")

    lines.extend(
        [
            "",
            "## 6. Verdict",
            "",
            f"- n2_verdict: `{artifact.get('n2_verdict')}`",
            f"- rationale: {artifact.get('verdict_rationale')}",
            "",
            "## 7. Prohibition / next step",
            "",
            f"- next_step: {artifact.get('next_step')}",
            "- No production TOML change.",
            "- No portfolio replacement.",
            "- No gate threshold adoption.",
            "- No purchase logic change.",
            "",
        ]
    )
    for item in artifact.get("prohibition", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
