"""Phase L: production-like shadow run 評価フレーム (adoption ではない)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import _summarize_simulation_tickets
from vanguard.analysis.t6_native_ev_bet_type_native_score import collect_j3_ticket_frame, prepare_ev_redesign_pool
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    prepare_exacta_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_exacta_score_deepdive import (
    select_top_k_per_race as select_exacta_top_k,
)
from vanguard.analysis.t6_native_ev_prototype_basket_diagnostic import (
    EXACTA_SCORE_REF,
    WIDE_CORE_STRUCTURES,
    WIDE_SCORE_REF,
    _filter_exacta_constrained,
    evaluate_prototype_slice,
)
from vanguard.analysis.t6_native_ev_prototype_shadow_diagnostic import (
    PHASE_K_FROZEN_CONCLUSION,
    _bet_type_contribution,
    build_k_scenario_frames,
)
from vanguard.analysis.t6_native_ev_quinella_score_deepdive import prepare_quinella_deepdive_frame
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    prepare_wide_deepdive_frame,
)
from vanguard.analysis.t6_native_ev_wide_score_deepdive import (
    select_top_k_per_race as select_wide_top_k,
)

APPROACH = "t6_native_ev_production_shadow_run_design"
APPROACH_VERSION = "t6_native_ev_production_shadow_run_design_v2"

DEFAULT_JSON = Path("artifacts/monitoring/t6_native_ev_production_shadow_run_design_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/t6_native_ev_production_shadow_run_design_20260603.md")

DISCLAIMER_JA = "本診断は adoption / 本番投入ではない。gate・券種構成・stake sizing・実購入ロジックは変更していない。"
DISCLAIMER_EN = (
    "This is not adoption. This is not production activation. "
    "This does not change gate, bet composition, stake sizing, or purchase logic."
)

PRIMARY_SCENARIOS: tuple[str, ...] = (
    "L0_baseline_shadow",
    "L1_wide_core_top3_shadow",
    "L2_combined_conservative_shadow",
)

SENSITIVITY_SCENARIOS: tuple[str, ...] = ("L3_wide_core_top1_sensitivity",)

ALL_SCENARIOS: tuple[str, ...] = PRIMARY_SCENARIOS + SENSITIVITY_SCENARIOS

K_TO_L_SCENARIO_MAP: dict[str, str] = {
    "K0_baseline": "L0_baseline_shadow",
    "K1_wide_core_top3": "L1_wide_core_top3_shadow",
    "K2_combined_conservative": "L2_combined_conservative_shadow",
    "K3_wide_core_top1": "L3_wide_core_top1_sensitivity",
}

L02_REQUIRED_METRIC_KEYS: frozenset[str] = frozenset(
    {
        "ticket_roi",
        "race_mean_recovery_rate",
        "race_mean_profit_rate",
        "hit_rate",
        "n_tickets",
        "n_races",
        "tickets_per_race",
        "stake_utilization",
        "drawdown",
        "rolling_roi",
        "skipped_opportunity",
        "bet_type_contribution",
        "payout_sensitivity",
        "by_window",
    }
)

# L0.2 sanity 閾値 (slice / verdict 閾値は変更しない)
L02_WORST_ROLLING_ROI_FLOOR = 0.10
L02_L2_WIDE_PROFIT_SHARE_MAX = 0.70
L02_WINDOW_ROI_SPREAD_MAX = 0.15
L02_SKIPPED_DELTA_MIN = 0.0

SCENARIO_ROLE: dict[str, str] = {
    "L0_baseline_shadow": "baseline",
    "L1_wide_core_top3_shadow": "comparator",
    "L2_combined_conservative_shadow": "primary",
    "L3_wide_core_top1_sensitivity": "sensitivity",
}

# 1 ticket = 1 unit の固定仮想 race budget (stake sizing 最適化は Non-goal)
SCENARIO_RACE_BUDGET_UNITS: dict[str, int] = {
    "L0_baseline_shadow": 12,
    "L1_wide_core_top3_shadow": 3,
    "L2_combined_conservative_shadow": 5,
    "L3_wide_core_top1_sensitivity": 1,
}

ROLLING_RACE_WINDOWS: tuple[int, ...] = (50, 100, 250)


class LShadowRunDesignArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    disclaimer_ja: str
    disclaimer_en: str
    phase_k_frozen_conclusion: dict[str, object]
    run_metadata: dict[str, object]
    l02_full_bt: dict[str, object]
    scenarios: dict[str, object]
    comparison_table: list[dict[str, object]]
    prohibition: list[str]


def _check_item(check_id: str, passed: bool, detail: object) -> dict[str, object]:
    return {"check_id": check_id, "passed": passed, "detail": detail}


def verify_k_slice_reproduction(ticket_frame: pd.DataFrame) -> dict[str, object]:
    """L scenario が K と同一 slice 定義か n_tickets / ROI で確認する."""
    k_frames = build_k_scenario_frames(ticket_frame)
    l_frames, _ = build_l_scenario_frames(ticket_frame)
    rows: list[dict[str, object]] = []
    all_match = True
    for k_id, l_id in K_TO_L_SCENARIO_MAP.items():
        k_df = k_frames[k_id]
        l_df = l_frames[l_id]
        k_n = len(k_df)
        l_n = len(l_df)
        k_roi = _ticket_roi(k_df)
        l_roi = _ticket_roi(l_df)
        n_match = k_n == l_n
        roi_match = k_roi is not None and l_roi is not None and abs(k_roi - l_roi) < 1e-9
        matched = n_match and roi_match
        all_match = all_match and matched
        rows.append(
            {
                "k_scenario": k_id,
                "l_scenario": l_id,
                "k_n_tickets": k_n,
                "l_n_tickets": l_n,
                "k_ticket_roi": k_roi,
                "l_ticket_roi": l_roi,
                "matched": matched,
            }
        )
    return {"available": True, "all_matched": all_match, "pairs": rows}


def _scenario_block(artifact: dict[str, object], scenario_id: str) -> dict[str, object]:
    return as_dict(as_dict(artifact.get("scenarios")).get(scenario_id))


def _wide_profit_share(block: dict[str, object]) -> float | None:
    contrib = as_dict(block.get("bet_type_contribution"))
    if not contrib.get("available"):
        return None
    for row in as_list(contrib.get("by_bet_type")):
        item = as_dict(row)
        if item.get("bet_type") == "wide":
            return as_float(item.get("profit_share"))
    return None


def run_l02_full_bt_sanity_check(
    artifact: dict[str, object],
    *,
    ticket_frame: pd.DataFrame,
    max_races_per_window: int,
) -> dict[str, object]:
    """L0.2 フル BT 正式証跡の sanity check (adoption 判定は出さない)."""
    checks: list[dict[str, object]] = []
    scenarios = as_dict(artifact.get("scenarios"))

    full_bt = max_races_per_window == 0
    checks.append(
        _check_item(
            "full_bt_mode",
            full_bt,
            {"max_races_per_window": max_races_per_window, "n_tickets_in_frame": len(ticket_frame)},
        )
    )

    disclaimer_ok = bool(artifact.get("disclaimer_en")) and bool(artifact.get("disclaimer_ja"))
    checks.append(_check_item("disclaimer_present", disclaimer_ok, {"en": bool(artifact.get("disclaimer_en"))}))

    forbidden = ("adoption_verdict", "production_activation", "shadow_verdict")
    has_forbidden = (
        any(key in as_dict(scenarios.get(sid)) for sid in ALL_SCENARIOS for key in forbidden)
        or artifact.get("adoption") == "approved"
    )
    checks.append(_check_item("no_adoption_verdict", not has_forbidden, {"scanned_keys": list(forbidden)}))

    schema_ok = True
    schema_missing: dict[str, list[str]] = {}
    for sid in ALL_SCENARIOS:
        block = _scenario_block(artifact, sid)
        if not block.get("available"):
            schema_ok = False
            schema_missing[sid] = ["available"]
            continue
        missing = sorted(L02_REQUIRED_METRIC_KEYS - set(block.keys()))
        if missing:
            schema_ok = False
            schema_missing[sid] = missing
    checks.append(_check_item("schema_completeness", schema_ok, schema_missing or "ok"))

    slice_check = verify_k_slice_reproduction(ticket_frame)
    checks.append(
        _check_item(
            "k_slice_reproduction",
            slice_check.get("all_matched") is True,
            slice_check.get("pairs"),
        )
    )

    l0 = _scenario_block(artifact, "L0_baseline_shadow")
    l1 = _scenario_block(artifact, "L1_wide_core_top3_shadow")
    l2 = _scenario_block(artifact, "L2_combined_conservative_shadow")

    l1_delta = as_float(l1.get("roi_delta_vs_baseline"))
    l2_delta = as_float(l2.get("roi_delta_vs_baseline"))
    checks.append(
        _check_item(
            "l1_roi_improvement_vs_l0",
            l1_delta is not None and l1_delta > 0,
            {"roi_delta_vs_baseline": l1_delta},
        )
    )
    checks.append(
        _check_item(
            "l2_roi_improvement_vs_l0",
            l2_delta is not None and l2_delta > 0,
            {"roi_delta_vs_baseline": l2_delta},
        )
    )

    l0_dd = as_float(as_dict(l0.get("drawdown")).get("max_drawdown"))
    l1_dd = as_float(as_dict(l1.get("drawdown")).get("max_drawdown"))
    l2_dd = as_float(as_dict(l2.get("drawdown")).get("max_drawdown"))
    checks.append(
        _check_item(
            "l1_drawdown_not_worse_than_l0",
            l0_dd is not None and l1_dd is not None and l1_dd >= l0_dd,
            {"l0_max_drawdown": l0_dd, "l1_max_drawdown": l1_dd},
        )
    )
    checks.append(
        _check_item(
            "l2_drawdown_not_worse_than_l0",
            l0_dd is not None and l2_dd is not None and l2_dd >= l0_dd,
            {"l0_max_drawdown": l0_dd, "l2_max_drawdown": l2_dd},
        )
    )

    l2_wide_share = _wide_profit_share(l2)
    checks.append(
        _check_item(
            "l2_wide_not_dominating",
            l2_wide_share is not None and l2_wide_share <= L02_L2_WIDE_PROFIT_SHARE_MAX,
            {"wide_profit_share": l2_wide_share, "max_allowed": L02_L2_WIDE_PROFIT_SHARE_MAX},
        )
    )

    for sid, check_id in (
        ("L1_wide_core_top3_shadow", "l1_skipped_not_inverted"),
        ("L2_combined_conservative_shadow", "l2_skipped_not_inverted"),
    ):
        skipped = as_dict(_scenario_block(artifact, sid).get("skipped_opportunity"))
        delta = as_float(skipped.get("selected_minus_skipped"))
        checks.append(
            _check_item(
                check_id,
                delta is not None and delta >= L02_SKIPPED_DELTA_MIN,
                {"selected_minus_skipped": delta},
            )
        )

    rolling_ok = True
    rolling_detail: dict[str, object] = {}
    for sid in PRIMARY_SCENARIOS:
        if sid == "L0_baseline_shadow":
            continue
        worst = as_float(as_dict(_scenario_block(artifact, sid).get("drawdown")).get("worst_rolling_roi"))
        ok = worst is not None and worst >= L02_WORST_ROLLING_ROI_FLOOR
        rolling_detail[sid] = {"worst_rolling_roi": worst, "floor": L02_WORST_ROLLING_ROI_FLOOR, "passed": ok}
        rolling_ok = rolling_ok and ok
    checks.append(_check_item("rolling_roi_no_extreme_collapse", rolling_ok, rolling_detail))

    window_ok = True
    window_detail: dict[str, object] = {}
    for sid in ("L1_wide_core_top3_shadow", "L2_combined_conservative_shadow"):
        spread = as_float(as_dict(_scenario_block(artifact, sid).get("by_window")).get("roi_spread_across_windows"))
        ok = spread is not None and spread <= L02_WINDOW_ROI_SPREAD_MAX
        window_detail[sid] = {"roi_spread_across_windows": spread, "max_allowed": L02_WINDOW_ROI_SPREAD_MAX}
        window_ok = window_ok and ok
    checks.append(_check_item("window_roi_spread_acceptable", window_ok, window_detail))

    passed_all = all(as_dict(c).get("passed") is True for c in checks)
    return {
        "available": True,
        "run_mode": "full_bt" if full_bt else "sampled",
        "max_races_per_window": max_races_per_window,
        "checks": checks,
        "passed_count": sum(1 for c in checks if as_dict(c).get("passed") is True),
        "total_checks": len(checks),
        "l02_complete": passed_all,
        "note": "diagnostic only; l02_complete does not mean adoption",
    }


def _ensure_ticket_uid(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "_ticket_uid" not in out.columns:
        out["_ticket_uid"] = np.arange(len(out), dtype=np.int64)
    return out


def build_l_scenario_frames(
    ticket_frame: pd.DataFrame,
) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """L0〜L3 の selected / universe DataFrame を構築する (K1/K2 slice 定義を踏襲)."""
    work = _ensure_ticket_uid(ticket_frame)
    wide_df = prepare_wide_deepdive_frame(pd.DataFrame(), ticket_frame=work)
    exacta_df = prepare_exacta_deepdive_frame(pd.DataFrame(), ticket_frame=work)
    quin_df = prepare_quinella_deepdive_frame(pd.DataFrame(), ticket_frame=work)

    wide_core = wide_df[wide_df["wide_structure"].isin(WIDE_CORE_STRUCTURES)].copy()
    quin_fav_fav = quin_df[quin_df["pair_structure"] == "fav+fav"].copy()
    exacta_constrained = _filter_exacta_constrained(exacta_df)
    exacta_top1 = select_exacta_top_k(exacta_constrained, EXACTA_SCORE_REF, 1)
    wide_top1 = select_wide_top_k(wide_core, WIDE_SCORE_REF, 1)
    wide_top3 = select_wide_top_k(wide_core, WIDE_SCORE_REF, 3)
    combined_top3 = pd.concat([wide_top3, quin_fav_fav, exacta_top1], ignore_index=True)
    l2_universe = pd.concat([wide_core, quin_fav_fav, exacta_constrained], ignore_index=True)

    selected = {
        "L0_baseline_shadow": work.copy(),
        "L1_wide_core_top3_shadow": wide_top3,
        "L2_combined_conservative_shadow": combined_top3,
        "L3_wide_core_top1_sensitivity": wide_top1,
    }
    universe = {
        "L0_baseline_shadow": work.copy(),
        "L1_wide_core_top3_shadow": wide_core,
        "L2_combined_conservative_shadow": l2_universe,
        "L3_wide_core_top1_sensitivity": wide_core,
    }
    return selected, universe


def _ordered_race_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty or "race_id" not in df.columns:
        return pd.DataFrame(columns=["race_id", "race_date", "profit", "bet_units"])
    work = df.copy()
    profit = pd.to_numeric(work["profit"], errors="coerce").fillna(0.0)
    if "bet_amount" in work.columns:
        bet = pd.to_numeric(work["bet_amount"], errors="coerce").replace(0, np.nan)
        work["_profit_unit"] = (profit / bet).fillna(0.0)
    else:
        work["_profit_unit"] = profit
    race = (
        work.groupby("race_id", observed=True)
        .agg(
            profit=("_profit_unit", "sum"),
            bet_units=("_profit_unit", "size"),
            **({"race_date": ("race_date", "first")} if "race_date" in work.columns else {}),
        )
        .reset_index()
    )
    sort_cols = ["race_date", "race_id"] if "race_date" in race.columns else ["race_id"]
    return race.sort_values(sort_cols, na_position="last").reset_index(drop=True)


def _max_consecutive_true(mask: pd.Series) -> int:
    if mask.empty:
        return 0
    groups = (mask != mask.shift(fill_value=False)).cumsum()
    streaks = mask.groupby(groups, observed=True).sum()
    return int(streaks.max()) if not streaks.empty else 0


def _stake_utilization(df: pd.DataFrame, *, scenario_id: str) -> dict[str, object]:
    if df.empty or "race_id" not in df.columns:
        return {"available": False, "reason": "empty"}
    budget = SCENARIO_RACE_BUDGET_UNITS.get(scenario_id, 1)
    per_race = df.groupby("race_id", observed=True).size()
    utilization = (per_race / budget).clip(upper=1.0)
    return {
        "available": True,
        "unit_per_ticket": 1,
        "race_budget_units": budget,
        "mean_stake_utilization": float(utilization.mean()),
        "median_stake_utilization": float(utilization.median()),
        "races_over_budget": int((per_race > budget).sum()),
    }


def _drawdown_metrics(df: pd.DataFrame) -> dict[str, object]:
    race = _ordered_race_frame(df)
    if race.empty:
        return {"available": False, "reason": "empty"}
    profits = race["profit"].astype(float)
    bet_units = race["bet_units"].astype(float)
    cumulative_profit = float(profits.cumsum().iloc[-1])
    cum = profits.cumsum()
    peak = cum.cummax()
    drawdown_units = float((cum - peak).min())
    peak_units = float(peak.max())
    total_units = float(bet_units.sum())
    if peak_units > 1e-9:
        max_drawdown = drawdown_units / peak_units
    elif total_units > 0:
        max_drawdown = drawdown_units / total_units
    else:
        max_drawdown = 0.0
    losing_races = profits < 0
    max_losing_streak = _max_consecutive_true(losing_races)
    return {
        "available": True,
        "n_races_ordered": len(race),
        "cumulative_profit_units": cumulative_profit,
        "max_drawdown": max_drawdown,
        "max_drawdown_units": drawdown_units,
        "max_losing_streak_races": max_losing_streak,
    }


def _rolling_race_roi(race: pd.DataFrame, window: int) -> dict[str, object]:
    if race.empty:
        return {"available": False, "window": window, "reason": "empty"}
    if len(race) < window:
        return {"available": False, "window": window, "reason": "insufficient_sample", "n_races": len(race)}
    profits = race["profit"].astype(float).to_numpy()
    bet_units = race["bet_units"].astype(float).to_numpy()
    rolling_rois: list[float] = []
    for end in range(window, len(profits) + 1):
        start = end - window
        chunk_profit = float(profits[start:end].sum())
        chunk_bet = float(bet_units[start:end].sum())
        if chunk_bet <= 0:
            continue
        rolling_rois.append((chunk_bet + chunk_profit) / chunk_bet)
    if not rolling_rois:
        return {"available": False, "window": window, "reason": "no_bets_in_windows"}
    return {
        "available": True,
        "window": window,
        "worst_rolling_roi": float(min(rolling_rois)),
        "latest_rolling_roi": float(rolling_rois[-1]),
    }


def _rolling_roi_metrics(df: pd.DataFrame) -> dict[str, object]:
    race = _ordered_race_frame(df)
    if race.empty:
        return {"available": False, "reason": "empty"}
    by_window: dict[str, object] = {}
    worst_values: list[float] = []
    for window in ROLLING_RACE_WINDOWS:
        block = _rolling_race_roi(race, window)
        by_window[f"rolling_{window}_races"] = block
        if block.get("available"):
            worst_val = as_float(block.get("worst_rolling_roi"))
            if worst_val is not None:
                worst_values.append(worst_val)
    return {
        "available": True,
        "by_window_size": by_window,
        "worst_rolling_roi": float(min(worst_values)) if worst_values else None,
    }


def _ticket_roi(df: pd.DataFrame) -> float | None:
    if df.empty:
        return None
    summary = _summarize_simulation_tickets(df)
    return float(summary["roi"])


def _skipped_opportunity(selected: pd.DataFrame, universe: pd.DataFrame) -> dict[str, object]:
    if universe.empty:
        return {"available": False, "reason": "empty_universe"}
    if selected.empty:
        skipped = universe
    elif "_ticket_uid" in selected.columns and "_ticket_uid" in universe.columns:
        skipped = universe[~universe["_ticket_uid"].isin(selected["_ticket_uid"])].copy()
    else:
        return {"available": False, "reason": "missing_ticket_uid"}
    selected_roi = _ticket_roi(selected)
    skipped_roi = _ticket_roi(skipped)
    delta = (selected_roi - skipped_roi) if selected_roi is not None and skipped_roi is not None else None
    return {
        "available": True,
        "selected_roi": selected_roi,
        "skipped_roi": skipped_roi,
        "selected_minus_skipped": delta,
        "n_selected": len(selected),
        "n_skipped": len(skipped),
        "note": "diagnostic only; high skipped_roi does not auto-reject scenario",
    }


def _analyze_by_window(df: pd.DataFrame, *, scenario_id: str) -> dict[str, object]:
    if df.empty or "window" not in df.columns:
        return {"available": False, "reason": "missing_window"}
    rows: list[dict[str, object]] = []
    for window, grp in df.groupby("window", observed=True):
        core = evaluate_prototype_slice(
            grp,
            prototype_id=scenario_id,
            variant_id=str(window),
            bet_types=sorted(grp["bet_type"].astype(str).unique().tolist()),
        )
        rows.append({"window": str(window), **core})
    rois = [as_float(as_dict(r).get("ticket_roi")) for r in rows]
    rois_valid = [r for r in rois if r is not None]
    spread = (max(rois_valid) - min(rois_valid)) if len(rois_valid) >= 2 else 0.0
    return {"available": True, "by_window": rows, "roi_spread_across_windows": spread}


def evaluate_l_scenario(
    selected: pd.DataFrame,
    *,
    scenario_id: str,
    universe: pd.DataFrame,
    baseline_roi: float | None = None,
) -> dict[str, object]:
    """単一 L scenario の production-like 診断指標 (同一 schema)."""
    bet_types = sorted(selected["bet_type"].astype(str).unique().tolist()) if not selected.empty else []
    core = evaluate_prototype_slice(
        selected,
        prototype_id=scenario_id,
        variant_id=scenario_id,
        bet_types=bet_types,
        baseline_roi=baseline_roi,
    )
    if not core.get("available") and selected.empty:
        return {
            "available": False,
            "scenario_id": scenario_id,
            "scenario_role": SCENARIO_ROLE.get(scenario_id, "unknown"),
            "reason": "empty",
        }

    ticket_roi = as_float(core.get("ticket_roi"))
    roi_delta = (ticket_roi - baseline_roi) if ticket_roi is not None and baseline_roi is not None else None
    payout = as_dict(core.get("payout_sensitivity"))
    drawdown_block = _drawdown_metrics(selected)
    rolling_block = _rolling_roi_metrics(selected)
    worst_rolling = as_float(rolling_block.get("worst_rolling_roi"))
    if worst_rolling is None and drawdown_block.get("available"):
        drawdown_block = {**drawdown_block, "worst_rolling_roi": None}
    elif drawdown_block.get("available"):
        drawdown_block = {**drawdown_block, "worst_rolling_roi": worst_rolling}

    return {
        "available": True,
        "scenario_id": scenario_id,
        "scenario_role": SCENARIO_ROLE.get(scenario_id, "unknown"),
        "bet_types": bet_types,
        "ticket_roi": ticket_roi,
        "baseline_roi": baseline_roi,
        "roi_delta_vs_baseline": roi_delta,
        "hit_rate": core.get("hit_rate"),
        "n_tickets": core.get("n_tickets"),
        "n_races": core.get("n_races"),
        "tickets_per_race": core.get("tickets_per_race"),
        "race_mean_profit_rate": core.get("race_mean_profit_rate"),
        "race_mean_recovery_rate": core.get("race_mean_recovery_rate"),
        "payout_sensitivity": payout,
        "stake_utilization": _stake_utilization(selected, scenario_id=scenario_id),
        "drawdown": drawdown_block,
        "rolling_roi": rolling_block,
        "skipped_opportunity": _skipped_opportunity(selected, universe),
        "bet_type_contribution": _bet_type_contribution(selected),
        "by_window": _analyze_by_window(selected, scenario_id=scenario_id),
        "diagnostic_note": "not_adoption_not_production_activation",
    }


def _comparison_row(block: dict[str, object]) -> dict[str, object]:
    payout = as_dict(block.get("payout_sensitivity"))
    stake = as_dict(block.get("stake_utilization"))
    drawdown = as_dict(block.get("drawdown"))
    skipped = as_dict(block.get("skipped_opportunity"))
    rolling = as_dict(block.get("rolling_roi"))
    r50 = as_dict(rolling.get("rolling_50_races"))
    return {
        "scenario_id": block.get("scenario_id"),
        "scenario_role": block.get("scenario_role"),
        "ticket_roi": block.get("ticket_roi"),
        "baseline_roi": block.get("baseline_roi"),
        "roi_delta_vs_baseline": block.get("roi_delta_vs_baseline"),
        "race_mean_recovery_rate": block.get("race_mean_recovery_rate"),
        "race_mean_profit_rate": block.get("race_mean_profit_rate"),
        "hit_rate": block.get("hit_rate"),
        "n_tickets": block.get("n_tickets"),
        "n_races": block.get("n_races"),
        "tickets_per_race": block.get("tickets_per_race"),
        "mean_stake_utilization": stake.get("mean_stake_utilization"),
        "max_drawdown": drawdown.get("max_drawdown"),
        "max_losing_streak_races": drawdown.get("max_losing_streak_races"),
        "worst_rolling_roi": drawdown.get("worst_rolling_roi"),
        "rolling_50_races_roi": r50.get("latest_rolling_roi") if r50.get("available") else None,
        "exclude_top_3_roi": payout.get("exclude_top_3_roi"),
        "selected_roi": skipped.get("selected_roi"),
        "skipped_roi": skipped.get("skipped_roi"),
        "selected_minus_skipped": skipped.get("selected_minus_skipped"),
    }


def build_l_shadow_run_design(ticket_frame: pd.DataFrame) -> tuple[dict[str, object], list[dict[str, object]]]:
    selected_frames, universe_frames = build_l_scenario_frames(ticket_frame)
    l0_roi = _ticket_roi(selected_frames["L0_baseline_shadow"])
    scenarios: dict[str, object] = {}
    comparison: list[dict[str, object]] = []
    for scenario_id in ALL_SCENARIOS:
        baseline = l0_roi if scenario_id != "L0_baseline_shadow" else None
        block = evaluate_l_scenario(
            selected_frames[scenario_id],
            scenario_id=scenario_id,
            universe=universe_frames[scenario_id],
            baseline_roi=baseline,
        )
        scenarios[scenario_id] = block
        comparison.append(_comparison_row(block))
    return scenarios, comparison


def build_l_shadow_run_design_artifact(
    *,
    max_races_per_window: int = 0,
    ticket_frame: pd.DataFrame | None = None,
) -> LShadowRunDesignArtifact:
    if ticket_frame is None:
        pool = prepare_ev_redesign_pool()
        tickets = collect_j3_ticket_frame(pool, max_races_per_window=max_races_per_window)
    else:
        tickets = ticket_frame
    scenarios, comparison = build_l_shadow_run_design(tickets)
    artifact_body: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "L02_full_bt_shadow_run_design" if max_races_per_window == 0 else "L01_shadow_run_design_sample",
        "plan_ref": "docs/history/plans/phase-remediation/v33_phase_l_shadow_run_design.md",
        "disclaimer_ja": DISCLAIMER_JA,
        "disclaimer_en": DISCLAIMER_EN,
        "phase_k_frozen_conclusion": PHASE_K_FROZEN_CONCLUSION,
        "run_metadata": {
            "run_mode": "full_bt" if max_races_per_window == 0 else "sampled",
            "max_races_per_window": max_races_per_window,
            "n_tickets_in_frame": len(tickets),
            "n_races_in_frame": int(tickets["race_id"].nunique()) if "race_id" in tickets.columns else 0,
        },
        "scenarios": scenarios,
        "comparison_table": comparison,
        "prohibition": [
            "adoption / production activation",
            "gate 閾値変更",
            "score / top-k 再探索",
            "券種構成の本番変更",
            "stake sizing 最適化",
            "実購入ロジック変更",
        ],
    }
    artifact_body["l02_full_bt"] = run_l02_full_bt_sanity_check(
        artifact_body,
        ticket_frame=tickets,
        max_races_per_window=max_races_per_window,
    )
    return LShadowRunDesignArtifact(**artifact_body)


def save_l_shadow_run_design_artifact(artifact: LShadowRunDesignArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _pct(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.1f}%"


def render_l_shadow_run_design_markdown(artifact: LShadowRunDesignArtifact) -> str:
    lines: list[str] = [
        "# Phase L: production-like shadow run design",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- plan: `{artifact.get('plan_ref', '')}`",
        f"- phase: `{artifact.get('phase', '')}`",
    ]
    run_meta = as_dict(artifact.get("run_metadata"))
    if run_meta:
        lines.append(f"- run_mode: `{run_meta.get('run_mode')}` (n_tickets={run_meta.get('n_tickets_in_frame')})")
    lines.extend(
        [
            "",
            "## Disclaimer",
            "",
            f"> {artifact.get('disclaimer_en', DISCLAIMER_EN)}",
            f"> {artifact.get('disclaimer_ja', DISCLAIMER_JA)}",
            "",
            "## 1. 横断比較",
            "",
            "| scenario | role | ticket ROI | Δ L0 | race recovery | stake util | "
            "max DD | worst roll | skip Δ | t/race |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in as_list(artifact.get("comparison_table")):
        item = as_dict(row)
        lines.append(
            f"| {item.get('scenario_id')} | {item.get('scenario_role')} | {_pct(item.get('ticket_roi'))} | "
            f"{_pct(item.get('roi_delta_vs_baseline'))} | {_pct(item.get('race_mean_recovery_rate'))} | "
            f"{_pct(item.get('mean_stake_utilization'))} | {_pct(item.get('max_drawdown'))} | "
            f"{_pct(item.get('worst_rolling_roi'))} | {_pct(item.get('selected_minus_skipped'))} | "
            f"{item.get('tickets_per_race')} |"
        )

    lines.extend(["", "## 2. scenario 詳細", ""])
    for sid in ALL_SCENARIOS:
        block = as_dict(as_dict(artifact.get("scenarios")).get(sid))
        if not block.get("available"):
            continue
        lines.append(f"### {sid}")
        lines.append("")
        lines.append(f"- role: `{block.get('scenario_role')}`")
        stake = as_dict(block.get("stake_utilization"))
        if stake.get("available"):
            lines.append(
                f"- stake utilization: mean {_pct(stake.get('mean_stake_utilization'))} "
                f"(budget {stake.get('race_budget_units')} units/race)"
            )
        drawdown = as_dict(block.get("drawdown"))
        if drawdown.get("available"):
            lines.append(
                f"- drawdown: max {_pct(drawdown.get('max_drawdown'))} · "
                f"losing streak {drawdown.get('max_losing_streak_races')} races · "
                f"cumulative profit {drawdown.get('cumulative_profit_units')} units"
            )
        rolling = as_dict(block.get("rolling_roi"))
        if rolling.get("available"):
            for key, val in as_dict(rolling.get("by_window_size")).items():
                rw = as_dict(val)
                if rw.get("available"):
                    lines.append(
                        f"- {key}: worst {_pct(rw.get('worst_rolling_roi'))} · "
                        f"latest {_pct(rw.get('latest_rolling_roi'))}"
                    )
                elif rw.get("reason") == "insufficient_sample":
                    lines.append(f"- {key}: insufficient_sample (n={rw.get('n_races')})")
        skipped = as_dict(block.get("skipped_opportunity"))
        if skipped.get("available"):
            lines.append(
                f"- skipped opportunity: selected {_pct(skipped.get('selected_roi'))} · "
                f"skipped {_pct(skipped.get('skipped_roi'))} · Δ {_pct(skipped.get('selected_minus_skipped'))}"
            )
        contrib = as_dict(block.get("bet_type_contribution"))
        if contrib.get("available"):
            lines.append("- bet-type contribution:")
            for brow in as_list(contrib.get("by_bet_type")):
                b = as_dict(brow)
                lines.append(
                    f"  - {b.get('bet_type')}: profit share {_pct(b.get('profit_share'))} · "
                    f"ROI {_pct(b.get('ticket_roi'))}"
                )
        by_window = as_dict(block.get("by_window"))
        if by_window.get("available"):
            lines.append(f"- window ROI spread: {_pct(by_window.get('roi_spread_across_windows'))}")
        lines.append("")

    l02 = as_dict(artifact.get("l02_full_bt"))
    if l02.get("available"):
        lines.extend(["", "## 4. L0.2 full BT sanity check", ""])
        passed = l02.get("passed_count")
        total = l02.get("total_checks")
        lines.append(f"- l02_complete: `{l02.get('l02_complete')}` ({passed}/{total} checks)")
        lines.append(f"- note: {l02.get('note')}")
        lines.append("")
        lines.append("| check | passed | detail |")
        lines.append("| --- | --- | --- |")
        for check in as_list(l02.get("checks")):
            item = as_dict(check)
            detail = item.get("detail")
            detail_str = json.dumps(detail, ensure_ascii=False) if not isinstance(detail, str) else str(detail)
            if len(detail_str) > 120:
                detail_str = detail_str[:117] + "..."
            lines.append(f"| {item.get('check_id')} | `{item.get('passed')}` | {detail_str} |")

    lines.extend(["", "## 5. 禁止 (継続)", ""])
    lines.extend([f"- {x}" for x in as_list(artifact.get("prohibition"))])
    return "\n".join(lines) + "\n"
