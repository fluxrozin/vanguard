"""Phase N3: I5 凍結 OOF 上の戦略層統合 4 preset counterfactual 再 BT (診断専用)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

from vanguard.analysis.layer1_t6_i5_preset_backtest import PRESET_KEYS
from vanguard.analysis.layer1_t6_n1_funnel_counterfactual import load_d6_gate_reference
from vanguard.analysis.layer1_t6_n2_basket_overlay import (
    D6_PURCHASE_RATE_MINIMUM,
    D6_ROI_GATE_MINIMUM,
    D6_WINDOW_ROI_MINIMUM_PCT,
    _build_gate_proxy,
    _load_v3_reference,
    _window_rois_pct,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.t6_native_evaluation import _pct, _preset_row

APPROACH = "layer1_t6_n3_strategy_backtest"
APPROACH_VERSION = "layer1_t6_n3_strategy_backtest_v1"

SOURCE_PHASE = "I5"
ANALYSIS_PHASE = "N3"
INPUT_OOF = "frozen_i5"

DEFAULT_I5_JSON = Path("artifacts/monitoring/layer1_t6_i5_preset_backtest_20260603.json")
DEFAULT_N2_JSON = Path("artifacts/monitoring/layer1_t6_n2_basket_overlay_20260603.json")
DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_n3_strategy_backtest_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_n3_strategy_backtest_20260603.md")

PRESET_LABELS: dict[str, str] = {
    "standard": "standard",
    "candidate_standard_v3": "v3",
    "v31_d3": "D3",
    "v31_d6": "D6",
}

N3Verdict = Literal[
    "strategy_counterfactual_pass_candidate_found",
    "strategy_counterfactual_insufficient",
    "win_focus_signal_found_but_gate_unmet",
]

N2_FIXED_CONCLUSION: dict[str, object] = {
    "l2_overlay_rejected_for_d6_remediation": True,
    "p1_wide_top3_rejected_for_d6_remediation": True,
    "win_only_sensitivity_only": True,
    "phase_m_l2_slice_unchanged": True,
    "n2_verdict": "overlay_insufficient_for_d6_gate",
    "summary": (
        "L2/P1 overlay is insufficient for D6 gate remediation. "
        "Do not promote L2/P1 overlay to production strategy. "
        "Win-only signal is real but sensitivity-only because gate proxy remains false."
    ),
}

SCENARIO_KEYS: tuple[str, ...] = (
    "N3_i5_current_4preset",
    "N3_i5_d6_baseline_only",
    "N3_i5_win_focus_sensitivity",
    "N3_i5_win_plus_wide_sensitivity",
    "N3_i5_no_l2_overlay",
    "N3_i5_preset_rebalanced_counterfactual",
)


class N3StrategyBacktestArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    analysis_phase: str
    source_phase: str
    input_oof: str
    plan_ref: str
    n2_fixed_conclusion: dict[str, object]
    n2_reference_json: str
    i5_reference_json: str
    unified_json: str
    d6_gate_reference: dict[str, object]
    v3_reference: dict[str, object]
    scenarios: dict[str, object]
    comparison: list[dict[str, object]]
    preset_snapshots: list[dict[str, object]]
    n3_verdict: str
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


def _window_rois_for_preset(unified_doc: dict[str, object], preset_key: str) -> list[float]:
    by_window = as_dict(unified_doc.get("by_window"))
    values: list[float] = []
    for wkey in ("eval_2025H2", "eval_2026H1"):
        rows = as_list(by_window.get(wkey))
        for row in rows:
            item = as_dict(row)
            if str(item.get("key", "")) == preset_key:
                roi = as_float(item.get("roi"))
                if roi is not None:
                    values.append(roi * 100.0)
    return values


def _build_preset_snapshot(
    unified_doc: dict[str, object],
    preset_key: str,
    *,
    v3_max_dd_pct: float | None,
) -> dict[str, object]:
    row = _preset_row(unified_doc, preset_key)
    if row is None:
        return {"preset_key": preset_key, "available": False}
    roi_pct = _pct("roi", row)
    pr_pct = _pct("purchase_rate", row)
    dd_pct = _pct("max_drawdown", row)
    window_rois = _window_rois_for_preset(unified_doc, preset_key)
    window_min = min(window_rois) if window_rois else None
    dd_ok = None
    if dd_pct is not None and v3_max_dd_pct is not None and preset_key == "v31_d6":
        dd_ok = dd_pct >= v3_max_dd_pct
    roi_pass = roi_pct is not None and roi_pct >= D6_ROI_GATE_MINIMUM * 100.0
    window_pass = window_min is not None and window_min >= D6_WINDOW_ROI_MINIMUM_PCT if window_rois else None
    pr_pass = pr_pct is not None and pr_pct >= D6_PURCHASE_RATE_MINIMUM * 100.0
    gate_checks = [roi_pass, window_pass, pr_pass, dd_ok]
    defined = [c for c in gate_checks if c is not None]
    return {
        "preset_key": preset_key,
        "label": PRESET_LABELS.get(preset_key, preset_key),
        "available": True,
        "roi_pct": roi_pct,
        "window_min_roi_pct": window_min,
        "window_rois_pct": window_rois,
        "purchase_rate_pct": pr_pct,
        "max_drawdown_pct": dd_pct,
        "n_bets": row.get("n_bets"),
        "n_bet_races": row.get("n_bet_races"),
        "total_bet": row.get("total_bet"),
        "total_return": row.get("total_return"),
        "total_profit": row.get("total_profit"),
        "d6_gate_proxy_passed": all(defined) if preset_key == "v31_d6" and defined else None,
        "gate_proxy": {
            "ticket_roi_passed": roi_pass if preset_key == "v31_d6" else None,
            "window_roi_passed": window_pass if preset_key == "v31_d6" else None,
            "purchase_rate_passed": pr_pass if preset_key == "v31_d6" else None,
            "max_dd_vs_v3_passed": dd_ok if preset_key == "v31_d6" else None,
        },
    }


def _portfolio_summary(preset_snapshots: list[dict[str, object]]) -> dict[str, object]:
    available = [s for s in preset_snapshots if s.get("available") is True]
    total_bet = sum(as_float(s.get("total_bet")) or 0.0 for s in available)
    total_return = sum(as_float(s.get("total_return")) or 0.0 for s in available)
    total_profit = sum(as_float(s.get("total_profit")) or 0.0 for s in available)
    portfolio_roi = (total_return / total_bet * 100.0) if total_bet > 0 else None
    rois = [as_float(s.get("roi_pct")) for s in available if s.get("roi_pct") is not None]
    return {
        "n_presets": len(available),
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_profit,
        "portfolio_roi_pct": portfolio_roi,
        "preset_roi_spread_pt": (max(rois) - min(rois)) if len(rois) >= 2 else None,
        "all_presets_positive_profit": all((as_float(s.get("total_profit")) or 0.0) > 0 for s in available)
        if available
        else None,
        "note": "4 preset 合算 · adoption 判定ではない",
    }


def _n2_block_to_d6_counterfactual(
    block: dict[str, object],
    *,
    scenario_key: str,
    role: str,
    sensitivity_only: bool = False,
    v3_max_dd_pct: float | None = None,
) -> dict[str, object]:
    ticket_roi = as_float(block.get("ticket_roi"))
    gate = as_dict(block.get("gate_proxy"))
    payout = as_dict(block.get("payout_sensitivity"))
    skipped = as_dict(block.get("skipped_opportunity"))
    overlap = as_dict(block.get("baseline_overlap"))
    return {
        "scenario_key": scenario_key,
        "role": role,
        "sensitivity_only": sensitivity_only,
        "available": block.get("available", True),
        "ticket_roi_pct": ticket_roi * 100.0 if ticket_roi is not None else None,
        "window_min_roi_pct": gate.get("window_min_roi_pct"),
        "purchase_rate_race": block.get("purchase_rate_race"),
        "max_drawdown_pct": gate.get("max_drawdown_pct"),
        "gate_proxy_all_passed": gate.get("proxy_all_passed"),
        "gate_proxy": gate,
        "exclude_top_3_roi_pct": (as_float(payout.get("exclude_top_3_roi")) or 0.0) * 100.0
        if payout.get("exclude_top_3_roi") is not None
        else None,
        "outlier_sensitive": payout.get("outlier_sensitive"),
        "skipped_roi_pct": (as_float(skipped.get("skipped_roi")) or 0.0) * 100.0
        if skipped.get("skipped_roi") is not None
        else None,
        "overlap_pct_of_d6_baseline": overlap.get("overlap_pct_of_baseline"),
        "n_tickets": block.get("n_tickets"),
        "bet_type_stake_share": block.get("bet_type_stake_share"),
        "v3_max_dd_pct_reference": v3_max_dd_pct,
        "diagnostic_note": "counterfactual only; not adoption",
    }


def _build_rebalanced_counterfactual(
    *,
    unified_doc: dict[str, object],
    preset_snapshots: list[dict[str, object]],
    win_plus_wide_block: dict[str, object],
    v3_max_dd_pct: float | None,
) -> dict[str, object]:
    """D6 を win+wide counterfactual に差し替えた 4 preset ポートフォリオ診断."""
    d6_row = _preset_row(unified_doc, "v31_d6")
    cf_roi = as_float(win_plus_wide_block.get("ticket_roi"))
    d6_bet = as_float(d6_row.get("total_bet")) if d6_row else None
    d6_return_new = (d6_bet * cf_roi) if d6_bet is not None and cf_roi is not None else None

    rebalanced_snapshots: list[dict[str, object]] = []
    for snap in preset_snapshots:
        if snap.get("preset_key") == "v31_d6" and cf_roi is not None:
            window_rois = _window_rois_pct(win_plus_wide_block)
            window_min = min(window_rois) if window_rois else None
            roi_pct = cf_roi * 100.0
            pr = as_float(win_plus_wide_block.get("purchase_rate_race"))
            pr_pct = pr * 100.0 if pr is not None else None
            gate = _build_gate_proxy(
                win_plus_wide_block,
                purchase_rate=pr,
                v3_max_dd_pct=v3_max_dd_pct,
            )
            rebalanced_snapshots.append(
                {
                    **snap,
                    "roi_pct": roi_pct,
                    "window_min_roi_pct": window_min,
                    "window_rois_pct": window_rois,
                    "purchase_rate_pct": pr_pct,
                    "total_return": d6_return_new,
                    "total_profit": (d6_return_new - d6_bet) if d6_return_new is not None and d6_bet else None,
                    "counterfactual_source": "N3_i5_win_plus_wide_sensitivity",
                    "d6_gate_proxy_passed": gate.get("proxy_all_passed"),
                    "gate_proxy": gate,
                }
            )
        else:
            rebalanced_snapshots.append(dict(snap))

    portfolio = _portfolio_summary(rebalanced_snapshots)
    d6_baseline_roi = _pct("roi", d6_row)
    cf_roi_pct = cf_roi * 100.0 if cf_roi is not None else None
    return {
        "scenario_key": "N3_i5_preset_rebalanced_counterfactual",
        "role": "counterfactual_portfolio",
        "available": cf_roi is not None,
        "d6_counterfactual_bet_type_mix": "win+wide (after_gate universe)",
        "d6_baseline_roi_pct": d6_baseline_roi,
        "d6_counterfactual_roi_pct": cf_roi_pct,
        "delta_vs_d6_baseline_pt": (cf_roi_pct - d6_baseline_roi)
        if cf_roi_pct is not None and d6_baseline_roi is not None
        else None,
        "portfolio_before": _portfolio_summary(preset_snapshots),
        "portfolio_after": portfolio,
        "presets_after_rebalance": rebalanced_snapshots,
        "gate_proxy_all_passed": as_dict(rebalanced_snapshots[-1].get("gate_proxy")).get("proxy_all_passed")
        if any(s.get("preset_key") == "v31_d6" for s in rebalanced_snapshots)
        else None,
        "note": "D6 slot only rebalanced; standard/v3/D3 unchanged · not adoption",
    }


def _build_no_l2_overlay_scenario(n2_doc: dict[str, object]) -> dict[str, object]:
    scenarios = as_dict(n2_doc.get("scenarios"))
    l2 = as_dict(scenarios.get("N2_D6_i5_L2_overlay"))
    p1 = as_dict(scenarios.get("N2_D6_i5_P1_wide_top3_overlay"))
    baseline = as_dict(scenarios.get("N2_D6_i5_baseline"))
    baseline_roi = as_float(baseline.get("ticket_roi"))
    l2_roi = as_float(l2.get("ticket_roi"))
    p1_roi = as_float(p1.get("ticket_roi"))
    skipped = as_dict(l2.get("skipped_opportunity"))
    return {
        "scenario_key": "N3_i5_no_l2_overlay",
        "role": "n2_conclusion_fixed",
        "available": True,
        "l2_overlay_rejected": True,
        "p1_overlay_rejected": True,
        "reference_n2_verdict": n2_doc.get("n2_verdict"),
        "d6_baseline_roi_pct": baseline_roi * 100.0 if baseline_roi is not None else None,
        "l2_overlay_roi_pct": l2_roi * 100.0 if l2_roi is not None else None,
        "p1_overlay_roi_pct": p1_roi * 100.0 if p1_roi is not None else None,
        "l2_delta_vs_baseline_pt": ((l2_roi - baseline_roi) * 100.0)
        if l2_roi is not None and baseline_roi is not None
        else None,
        "l2_skipped_roi_pct": (as_float(skipped.get("skipped_roi")) or 0.0) * 100.0
        if skipped.get("skipped_roi") is not None
        else None,
        "phase_m_l2_slice_unchanged": True,
        "note": "L2/P1 excluded from N3 mainline; Phase M shadow-run definition unchanged",
    }


def build_n3_scenarios(
    *,
    unified_doc: dict[str, object],
    i5_doc: dict[str, object],
    n2_doc: dict[str, object],
    v3_max_dd_pct: float | None,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    """N3 scenario 群を構築する."""
    preset_snapshots = [_build_preset_snapshot(unified_doc, key, v3_max_dd_pct=v3_max_dd_pct) for key in PRESET_KEYS]
    portfolio = _portfolio_summary(preset_snapshots)
    gate_ref = as_dict(i5_doc.get("gate"))
    d6_snapshot = next(s for s in preset_snapshots if s.get("preset_key") == "v31_d6")

    n2_scenarios = as_dict(n2_doc.get("scenarios"))
    win_only = as_dict(n2_scenarios.get("N2_D6_i5_win_only"))
    win_plus_wide = as_dict(n2_scenarios.get("N2_D6_i5_win_plus_wide"))
    d6_funnel_baseline = as_dict(n2_scenarios.get("N2_D6_i5_baseline"))

    scenarios: dict[str, object] = {
        "N3_i5_current_4preset": {
            "scenario_key": "N3_i5_current_4preset",
            "role": "baseline",
            "available": True,
            "presets": preset_snapshots,
            "portfolio": portfolio,
            "d6_gate_all_passed": gate_ref.get("all_passed"),
            "d6_gate": gate_ref,
        },
        "N3_i5_d6_baseline_only": {
            "scenario_key": "N3_i5_d6_baseline_only",
            "role": "d6_reference",
            "available": True,
            **d6_snapshot,
            "funnel_ticket_roi_pct": (as_float(d6_funnel_baseline.get("ticket_roi")) or 0.0) * 100.0
            if d6_funnel_baseline.get("ticket_roi") is not None
            else None,
            "source": "I5 unified v31_d6 + N2 funnel purchased cross-check",
        },
        "N3_i5_win_focus_sensitivity": _n2_block_to_d6_counterfactual(
            win_only,
            scenario_key="N3_i5_win_focus_sensitivity",
            role="sensitivity",
            sensitivity_only=True,
            v3_max_dd_pct=v3_max_dd_pct,
        ),
        "N3_i5_win_plus_wide_sensitivity": _n2_block_to_d6_counterfactual(
            win_plus_wide,
            scenario_key="N3_i5_win_plus_wide_sensitivity",
            role="sensitivity",
            sensitivity_only=True,
            v3_max_dd_pct=v3_max_dd_pct,
        ),
        "N3_i5_no_l2_overlay": _build_no_l2_overlay_scenario(n2_doc),
        "N3_i5_preset_rebalanced_counterfactual": _build_rebalanced_counterfactual(
            unified_doc=unified_doc,
            preset_snapshots=preset_snapshots,
            win_plus_wide_block=win_plus_wide,
            v3_max_dd_pct=v3_max_dd_pct,
        ),
    }
    return scenarios, preset_snapshots


def _comparison_row(scenario_key: str, block: dict[str, object]) -> dict[str, object]:
    if scenario_key == "N3_i5_current_4preset":
        d6 = next(
            (p for p in as_list(block.get("presets")) if as_dict(p).get("preset_key") == "v31_d6"),
            {},
        )
        d6_item = as_dict(d6)
        return {
            "scenario_key": scenario_key,
            "role": block.get("role"),
            "d6_roi_pct": d6_item.get("roi_pct"),
            "window_min_roi_pct": d6_item.get("window_min_roi_pct"),
            "purchase_rate_pct": d6_item.get("purchase_rate_pct"),
            "portfolio_roi_pct": as_dict(block.get("portfolio")).get("portfolio_roi_pct"),
            "gate_proxy_all_passed": d6_item.get("d6_gate_proxy_passed"),
            "sensitivity_only": False,
        }
    if scenario_key == "N3_i5_preset_rebalanced_counterfactual":
        after = as_dict(block.get("portfolio_after"))
        return {
            "scenario_key": scenario_key,
            "role": block.get("role"),
            "d6_roi_pct": block.get("d6_counterfactual_roi_pct"),
            "window_min_roi_pct": None,
            "purchase_rate_pct": None,
            "portfolio_roi_pct": after.get("portfolio_roi_pct"),
            "gate_proxy_all_passed": block.get("gate_proxy_all_passed"),
            "sensitivity_only": False,
        }
    if scenario_key == "N3_i5_d6_baseline_only":
        return {
            "scenario_key": scenario_key,
            "role": block.get("role"),
            "d6_roi_pct": block.get("roi_pct"),
            "window_min_roi_pct": block.get("window_min_roi_pct"),
            "purchase_rate_pct": block.get("purchase_rate_pct"),
            "portfolio_roi_pct": None,
            "gate_proxy_all_passed": block.get("d6_gate_proxy_passed"),
            "sensitivity_only": False,
        }
    return {
        "scenario_key": scenario_key,
        "role": block.get("role"),
        "d6_roi_pct": block.get("ticket_roi_pct") or block.get("d6_baseline_roi_pct"),
        "window_min_roi_pct": block.get("window_min_roi_pct"),
        "purchase_rate_pct": (as_float(block.get("purchase_rate_race")) or 0.0) * 100.0
        if block.get("purchase_rate_race") is not None
        else block.get("purchase_rate_pct"),
        "portfolio_roi_pct": None,
        "gate_proxy_all_passed": block.get("gate_proxy_all_passed") or block.get("d6_gate_proxy_passed"),
        "sensitivity_only": block.get("sensitivity_only", False),
    }


def resolve_n3_verdict(
    scenarios: dict[str, object],
    *,
    n2_fixed: dict[str, object],
) -> tuple[N3Verdict, str]:
    """N3 診断 verdict (N4 前段 · adoption ではない)."""
    win_focus = as_dict(scenarios.get("N3_i5_win_focus_sensitivity"))
    win_gate = as_dict(win_focus.get("gate_proxy"))
    win_roi = as_float(win_focus.get("ticket_roi_pct"))
    win_window_min = as_float(win_focus.get("window_min_roi_pct"))
    win_gate_pass = win_gate.get("proxy_all_passed") is True

    candidate_keys = (
        "N3_i5_win_focus_sensitivity",
        "N3_i5_win_plus_wide_sensitivity",
        "N3_i5_preset_rebalanced_counterfactual",
    )
    for key in candidate_keys:
        block = as_dict(scenarios.get(key))
        if block.get("gate_proxy_all_passed") is True:
            reason = f"{key}: D6 gate proxy all passed — N4 候補として再評価可 (adoption ではない)"
            return "strategy_counterfactual_pass_candidate_found", reason

    if win_roi is not None and win_roi >= 100.0 and not win_gate_pass:
        reason = (
            f"win_focus ROI {win_roi:.1f}% >= 100% だが gate proxy False "
            f"(window min {win_window_min}% < {D6_WINDOW_ROI_MINIMUM_PCT}% 等). "
            "単独採用不可 · sensitivity only."
        )
        return "win_focus_signal_found_but_gate_unmet", reason

    l2_rejected = n2_fixed.get("l2_overlay_rejected_for_d6_remediation") is True
    reason = (
        "4 preset counterfactual に D6 gate PASS 候補なし. "
        f"L2/P1 rejected={l2_rejected}. "
        "Next: N4 D6 gate re-evaluation."
    )
    return "strategy_counterfactual_insufficient", reason


def build_n3_strategy_backtest_artifact(
    *,
    i5_json_path: Path = DEFAULT_I5_JSON,
    n2_json_path: Path = DEFAULT_N2_JSON,
    json_path: Path = DEFAULT_JSON,
) -> N3StrategyBacktestArtifact:
    """N3 strategy backtest artifact を構築し JSON に保存する."""
    if not i5_json_path.is_file():
        msg = f"I5 JSON が存在しない: {i5_json_path}"
        raise FileNotFoundError(msg)
    if not n2_json_path.is_file():
        msg = f"N2 JSON が存在しない (N2 完走が前提): {n2_json_path}"
        raise FileNotFoundError(msg)

    i5_doc = _load_json(i5_json_path)
    n2_doc = _load_json(n2_json_path)
    unified_path = Path(str(i5_doc.get("unified_json", "")))
    if not unified_path.is_file():
        msg = f"I5 unified JSON が存在しない: {unified_path}"
        raise FileNotFoundError(msg)
    unified_doc = _load_json(unified_path)

    v3_ref = _load_v3_reference(i5_json_path=i5_json_path)
    v3_max_dd = as_float(v3_ref.get("max_drawdown_pct"))

    scenarios, preset_snapshots = build_n3_scenarios(
        unified_doc=unified_doc,
        i5_doc=i5_doc,
        n2_doc=n2_doc,
        v3_max_dd_pct=v3_max_dd,
    )
    comparison = [_comparison_row(key, as_dict(scenarios[key])) for key in SCENARIO_KEYS]
    n3_verdict, rationale = resolve_n3_verdict(scenarios, n2_fixed=N2_FIXED_CONCLUSION)

    judgment = as_dict(i5_doc.get("judgment"))
    gate_ref = load_d6_gate_reference(i5_json_path=i5_json_path)
    gate_ref["d6_gate_all_passed"] = bool(judgment.get("d6_gate_all_passed", gate_ref.get("d6_gate_all_passed")))

    artifact: N3StrategyBacktestArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "analysis_phase": ANALYSIS_PHASE,
        "source_phase": SOURCE_PHASE,
        "input_oof": INPUT_OOF,
        "plan_ref": "docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md",
        "n2_fixed_conclusion": N2_FIXED_CONCLUSION,
        "n2_reference_json": str(n2_json_path),
        "i5_reference_json": str(i5_json_path),
        "unified_json": str(unified_path),
        "d6_gate_reference": gate_ref,
        "v3_reference": v3_ref,
        "scenarios": scenarios,
        "comparison": comparison,
        "preset_snapshots": preset_snapshots,
        "n3_verdict": n3_verdict,
        "verdict_rationale": rationale,
        "diagnostic_only": True,
        "next_step": "N4 D6 gate re-evaluation → E5 可否",
        "prohibition": [
            "本番 TOML 変更",
            "portfolio 差替",
            "gate 閾値採用",
            "selector 採用",
            "券種構成本番変更",
            "実購入ロジック変更",
            "adoption 判定",
            "Phase M L2 slice 定義変更",
        ],
    }
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return artifact


def render_layer1_t6_n3_strategy_backtest_markdown(artifact: N3StrategyBacktestArtifact) -> str:
    """N3 evidence Markdown を生成する."""
    n2_fixed = as_dict(artifact.get("n2_fixed_conclusion"))
    gate_ref = as_dict(artifact.get("d6_gate_reference"))
    lines = [
        "# Phase N3: I5 integrated 4-preset strategy counterfactual",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- source_phase: `{artifact.get('source_phase')}`",
        f"- analysis_phase: `{artifact.get('analysis_phase')}`",
        f"- input_oof: `{artifact.get('input_oof')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- n3_verdict: `{artifact.get('n3_verdict')}`",
        f"- diagnostic_only: `{artifact.get('diagnostic_only')}`",
        "",
        "## 1. N2 fixed conclusion (N3 premise)",
        "",
        f"- L2/P1 rejected for D6 remediation: `{n2_fixed.get('l2_overlay_rejected_for_d6_remediation')}`",
        f"- win-only sensitivity only: `{n2_fixed.get('win_only_sensitivity_only')}`",
        f"- Phase M L2 slice unchanged: `{n2_fixed.get('phase_m_l2_slice_unchanged')}`",
        f"- summary: {n2_fixed.get('summary')}",
        "",
        "## 2. I5 4-preset snapshot (current)",
        "",
        "| preset | ROI | window min | purchase rate | max DD | D6 gate proxy |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for snap in artifact.get("preset_snapshots", []):
        item = as_dict(snap)
        pr = as_float(item.get("purchase_rate_pct"))
        lines.append(
            f"| {item.get('label')} | {as_float(item.get('roi_pct')):.1f}% | "
            f"{as_float(item.get('window_min_roi_pct')):.1f}% | {pr:.1f}% | "
            f"{as_float(item.get('max_drawdown_pct')):.1f}% | "
            f"`{item.get('d6_gate_proxy_passed')}` |"
        )

    current = as_dict(as_dict(artifact.get("scenarios")).get("N3_i5_current_4preset"))
    portfolio = as_dict(current.get("portfolio"))
    lines.extend(
        [
            "",
            f"- portfolio ROI (4 preset sum): **{as_float(portfolio.get('portfolio_roi_pct')):.1f}%**",
            f"- preset ROI spread: {as_float(portfolio.get('preset_roi_spread_pt')):.1f}pt",
            "",
            "## 3. D6 gate reference (I5 fixed)",
            "",
            "| metric | value |",
            "| --- | ---: |",
            f"| D6 ROI | {as_float(gate_ref.get('d6_roi_pct')):.1f}% |",
            f"| window min ROI | {as_float(gate_ref.get('d6_window_min_roi_pct')):.1f}% |",
            f"| gate all passed | `{gate_ref.get('d6_gate_all_passed')}` |",
            "",
            "## 4. Scenario comparison",
            "",
            "| scenario | role | D6/cf ROI | window min | purchase rate | gate proxy | sensitivity |",
            "| --- | --- | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for row in artifact.get("comparison", []):
        item = as_dict(row)
        pr = item.get("purchase_rate_pct")
        pr_fmt = f"{as_float(pr):.1f}%" if pr is not None else "-"
        wm = item.get("window_min_roi_pct")
        wm_fmt = f"{as_float(wm):.1f}%" if wm is not None else "-"
        lines.append(
            f"| {item.get('scenario_key')} | {item.get('role')} | "
            f"{as_float(item.get('d6_roi_pct')):.1f}% | {wm_fmt} | {pr_fmt} | "
            f"`{item.get('gate_proxy_all_passed')}` | `{item.get('sensitivity_only')}` |"
        )

    rebalanced = as_dict(as_dict(artifact.get("scenarios")).get("N3_i5_preset_rebalanced_counterfactual"))
    port_after = as_dict(rebalanced.get("portfolio_after"))
    lines.extend(
        [
            "",
            "## 5. Preset rebalanced counterfactual (D6 → win+wide)",
            "",
            f"- D6 baseline ROI: {as_float(rebalanced.get('d6_baseline_roi_pct')):.1f}%",
            f"- D6 counterfactual ROI: {as_float(rebalanced.get('d6_counterfactual_roi_pct')):.1f}%",
            f"- delta: {as_float(rebalanced.get('delta_vs_d6_baseline_pt')):+.1f}pt",
            f"- portfolio ROI after rebalance: {as_float(port_after.get('portfolio_roi_pct')):.1f}%",
            "",
            "## 6. No L2 overlay (N2 fixed)",
            "",
        ]
    )
    no_l2 = as_dict(as_dict(artifact.get("scenarios")).get("N3_i5_no_l2_overlay"))
    lines.extend(
        [
            f"- L2 overlay ROI: {as_float(no_l2.get('l2_overlay_roi_pct')):.1f}% "
            f"(delta {as_float(no_l2.get('l2_delta_vs_baseline_pt')):+.1f}pt vs D6 baseline)",
            f"- P1 overlay ROI: {as_float(no_l2.get('p1_overlay_roi_pct')):.1f}%",
            f"- L2 skipped ROI: {as_float(no_l2.get('l2_skipped_roi_pct')):.1f}%",
            "",
            "## 7. Verdict",
            "",
            f"- n3_verdict: `{artifact.get('n3_verdict')}`",
            f"- rationale: {artifact.get('verdict_rationale')}",
            "",
            "## 8. Prohibition / next step",
            "",
            f"- next_step: {artifact.get('next_step')}",
            "- No production TOML change.",
            "- No portfolio replacement.",
            "- No gate threshold adoption.",
            "- No purchase logic change.",
            "- Phase M L2 slice definition unchanged.",
            "",
        ]
    )
    for item in artifact.get("prohibition", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
