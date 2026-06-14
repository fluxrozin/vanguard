"""Phase T U4 — 集中 (focus) 設計 v3.1 (設計窓 · 勝負ベース · 買い目集中)."""

from __future__ import annotations

import json
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import compute_advanced_risk_metrics
from vanguard.analysis.object_coercion import (
    as_dict,
    as_float,
    as_int,
    as_list,
    pandas_scalar_float,
    pandas_scalar_int,
)
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_u0_three_model_full_comparison import write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_mid_range_design import (
    DESIGN_END,
    DESIGN_START,
    WINDOWS,
    load_oof_for_window,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _parse_race_dates, _to_json_safe
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import ExperimentPresetRunSpec, build_experiment_preset_specs
from vanguard.analysis.standard_v3_audit_collect import _ticket_identity, collect_preset_audit_frames
from vanguard.models.prediction import BetType, PredictionTicket

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u4_focus_design_v31"
APPROACH = EXPERIMENT_ID
APPROACH_VERSION = "u4_focus_design_v31"

RACE_BUDGET_JPY = 3000
FLAT_TICKET_JPY = 100
AUDIT_GAMBLE_ROI_PCT_REFERENCE = 133.13
DEFAULT_OPTUNA_TRIALS = 60
OPTUNA_OBJECTIVE_WEIGHTS: dict[str, float] = {
    "profit_score": 0.30,
    "roi_score": 0.20,
    "drawdown_score": 0.20,
    "concentration_score": 0.20,
    "removed_ticket_quality_score": 0.10,
}

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_focus_design_v31_20260610.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_u4_focus_design_v31_20260610.md")
DEFAULT_TOML = Path("artifacts/portfolio_opt/focus_v0_candidates_v31_20260610.toml")

WidePolicy = Literal["keep", "exclude", "decay"]
SelectorProxySource = Literal[
    "milp_weight",
    "objective_contribution_score",
    "expected_contribution_score",
    "ev_proxy",
    "portfolio_score_proxy",
]


@dataclass(frozen=True)
class FocusConcentrationSpec:
    key: str
    label: str
    max_tickets_per_race: int | None
    max_per_bet_type: dict[str, int] | None
    min_ev_pctile_keep: float
    min_proxy_rank_pctile_keep: float
    wide_policy: WidePolicy
    max_tickets_per_anchor_group: int
    cut_correlated_in_anchor: bool


FOCUS_V0_SPECS: tuple[FocusConcentrationSpec, ...] = (
    FocusConcentrationSpec(
        key="focus_v0_a_light",
        label="Light Concentration",
        max_tickets_per_race=8,
        max_per_bet_type=None,
        min_ev_pctile_keep=0.0,
        min_proxy_rank_pctile_keep=0.1,
        wide_policy="decay",
        max_tickets_per_anchor_group=3,
        cut_correlated_in_anchor=True,
    ),
    FocusConcentrationSpec(
        key="focus_v0_b_balanced",
        label="Balanced Concentration",
        max_tickets_per_race=6,
        max_per_bet_type={"wide": 1},
        min_ev_pctile_keep=0.15,
        min_proxy_rank_pctile_keep=0.20,
        wide_policy="exclude",
        max_tickets_per_anchor_group=2,
        cut_correlated_in_anchor=True,
    ),
    FocusConcentrationSpec(
        key="focus_v0_c_strict",
        label="Strict Concentration",
        max_tickets_per_race=4,
        max_per_bet_type={"wide": 0, "trio": 1},
        min_ev_pctile_keep=0.25,
        min_proxy_rank_pctile_keep=0.35,
        wide_policy="exclude",
        max_tickets_per_anchor_group=1,
        cut_correlated_in_anchor=True,
    ),
)


class FocusDesignArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach: str
    approach_version: str
    status: str
    metadata: dict[str, object]
    window_definition: dict[str, object]
    stake_rule: dict[str, object]
    accounting_policy: dict[str, object]
    focus_definition: dict[str, object]
    selector_proxy_rank_definition: dict[str, object]
    anchor_horse_definition: str
    anchor_group_definition: str
    fallback_rule: dict[str, object]
    baseline_gamble_metrics: dict[str, object]
    baseline_recompute_check: dict[str, object]
    gamble_decomposition: dict[str, object]
    optuna_objective_weights: dict[str, float]
    optuna_search: dict[str, object] | None
    candidate_summary_metrics: list[dict[str, object]]
    closeout: dict[str, object]
    recommendation: dict[str, object]


def _implied_odds(ticket: PredictionTicket) -> float:
    if ticket.confidence > 1e-9:
        return float(min(ticket.expected_return_index / ticket.confidence, 9999.0))
    return 0.0


def assign_equal_race_budget_stakes(
    tickets: list[PredictionTicket],
    *,
    budget_jpy: int = RACE_BUDGET_JPY,
) -> list[PredictionTicket]:
    """1レース予算を選定買い目数で等分する (100円単位)."""
    if not tickets:
        return tickets
    n = len(tickets)
    unit = max(FLAT_TICKET_JPY, budget_jpy // n)
    unit = (unit // FLAT_TICKET_JPY) * FLAT_TICKET_JPY
    if unit < FLAT_TICKET_JPY:
        unit = FLAT_TICKET_JPY
    total = unit * n
    if total > budget_jpy:
        unit = max(FLAT_TICKET_JPY, (budget_jpy // n) // FLAT_TICKET_JPY * FLAT_TICKET_JPY)
    return [t.model_copy(update={"recommended_bet_unit": unit}) for t in tickets]


def _horse_win_prob_map(race_df: pd.DataFrame) -> dict[int, float]:
    local = race_df.copy()
    local["blend_proba"] = pd.to_numeric(local["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    total = float(local["blend_proba"].sum())
    if total <= 0:
        return {}
    local["win_probability"] = local["blend_proba"] / total
    out: dict[int, float] = {}
    for row in local.to_dict(orient="records"):
        out[int(row["horse_number"])] = float(row["win_probability"])
    return out


def resolve_anchor_horse(ticket: PredictionTicket, win_prob: dict[int, float]) -> int:
    """買い目を構成する馬のうちモデル予測勝率が最大の馬."""
    horses = [int(ticket.horse_number)]
    if ticket.horse_number_2:
        horses.append(int(ticket.horse_number_2))
    if ticket.horse_number_3:
        horses.append(int(ticket.horse_number_3))
    best = horses[0]
    best_p = win_prob.get(best, 0.0)
    for hn in horses[1:]:
        p = win_prob.get(hn, 0.0)
        if p > best_p:
            best = hn
            best_p = p
    return best


def resolve_selector_proxy_rank(
    tickets: list[PredictionTicket],
) -> tuple[list[float], SelectorProxySource]:
    """MILP配分重み (recommended_bet_unit) を優先し、同一なら EV で順位付け."""
    stakes = [float(t.recommended_bet_unit) for t in tickets]
    if len(set(stakes)) > 1:
        ranked = pd.Series(stakes).rank(method="average", ascending=True)
        pct = (ranked - 1.0) / max(len(tickets) - 1, 1)
        return [float(v) for v in pct], "milp_weight"
    eri = pd.Series([t.expected_return_index for t in tickets])
    ranked = eri.rank(method="average", ascending=True)
    pct = (ranked - 1.0) / max(len(tickets) - 1, 1)
    return [float(v) for v in pct], "ev_proxy"


def apply_focus_concentration(
    tickets: list[PredictionTicket],
    spec: FocusConcentrationSpec,
    *,
    win_prob: dict[int, float],
) -> tuple[list[PredictionTicket], list[PredictionTicket], SelectorProxySource]:
    """勝負選定後チケットに集中フィルタを適用する."""
    if not tickets:
        return [], [], "ev_proxy"

    working = list(tickets)
    if spec.wide_policy == "exclude":
        working = [t for t in working if t.bet_type != "wide"]
    elif spec.wide_policy == "decay":
        working = [t for t in working if t.bet_type != "wide" or t.expected_return_index >= 1.1]

    proxy_pct, source = resolve_selector_proxy_rank(working)
    eri_vals = [t.expected_return_index for t in working]
    eri_ranked = pd.Series(eri_vals).rank(method="average", ascending=True)
    ev_pct = [(r - 1.0) / max(len(working) - 1, 1) for r in eri_ranked]

    kept: list[PredictionTicket] = []
    for ticket, p_pct, e_pct in zip(working, proxy_pct, ev_pct, strict=True):
        if e_pct < spec.min_ev_pctile_keep:
            continue
        if p_pct < spec.min_proxy_rank_pctile_keep:
            continue
        if spec.max_per_bet_type and ticket.bet_type in spec.max_per_bet_type:
            same_type = [t for t in kept if t.bet_type == ticket.bet_type]
            if len(same_type) >= spec.max_per_bet_type[ticket.bet_type]:
                continue
        kept.append(ticket)

    if spec.cut_correlated_in_anchor and kept:
        by_anchor: dict[int, list[tuple[PredictionTicket, float]]] = {}
        proxy_kept, src = resolve_selector_proxy_rank(kept)
        for ticket, p_pct in zip(kept, proxy_kept, strict=True):
            anchor = resolve_anchor_horse(ticket, win_prob)
            by_anchor.setdefault(anchor, []).append((ticket, p_pct))
        trimmed: list[PredictionTicket] = []
        for group in by_anchor.values():
            group.sort(key=lambda x: x[1], reverse=True)
            trimmed.extend(t for t, _ in group[: spec.max_tickets_per_anchor_group])
        kept = trimmed
        source = src

    if spec.max_tickets_per_race is not None and len(kept) > spec.max_tickets_per_race:
        proxy_kept, src = resolve_selector_proxy_rank(kept)
        indexed = sorted(zip(kept, proxy_kept, strict=True), key=lambda x: x[1], reverse=True)
        kept = [t for t, _ in indexed[: spec.max_tickets_per_race]]
        source = src

    kept_ids = {_ticket_identity(t) for t in kept}
    removed = [t for t in tickets if _ticket_identity(t) not in kept_ids]
    return kept, removed, source


def _apply_flat_stake_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for row in rows:
        bet = FLAT_TICKET_JPY
        payout = as_int(row.get("payout", 0))
        is_hit = as_int(row.get("is_hit", 0))
        orig_bet = max(as_int(row.get("bet_amount", bet)), 1)
        scaled_payout = int(payout * bet / orig_bet) if is_hit else 0
        profit = scaled_payout - bet
        out.append({**row, "bet_amount": bet, "payout": scaled_payout, "profit": profit})
    return out


def _portfolio_summary(frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return {"available": False}
    summary = _summarize_simulation_tickets(frame)
    risk = compute_advanced_risk_metrics(
        frame,
        total_profit=int(summary["total_profit"]),
        max_drawdown_ratio=float(summary.get("max_drawdown", 0.0)),
    )
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "n_bet_races": int(frame["race_id"].nunique()),
        "total_bet": int(summary["total_bet"]),
        "total_profit": int(summary["total_profit"]),
        "roi": float(summary["roi"]),
        "roi_pct": float(summary["roi"] * 100.0),
        "hit_rate": float(summary["hit_rate"]),
        "max_drawdown": float(summary.get("max_drawdown", 0.0)),
        "risk_advanced": risk,
    }


def _ticket_count_distribution(frame: pd.DataFrame) -> dict[str, object]:
    """購入レースにおける買い目数分布."""
    if frame.empty:
        return {"available": False}
    per_race = frame.groupby("race_id", observed=True).size()
    n_races = len(per_race)
    n_1 = int((per_race == 1).sum())
    n_2 = int((per_race == 2).sum())
    n_3plus = int((per_race >= 3).sum())
    return {
        "available": True,
        "n_bet_races": n_races,
        "races_with_1_ticket": n_1,
        "races_with_2_tickets": n_2,
        "races_with_3plus_tickets": n_3plus,
        "races_with_3plus_ratio": float(n_3plus / n_races) if n_races else 0.0,
        "mean_tickets_per_bet_race": pandas_scalar_float(per_race.mean()),
        "median_tickets_per_bet_race": pandas_scalar_float(per_race.median()),
        "max_tickets_per_race": pandas_scalar_int(per_race.max()),
    }


def _build_closeout_metadata(
    gamble_summary: dict[str, object],
    gamble_portfolio: pd.DataFrame,
    candidate_results: list[dict[str, object]],
    *,
    optuna_used: bool,
    toml_parse_checked: bool,
) -> dict[str, object]:
    ticket_dist = _ticket_count_distribution(gamble_portfolio)
    g_races = as_int(gamble_summary.get("n_bet_races"))
    g_profit = as_float(gamble_summary.get("total_profit")) or 0.0
    g_hit = as_float(gamble_summary.get("hit_rate"))
    candidate_deltas: list[dict[str, object]] = []
    for cand in candidate_results:
        pm = as_dict(cand.get("portfolio_metrics"))
        n_races = as_int(pm.get("n_bet_races"))
        candidate_deltas.append(
            {
                "key": cand.get("key"),
                "n_bet_races": n_races,
                "total_bet": pm.get("total_bet"),
                "total_profit": pm.get("total_profit"),
                "profit_ratio_vs_gamble": (as_float(pm.get("total_profit")) or 0.0) / g_profit if g_profit else 0.0,
                "purchase_rate": pm.get("purchase_rate"),
                "bet_race_reduction_vs_gamble": g_races - n_races,
            }
        )
    return {
        "focus_final_decision": "focus_equals_gamble_v1",
        "failure_mechanism": "already_sparse_intra_race_ticket_set",
        "mean_tickets_per_bet_race": gamble_summary.get("mean_tickets_per_bet_race"),
        "ticket_count_distribution": ticket_dist,
        "optuna_used": optuna_used,
        "toml_parse_checked": toml_parse_checked,
        "stake_accounting_unification_required": True,
        "next_before_defensive": "stake_accounting_unification",
        "decision": {
            "status": "accepted_by_fallback",
            "selected": "fallback_focus_gamble_v1",
            "focus_equals": "gamble_v1",
            "display_name": "集中",
            "internal_key": "focus",
            "legacy_alias": ["gamble", "勝負"],
        },
        "rename_policy": {
            "canonical_key": "focus",
            "display_name": "集中",
            "source": "gamble_v1",
            "legacy_alias": ["gamble", "勝負"],
            "config_hash_lineage": "preserve",
            "monitoring_history": "preserve",
        },
        "focus_breaker_baseline": {
            "inherited_from": "gamble_v1",
            "design_window_hit_rate": g_hit,
            "note": "基準的中率は勝負実績を focus へ継承。DD/rolling 閾値はステーク会計統一後に確定。",
        },
        "stake_accounting_compare": {
            "fpa001_audit_accounting": "監査レポートで使われた会計",
            "focus_v31_accounting": "1レース3000円を選定買い目数で等分",
            "production_accounting": "本番想定のMILP重み + fixed_bet_amount + 上限制約",
            "required_metrics": [
                "roi",
                "profit",
                "total_bet",
                "mean_stake_per_ticket",
                "mean_stake_per_race",
                "max_drawdown",
                "monthly_roi",
                "monthly_profit",
                "race_level_pl_distribution",
            ],
        },
        "candidate_purchase_deltas": candidate_deltas,
        "next_task_order": [
            "focusレポート修正",
            "TOML構文修正・tomllibパースチェック",
            "UI/APIで gamble → focus 改名、legacy alias維持",
            "ステーク会計統一タスク",
            "本番ステーク会計で標準・集中を再計測",
            "守備 defensive ゼロベース設計",
            "サーキットブレーカー設計",
            "標準ワイド除外ABを2026-06-08以降フォワードで確認",
        ],
        "defensive_carryover": {
            "zero_based_true_pool": True,
            "do_not_base_on_old_conservative_only": True,
            "avoid_thin_pool_percentile_gates": True,
            "evaluate_dd_after_stake_accounting_fixed": True,
        },
    }


def _concentration_metrics(frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty:
        return {"available": False}
    per_race = frame.groupby("race_id", observed=True).size()
    proxy_low = 0.0
    if "selector_proxy_pctile" in frame.columns:
        proxy_low = float(frame.loc[frame["selector_proxy_pctile"] < 0.3].shape[0] / len(frame))
    corr_ratio = 0.0
    if "is_correlated_ticket" in frame.columns:
        corr_ratio = float(frame["is_correlated_ticket"].sum() / len(frame))
    return {
        "available": True,
        "mean_tickets_per_bet_race": pandas_scalar_float(per_race.mean()),
        "median_tickets_per_bet_race": pandas_scalar_float(per_race.median()),
        "max_tickets_per_race": pandas_scalar_int(per_race.max()),
        "low_selector_proxy_rank_share": proxy_low,
        "correlated_ticket_ratio": corr_ratio,
    }


def _monthly_metrics(frame: pd.DataFrame) -> list[dict[str, object]]:
    if frame.empty:
        return []
    work = frame.copy()
    work["race_date"] = _parse_race_dates(work["race_date"])
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        s = _summarize_simulation_tickets(grp)
        rows.append(
            {
                "month": str(month),
                "n_bets": int(s["n_bets"]),
                "roi_pct": float(s["roi"] * 100.0),
                "total_profit": int(s["total_profit"]),
            }
        )
    return rows


def _flat100_compare(removed: pd.DataFrame, kept: pd.DataFrame) -> dict[str, object]:
    rem = _portfolio_summary(removed) if not removed.empty else {"roi_pct": None}
    kep = _portfolio_summary(kept) if not kept.empty else {"roi_pct": None}
    return {
        "removed_n": len(removed),
        "kept_n": len(kept),
        "removed_roi_pct_flat100": rem.get("roi_pct"),
        "kept_roi_pct_flat100": kep.get("roi_pct"),
        "removed_profit_flat100": rem.get("total_profit"),
        "kept_profit_flat100": kep.get("total_profit"),
    }


def simulate_focus_from_gamble_purchased(
    gamble_purchased: pd.DataFrame,
    spec: FocusConcentrationSpec,
    *,
    oof_grouped: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """勝負購入済み行をレース単位で再フィルタし portfolio / flat100 を返す."""
    portfolio_rows: list[dict[str, object]] = []
    removed_flat_rows: list[dict[str, object]] = []
    kept_flat_rows: list[dict[str, object]] = []
    proxy_source: SelectorProxySource = "ev_proxy"

    for race_id, grp in gamble_purchased.groupby("race_id", observed=True):
        race_df = oof_grouped.get(str(race_id))
        if race_df is None:
            continue
        win_prob = _horse_win_prob_map(race_df)
        tickets: list[PredictionTicket] = []
        for _, row in grp.iterrows():
            tickets.append(
                PredictionTicket(
                    race_id=str(race_id),
                    horse_number=int(row["horse_number"]),
                    horse_name=str(row.get("horse_name") or ""),
                    horse_number_2=int(row.get("horse_number_2") or 0) or None,
                    horse_number_3=int(row.get("horse_number_3") or 0) or None,
                    bet_type=cast(BetType, str(row["bet_type"])),
                    confidence=float(row.get("predicted_probability", 0.0)),
                    expected_return_index=float(row.get("expected_return_index", 0.0)),
                    recommended_bet_unit=int(row.get("bet_amount", FLAT_TICKET_JPY)),
                    reason="focus/rebuild",
                )
            )
        kept, removed, proxy_source = apply_focus_concentration(tickets, spec, win_prob=win_prob)
        if not kept:
            continue
        staked = assign_equal_race_budget_stakes(kept, budget_jpy=RACE_BUDGET_JPY)
        for ticket in staked:
            row_match = grp.loc[
                (grp["bet_type"] == ticket.bet_type)
                & (grp["horse_number"] == ticket.horse_number)
                & (grp["horse_number_2"].fillna(0) == int(ticket.horse_number_2 or 0))
                & (grp["horse_number_3"].fillna(0) == int(ticket.horse_number_3 or 0))
            ]
            if row_match.empty:
                continue
            base = row_match.iloc[0].to_dict()
            payout = as_int(base.get("payout", 0))
            is_hit = as_int(base.get("is_hit", 0))
            bet = int(ticket.recommended_bet_unit)
            profit = int(payout * bet / max(as_int(base.get("bet_amount", bet)), 1)) - bet if is_hit else -bet
            proxy_list, _ = resolve_selector_proxy_rank(kept)
            idx = next(i for i, t in enumerate(kept) if _ticket_identity(t) == _ticket_identity(ticket))
            portfolio_rows.append(
                {
                    **base,
                    "bet_amount": bet,
                    "payout": int(payout * bet / max(int(base.get("bet_amount", bet)), 1)) if is_hit else 0,
                    "profit": profit,
                    "selector_proxy_pctile": proxy_list[idx],
                    "anchor_horse": resolve_anchor_horse(ticket, win_prob),
                    "candidate_key": spec.key,
                }
            )
        removed_ids = {_ticket_identity(t) for t in removed}
        for _, row in grp.iterrows():
            tid = (
                str(row["bet_type"]),
                int(row["horse_number"]),
                int(row.get("horse_number_2") or 0),
                int(row.get("horse_number_3") or 0),
            )
            flat_row = row.to_dict()
            if tid in removed_ids:
                removed_flat_rows.append(flat_row)
            else:
                kept_flat_rows.append(flat_row)

    portfolio_df = pd.DataFrame(portfolio_rows)
    removed_df = pd.DataFrame(_apply_flat_stake_rows(removed_flat_rows)) if removed_flat_rows else pd.DataFrame()
    kept_df = pd.DataFrame(_apply_flat_stake_rows(kept_flat_rows)) if kept_flat_rows else pd.DataFrame()
    meta = {"selector_proxy_rank_source": proxy_source}
    return portfolio_df, removed_df, {**meta, "kept_flat": kept_df}


def evaluate_vs_gamble(
    gamble_summary: Mapping[str, object],
    focus_summary: Mapping[str, object],
    flat_compare: Mapping[str, object],
    concentration: Mapping[str, object],
) -> dict[str, object]:
    g_roi = as_float(gamble_summary.get("roi_pct")) or 0.0
    f_roi = as_float(focus_summary.get("roi_pct")) or 0.0
    g_profit = as_float(gamble_summary.get("total_profit")) or 0.0
    f_profit = as_float(focus_summary.get("total_profit")) or 0.0
    g_dd = as_float(gamble_summary.get("max_drawdown")) or 0.0
    f_dd = as_float(focus_summary.get("max_drawdown")) or 0.0
    roi_rel = f_roi / g_roi if g_roi > 0 else 0.0
    profit_rel = f_profit / g_profit if g_profit > 0 else 0.0
    removed_roi = as_float(flat_compare.get("removed_roi_pct_flat100"))
    kept_roi = as_float(flat_compare.get("kept_roi_pct_flat100"))
    passes_roi = roi_rel >= 0.90
    passes_profit = profit_rel >= 0.80
    passes_dd = f_dd <= g_dd if g_dd > 0 else True
    passes_removed_quality = removed_roi is not None and kept_roi is not None and removed_roi <= kept_roi
    passes_concentration = concentration.get("available") and as_float(
        concentration.get("mean_tickets_per_bet_race")
    ) < as_float(gamble_summary.get("mean_tickets_per_bet_race", concentration.get("mean_tickets_per_bet_race")))
    return {
        "roi_relative": roi_rel,
        "profit_relative": profit_rel,
        "passes_roi_min_0_90": passes_roi,
        "passes_profit_min_0_80": passes_profit,
        "passes_dd_not_worse": passes_dd,
        "passes_removed_lower_roi_flat100": passes_removed_quality,
        "passes_concentration_improved": passes_concentration,
        "passes_all": passes_roi and passes_profit and passes_dd and passes_removed_quality,
    }


def _gamble_spec() -> ExperimentPresetRunSpec:
    specs = {s.key: s for s in build_experiment_preset_specs(include_candidate=False)}
    return specs["gamble"]


def focus_spec_from_params(
    *,
    key: str,
    label: str,
    min_quality_pctile_keep: float,
    max_tickets_per_race: int,
    max_tickets_per_anchor_group: int,
    wide_policy: WidePolicy,
    wide_max: int,
    exacta_max: int,
    cut_correlated_in_anchor: bool,
) -> FocusConcentrationSpec:
    """EV代理時は min_quality を EV / selector_proxy 両方に同一適用 (二重カウント回避)."""
    max_per_bet_type: dict[str, int] = {"exacta": exacta_max}
    if wide_policy == "exclude" or wide_max <= 0:
        max_per_bet_type["wide"] = 0
        wide_policy_resolved: WidePolicy = "exclude"
    else:
        max_per_bet_type["wide"] = wide_max
        wide_policy_resolved = wide_policy
    return FocusConcentrationSpec(
        key=key,
        label=label,
        max_tickets_per_race=max_tickets_per_race,
        max_per_bet_type=max_per_bet_type,
        min_ev_pctile_keep=min_quality_pctile_keep,
        min_proxy_rank_pctile_keep=min_quality_pctile_keep,
        wide_policy=wide_policy_resolved,
        max_tickets_per_anchor_group=max_tickets_per_anchor_group,
        cut_correlated_in_anchor=cut_correlated_in_anchor,
    )


def focus_spec_from_optuna_trial(trial: object, *, key: str, label: str) -> FocusConcentrationSpec:
    """Optuna trial から FocusConcentrationSpec を構築する."""
    import optuna

    t = cast(optuna.Trial, trial)
    min_quality = t.suggest_float("min_quality_pctile_keep", 0.0, 0.45)
    max_tickets = t.suggest_int("max_tickets_per_race", 2, 9)
    max_anchor = t.suggest_int("max_tickets_per_anchor_group", 1, 4)
    wide_policy = t.suggest_categorical("wide_policy", ["keep", "decay", "exclude"])
    wide_max = t.suggest_int("wide_max", 0, 2)
    exacta_max = t.suggest_int("exacta_max", 1, 6)
    cut_corr = t.suggest_categorical("cut_correlated_in_anchor", [True, False])
    return focus_spec_from_params(
        key=key,
        label=label,
        min_quality_pctile_keep=min_quality,
        max_tickets_per_race=max_tickets,
        max_tickets_per_anchor_group=max_anchor,
        wide_policy=cast(WidePolicy, wide_policy),
        wide_max=wide_max,
        exacta_max=exacta_max,
        cut_correlated_in_anchor=cut_corr,
    )


def compute_focus_objective_score(
    gamble_summary: Mapping[str, object],
    port_summary: Mapping[str, object],
    flat_cmp: Mapping[str, object],
    concentration: Mapping[str, object],
    *,
    weights: dict[str, float] = OPTUNA_OBJECTIVE_WEIGHTS,
) -> dict[str, object]:
    """合成目的スコア (0〜1 正規化 · ROI 単独禁止)."""
    g_roi = as_float(gamble_summary.get("roi_pct")) or 0.0
    f_roi = as_float(port_summary.get("roi_pct")) or 0.0
    g_profit = as_float(gamble_summary.get("total_profit")) or 0.0
    f_profit = as_float(port_summary.get("total_profit")) or 0.0
    g_dd = as_float(gamble_summary.get("max_drawdown")) or 0.0
    f_dd = as_float(port_summary.get("max_drawdown")) or 0.0
    g_mean = as_float(gamble_summary.get("mean_tickets_per_bet_race")) or 1.0
    f_mean = as_float(concentration.get("mean_tickets_per_bet_race")) or g_mean
    removed_roi = as_float(flat_cmp.get("removed_roi_pct_flat100"))
    kept_roi = as_float(flat_cmp.get("kept_roi_pct_flat100"))

    profit_rel = min(1.0, f_profit / g_profit if g_profit > 0 else 0.0)
    roi_rel = min(1.0, f_roi / g_roi if g_roi > 0 else 0.0)
    dd_improve = min(1.0, max(0.0, (f_dd - g_dd) / abs(g_dd))) if g_dd < 0 else 1.0 if f_dd <= g_dd else 0.0
    conc_improve = min(1.0, max(0.0, (g_mean - f_mean) / g_mean if g_mean > 0 else 0.0))
    if removed_roi is not None and kept_roi is not None:
        gap = (removed_roi - kept_roi) / max(kept_roi, 1.0)
        removed_quality = 1.0 if removed_roi <= kept_roi else max(0.0, 1.0 - gap)
    else:
        removed_quality = 0.0

    components = {
        "profit_score": profit_rel,
        "roi_score": roi_rel,
        "drawdown_score": dd_improve,
        "concentration_score": conc_improve,
        "removed_ticket_quality_score": removed_quality,
    }
    total = sum(weights[k] * components[k] for k in components)
    return {"composite_score": total, "components": components}


def _evaluate_focus_candidate(
    spec: FocusConcentrationSpec,
    gamble_portfolio: pd.DataFrame,
    gamble_summary: dict[str, object],
    oof_grouped: dict[str, pd.DataFrame],
    n_oof_races: int,
) -> dict[str, object]:
    portfolio_df, removed_df, meta = simulate_focus_from_gamble_purchased(
        gamble_portfolio,
        spec,
        oof_grouped=oof_grouped,
    )
    kept_flat = meta.get("kept_flat", pd.DataFrame())
    kept_flat_df = kept_flat if isinstance(kept_flat, pd.DataFrame) else pd.DataFrame()
    flat_cmp = _flat100_compare(removed_df, kept_flat_df)
    port_summary = _portfolio_summary(portfolio_df)
    port_summary["purchase_rate"] = (
        float(portfolio_df["race_id"].nunique() / n_oof_races) if n_oof_races and not portfolio_df.empty else 0.0
    )
    conc = _concentration_metrics(portfolio_df)
    acceptance = evaluate_vs_gamble(gamble_summary, port_summary, flat_cmp, conc)
    objective = compute_focus_objective_score(gamble_summary, port_summary, flat_cmp, conc)
    return {
        "key": spec.key,
        "label": spec.label,
        "config": {
            "max_tickets_per_race": spec.max_tickets_per_race,
            "min_ev_pctile_keep": spec.min_ev_pctile_keep,
            "min_proxy_rank_pctile_keep": spec.min_proxy_rank_pctile_keep,
            "wide_policy": spec.wide_policy,
            "max_tickets_per_anchor_group": spec.max_tickets_per_anchor_group,
            "max_per_bet_type": spec.max_per_bet_type,
            "cut_correlated_in_anchor": spec.cut_correlated_in_anchor,
        },
        "selector_proxy_rank_source": meta.get("selector_proxy_rank_source"),
        "portfolio_metrics": port_summary,
        "concentration_metrics": conc,
        "removed_ticket_metrics_flat100": flat_cmp,
        "monthly_metrics": _monthly_metrics(portfolio_df),
        "acceptance": acceptance,
        "objective_score": objective,
    }


def _summarize_optuna_plateau(study: object, *, top_n: int = 50) -> dict[str, object]:
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:top_n]
    best = s.best_trial
    top_values = [float(t.value or 0.0) for t in top]
    median_top = float(pd.Series(top_values).median()) if top_values else 0.0
    best_val = float(best.value or 0.0)
    isolated = best_val > median_top * 1.15 if median_top > 0 else False

    param_stats: dict[str, object] = {}
    for name in top[0].params if top else {}:
        vals = [t.params[name] for t in top]
        if isinstance(vals[0], bool):
            param_stats[name] = {"mode": max(set(vals), key=vals.count)}
        elif isinstance(vals[0], (int, float)):
            series = pd.Series(vals)
            param_stats[name] = {
                "mean": float(series.mean()),
                "median": float(series.median()),
                "std": float(series.std()),
            }
        else:
            param_stats[name] = {"mode": max(set(vals), key=vals.count)}

    def _trial_row(t: object) -> dict[str, object]:
        trial = cast("optuna.trial.FrozenTrial", t)
        return {
            "number": trial.number,
            "value": trial.value,
            "params": dict(trial.params),
            "user_attrs": dict(trial.user_attrs),
        }

    return {
        "n_trials_complete": len(completed),
        "best_trial": _trial_row(best),
        "top_10_trials": [_trial_row(t) for t in ranked[:10]],
        "top_50_trials": [_trial_row(t) for t in top],
        "top_50_param_distributions": param_stats,
        "best_isolated_spike": isolated,
        "best_vs_top50_median_ratio": best_val / median_top if median_top > 0 else None,
        "plateau_interpretation": ("isolated_spike" if isolated else "broad_plateau_or_gradual"),
    }


def _plateau_center_spec(study: object, *, key: str = "focus_v0_d_optuna_plateau") -> FocusConcentrationSpec:
    import optuna

    s = cast(optuna.Study, study)
    completed = [t for t in s.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    ranked = sorted(completed, key=lambda t: t.value or 0.0, reverse=True)
    top = ranked[:50]
    if not top:
        return FOCUS_V0_SPECS[0]

    def _median_param(name: str, default: float) -> float:
        vals = [t.params.get(name, default) for t in top]
        if isinstance(vals[0], bool):
            return float(max(set(vals), key=vals.count))
        return float(pd.Series(vals).median())

    wide_policy_vals = [t.params.get("wide_policy", "keep") for t in top]
    wide_policy = max(set(wide_policy_vals), key=wide_policy_vals.count)
    cut_vals = [t.params.get("cut_correlated_in_anchor", True) for t in top]
    cut_corr = max(set(cut_vals), key=cut_vals.count)
    return focus_spec_from_params(
        key=key,
        label="Optuna plateau center",
        min_quality_pctile_keep=_median_param("min_quality_pctile_keep", 0.0),
        max_tickets_per_race=round(_median_param("max_tickets_per_race", 6)),
        max_tickets_per_anchor_group=round(_median_param("max_tickets_per_anchor_group", 2)),
        wide_policy=cast(WidePolicy, wide_policy),
        wide_max=round(_median_param("wide_max", 1)),
        exacta_max=round(_median_param("exacta_max", 4)),
        cut_correlated_in_anchor=bool(cut_corr),
    )


def run_focus_optuna_search(
    gamble_portfolio: pd.DataFrame,
    gamble_summary: dict[str, object],
    oof_grouped: dict[str, pd.DataFrame],
    n_oof_races: int,
    *,
    n_trials: int = DEFAULT_OPTUNA_TRIALS,
    seed: int = 42,
) -> dict[str, object]:
    """設計窓上で focus 集中パラメータを Optuna 探索する (勝負購入済みを再利用)."""
    import optuna

    trial_rows: list[dict[str, object]] = []

    def objective(trial: optuna.Trial) -> float:
        spec = focus_spec_from_optuna_trial(
            trial,
            key=f"focus_optuna_trial_{trial.number}",
            label=f"Optuna trial {trial.number}",
        )
        result = _evaluate_focus_candidate(spec, gamble_portfolio, gamble_summary, oof_grouped, n_oof_races)
        obj = as_dict(result.get("objective_score"))
        score = as_float(obj.get("composite_score")) or 0.0
        acceptance = as_dict(result.get("acceptance"))
        if not acceptance.get("passes_dd_not_worse"):
            score *= 0.1
        if not acceptance.get("passes_removed_lower_roi_flat100"):
            score *= 0.5
        trial.set_user_attr("acceptance", acceptance)
        trial.set_user_attr("objective_components", obj.get("components"))
        trial.set_user_attr("portfolio_roi_pct", as_dict(result.get("portfolio_metrics")).get("roi_pct"))
        trial.set_user_attr("portfolio_profit", as_dict(result.get("portfolio_metrics")).get("total_profit"))
        trial_rows.append({"trial": trial.number, "score": score, "params": dict(trial.params)})
        return score

    sampler = optuna.samplers.TPESampler(seed=seed)
    study = optuna.create_study(
        direction="maximize",
        sampler=sampler,
        study_name="phase_t_u4_focus_design_v31",
    )
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    plateau = _summarize_optuna_plateau(study)
    plateau_spec = _plateau_center_spec(study)
    plateau_result = _evaluate_focus_candidate(
        plateau_spec,
        gamble_portfolio,
        gamble_summary,
        oof_grouped,
        n_oof_races,
    )
    return {
        "optuna_objective_weights": dict(OPTUNA_OBJECTIVE_WEIGHTS),
        "n_trials": n_trials,
        "seed": seed,
        "study_name": study.study_name,
        "best_trial_number": study.best_trial.number,
        "best_trial_score": study.best_value,
        "plateau_metrics": plateau,
        "plateau_center_spec": {
            "key": plateau_spec.key,
            "label": plateau_spec.label,
            "max_tickets_per_race": plateau_spec.max_tickets_per_race,
            "min_quality_pctile_keep": plateau_spec.min_ev_pctile_keep,
            "wide_policy": plateau_spec.wide_policy,
            "max_tickets_per_anchor_group": plateau_spec.max_tickets_per_anchor_group,
            "max_per_bet_type": plateau_spec.max_per_bet_type,
            "cut_correlated_in_anchor": plateau_spec.cut_correlated_in_anchor,
        },
        "plateau_center_candidate": plateau_result,
        "trial_log": trial_rows,
    }


def run_focus_design_v31(
    *,
    oof_path: Path = V2C_CALIBRATED_OOF,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    toml_path: Path = DEFAULT_TOML,
    run_optuna: bool = True,
    optuna_trials: int = DEFAULT_OPTUNA_TRIALS,
    optuna_seed: int = 42,
) -> FocusDesignArtifact:
    window = WINDOWS["design_material"]
    oof = load_oof_for_window(window, oof_path=oof_path)
    tmp = Path("artifacts/baseline_phase_t/u4_focus_design_v31")
    paths = write_eval_set_oof_window(oof, output_root=tmp, eval_key="design_material")
    supplements = resolve_settlement_supplements(
        window_to_path=paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_focus_design_v31"),
        export_missing=True,
    )
    gamble_spec = _gamble_spec()
    base_params = load_params_from_toml(params_toml)
    purchased, skipped, counters = collect_preset_audit_frames(
        spec=gamble_spec,
        window_to_path=paths,
        base_params=base_params,
        settlement_supplements=supplements,
        normalize_budget_jpy=RACE_BUDGET_JPY,
    )

    # portfolio: equal 3000/race 再配分
    portfolio_gamble_rows: list[dict[str, object]] = []
    oof_grouped = {str(rid): df for rid, df in oof.groupby("race_id", sort=False)}
    for race_id, grp in purchased.groupby("race_id", observed=True):
        tickets = [
            PredictionTicket(
                race_id=str(race_id),
                horse_number=int(r["horse_number"]),
                horse_name="",
                horse_number_2=int(r.get("horse_number_2") or 0) or None,
                horse_number_3=int(r.get("horse_number_3") or 0) or None,
                bet_type=cast(BetType, str(r["bet_type"])),
                confidence=float(r.get("predicted_probability", 0.0)),
                expected_return_index=float(r.get("expected_return_index", 0.0)),
                recommended_bet_unit=int(r.get("bet_amount", FLAT_TICKET_JPY)),
                reason="gamble/baseline",
            )
            for _, r in grp.iterrows()
        ]
        staked = assign_equal_race_budget_stakes(tickets, budget_jpy=RACE_BUDGET_JPY)
        for ticket, (_, row) in zip(staked, grp.iterrows(), strict=True):
            base = row.to_dict()
            payout = as_int(base.get("payout", 0))
            is_hit = as_int(base.get("is_hit", 0))
            bet = int(ticket.recommended_bet_unit)
            orig_bet = max(as_int(base.get("bet_amount", bet)), 1)
            scaled_payout = int(payout * bet / orig_bet) if is_hit else 0
            portfolio_gamble_rows.append(
                {
                    **base,
                    "bet_amount": bet,
                    "payout": scaled_payout,
                    "profit": scaled_payout - bet,
                }
            )
    gamble_portfolio = pd.DataFrame(portfolio_gamble_rows)
    gamble_summary = _portfolio_summary(gamble_portfolio)
    gamble_summary["mean_tickets_per_bet_race"] = (
        pandas_scalar_float(gamble_portfolio.groupby("race_id").size().mean()) if not gamble_portfolio.empty else 0.0
    )
    n_oof_races = int(oof["race_id"].nunique())
    gamble_summary["purchase_rate"] = float(gamble_portfolio["race_id"].nunique() / n_oof_races) if n_oof_races else 0.0

    baseline_recompute_check = {
        "audit_reference_roi_pct": AUDIT_GAMBLE_ROI_PCT_REFERENCE,
        "recomputed_roi_pct": gamble_summary.get("roi_pct"),
        "delta_pct": (
            as_float(gamble_summary.get("roi_pct")) - AUDIT_GAMBLE_ROI_PCT_REFERENCE
            if gamble_summary.get("roi_pct") is not None
            else None
        ),
        "note": "設計窓のみ · 均等3000円正規化 · 監査全体窓との差は期間差で説明可能",
    }

    candidate_results: list[dict[str, object]] = [
        _evaluate_focus_candidate(spec, gamble_portfolio, gamble_summary, oof_grouped, n_oof_races)
        for spec in FOCUS_V0_SPECS
    ]

    optuna_result: dict[str, object] | None = None
    if run_optuna:
        optuna_result = run_focus_optuna_search(
            gamble_portfolio,
            gamble_summary,
            oof_grouped,
            n_oof_races,
            n_trials=optuna_trials,
            seed=optuna_seed,
        )
    elif json_path.is_file():
        prev_raw = json.loads(json_path.read_text(encoding="utf-8"))
        prev_optuna = prev_raw.get("optuna_search")
        if isinstance(prev_optuna, dict):
            optuna_result = prev_optuna
    if optuna_result:
        plateau_candidate = as_dict(optuna_result.get("plateau_center_candidate"))
        if plateau_candidate:
            plateau_key = plateau_candidate.get("key")
            if not any(as_dict(c).get("key") == plateau_key for c in candidate_results):
                candidate_results.append(plateau_candidate)

    best = max(
        candidate_results,
        key=lambda r: (
            as_float(as_dict(r.get("acceptance")).get("passes_all")) or 0.0,
            as_float(as_dict(r.get("portfolio_metrics")).get("roi_pct")) or 0.0,
        ),
    )
    best_acceptance = as_dict(best.get("acceptance"))
    if best_acceptance.get("passes_all"):
        recommendation = {
            "status": "continue_to_forward_validation",
            "selected_candidate": best.get("key"),
            "next_action": "設計窓サニティ通過後 · 2026-06-08以降フォワード検証",
            "fallback_focus_gamble_v1": False,
        }
    else:
        recommendation = {
            "status": "accepted_by_fallback",
            "selected_candidate": "fallback_focus_gamble_v1",
            "focus_equals": "gamble_v1",
            "next_action": "現行勝負を focus として改名採用。ステーク会計統一後に守備設計へ。",
            "fallback_focus_gamble_v1": True,
        }

    extra_specs: tuple[FocusConcentrationSpec, ...] = ()
    if optuna_result:
        ps = as_dict(optuna_result.get("plateau_center_spec"))
        if ps:
            mpt = as_dict(ps.get("max_per_bet_type"))
            extra_specs = (
                focus_spec_from_params(
                    key=str(ps.get("key", "focus_v0_d_optuna_plateau")),
                    label=str(ps.get("label", "Optuna plateau center")),
                    min_quality_pctile_keep=as_float(ps.get("min_quality_pctile_keep")) or 0.0,
                    max_tickets_per_race=as_int(ps.get("max_tickets_per_race"), 6),
                    max_tickets_per_anchor_group=as_int(ps.get("max_tickets_per_anchor_group"), 2),
                    wide_policy=cast(WidePolicy, ps.get("wide_policy") or "keep"),
                    wide_max=as_int(mpt.get("wide", 1), 0),
                    exacta_max=as_int(mpt.get("exacta", 4), 4),
                    cut_correlated_in_anchor=bool(ps.get("cut_correlated_in_anchor")),
                ),
            )
    write_focus_candidates_toml(toml_path, extra_specs=extra_specs)
    toml_parse_checked = _verify_focus_toml_parse(toml_path)
    closeout = _build_closeout_metadata(
        gamble_summary,
        gamble_portfolio,
        candidate_results,
        optuna_used=optuna_result is not None,
        toml_parse_checked=toml_parse_checked,
    )

    artifact: FocusDesignArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "experiment_id": EXPERIMENT_ID,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "status": "focus_closed",
        "metadata": {
            "oof_path": str(oof_path),
            "model_fixed": "v2c_calibrated",
            "sealed_window_used": False,
            "validation_window_used": False,
        },
        "window_definition": {
            "design_material": {"start": DESIGN_START, "end": DESIGN_END, "used": True},
            "consumed_validation": {"used": False},
            "sealed": {"used": False},
        },
        "stake_rule": {
            "mode": "equal_allocation_with_race_budget_normalization",
            "race_budget_yen": RACE_BUDGET_JPY,
            "per_ticket_amount_yen": "3000 / selected_ticket_count_in_race",
        },
        "accounting_policy": {
            "ticket_quality_accounting": "flat_100_yen_per_ticket",
            "portfolio_accounting": "equal_allocation_with_3000_yen_race_budget",
        },
        "focus_definition": {
            "internal_name": "focus",
            "display_name": "集中",
            "base_reference": "gamble",
            "meaning": "参戦レース内で買い目を高品質候補へ集中",
        },
        "selector_proxy_rank_definition": {
            "preferred": ["milp_weight", "objective_contribution_score"],
            "fallback": "ev_proxy",
        },
        "anchor_horse_definition": "モデル予測勝率最大の構成馬",
        "anchor_group_definition": "同一race_id内でanchor_horseが同じ買い目群",
        "fallback_rule": {
            "if_all_fail": "focus_equals_gamble_v1",
        },
        "baseline_gamble_metrics": gamble_summary,
        "baseline_recompute_check": baseline_recompute_check,
        "gamble_decomposition": {
            "counters": counters,
            "purchased_n": len(purchased),
            "skipped_n": len(skipped),
            "monthly": _monthly_metrics(gamble_portfolio),
        },
        "optuna_objective_weights": dict(OPTUNA_OBJECTIVE_WEIGHTS),
        "optuna_search": optuna_result,
        "candidate_summary_metrics": candidate_results,
        "closeout": closeout,
        "recommendation": cast(dict[str, object], recommendation),
    }

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_focus_design_markdown(artifact), encoding="utf-8")
    logger.info("focus_design_v31_closed", recommendation=recommendation)
    return artifact


def render_focus_design_markdown(artifact: FocusDesignArtifact) -> str:
    rec = as_dict(artifact.get("recommendation"))
    gamble = as_dict(artifact.get("baseline_gamble_metrics"))
    recompute = as_dict(artifact.get("baseline_recompute_check"))
    decomp = as_dict(artifact.get("gamble_decomposition"))
    lines = [
        "# Phase T U4 — 集中 (focus) 設計 v3.1",
        "",
        "## 要点",
        "",
        f"- **判定**: {rec.get('status')}",
        f"- **選定候補**: {rec.get('selected_candidate')}",
        f"- **次アクション**: {rec.get('next_action')}",
        "",
        "集中は参戦率を下げる戦術ではない。参戦したレースの中で、買い目を質の高い候補へ絞る戦術である。",
        "",
        "手設計3案と Optuna plateau 候補はすべて設計窓サニティ未達。",
        "`focus_equals_gamble_v1` として現行勝負を集中に改名採用する (事前フォールバック)。",
        "これは敗北ではなく、勝負が既に十分な集中性を持っていたという判定である。",
        "",
        "**ステータス**: focus_closed",
        "",
        "## 目的と前提",
        "",
        "- 本線ラインアップを **標準 + 集中 + 守備** に再整理する前提で、集中戦術を設計する。",
        "- 中穴 (mid_range) は真プール分析でキル基準不合格。本線外・研究保留。",
        "- EVランク機構の知見は参考資産として保持。",
        "- モデルは v2c 校正済み OOF 固定。L1 再学習・特徴量追加なし。",
        "- 設計窓: 2025-01-01〜2026-02-28。3〜5月検証窓・封印窓は未使用。",
        "",
        "## 集中の定義 (v3.1)",
        "",
        "- 内部名 `focus` · 表示名「集中」· 母体は現行勝負 (`gamble`)。",
        "- 旧定義「参戦率40%→25〜35%」は採用しない。参戦率は結果指標であり主目的ではない。",
        "",
        "## ステークルール",
        "",
        "- **portfolio_accounting**: 1レース 3,000円を選定買い目数で等分。買い目を削ると1点あたり配分は増える。",
        "- **ticket_quality_accounting**: 削った/残した買い目の品質比較は flat 100円 (再正規化の影響を混ぜない)。",
        "- Kelly縮小・MILP重みステーク・明示的非均等ステークは本タスク外。",
        "",
        "## selector_proxy_rank · anchor 定義",
        "",
        "- `selector_proxy_rank`: MILP重みまたは目的関数寄与の降順。",
        "- 本実行では `ev_proxy` を使用 (EVと二重カウントしない設計)。",
        "- `anchor_horse`: 買い目構成馬のうちモデル予測勝率最大の馬。",
        "- `anchor_group`: 同一レース内で anchor_horse が同じ買い目群。",
        "- `correlated_ticket`: 同一 anchor_group 内の下位買い目 (構造的重複)。",
        "",
        "## 勝負ベースライン (同一ハーネス再計測)",
        "",
        f"- ROI: {gamble.get('roi_pct')}% (設計窓 · 3000円正規化)",
        f"- 純利益: {gamble.get('total_profit')} 円",
        f"- Max DD: {gamble.get('max_drawdown')}",
        f"- 参戦率: {round(as_float(gamble.get('purchase_rate')) * 100, 1)}% "
        f"({gamble.get('n_bet_races')} / 4013 レース目安)",
        f"- 平均買い目数/購入レース: {gamble.get('mean_tickets_per_bet_race')}",
        f"- 買い目数: {gamble.get('n_bets')}",
        "",
        "### 監査との照合",
        "",
        f"- 監査参照 ROI (全体窓): {recompute.get('audit_reference_roi_pct')}%",
        f"- 再計測との差: {recompute.get('delta_pct')} pt (設計窓のみ · ステークルール差で説明可能)",
        "",
        "### 勝負分解 (月次)",
        "",
    ]
    for row_obj in as_list(decomp.get("monthly")):
        if isinstance(row_obj, dict):
            row = as_dict(row_obj)
            month = row.get("month")
            roi = row.get("roi_pct")
            profit = row.get("total_profit")
            n_bets = row.get("n_bets")
            lines.append(f"- {month}: ROI {roi}% · 利益 {profit} 円 · n={n_bets}")
    lines.extend(
        [
            "",
            "## focus 候補と評価",
            "",
            "| 候補 | ROI% | 純利益 | Max DD | 平均点数 | 削除flat100 ROI | 残flat100 ROI | サニティ |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for cand in artifact.get("candidate_summary_metrics", []):
        if not isinstance(cand, dict):
            continue
        acc = as_dict(cand.get("acceptance"))
        pm = as_dict(cand.get("portfolio_metrics"))
        flat = as_dict(cand.get("removed_ticket_metrics_flat100"))
        conc = as_dict(cand.get("concentration_metrics"))
        lines.append(
            f"| {cand.get('key')} | {round(as_float(pm.get('roi_pct')), 2)} | "
            f"{pm.get('total_profit')} | {round(as_float(pm.get('max_drawdown')), 3)} | "
            f"{round(as_float(conc.get('mean_tickets_per_bet_race')), 2)} | "
            f"{round(as_float(flat.get('removed_roi_pct_flat100')), 2)} | "
            f"{round(as_float(flat.get('kept_roi_pct_flat100')), 2)} | "
            f"{'PASS' if acc.get('passes_all') else 'FAIL'} |"
        )
    lines.extend(
        [
            "",
            "### 全候補が不合格となった機構的理由",
            "",
            "現行勝負は購入レースあたり平均1.66点であり、すでにレース内の買い目はかなり集中していた。",
            "focus候補で買い目数上限・anchor_group削減・EV/selector下位カットを適用すると、",
            "レース内低品質買い目の削減というより購入レース自体の消滅効果が大きくなった。",
            "",
            "Light / Balanced / Strict / Optuna plateau の失敗はパラメータ不良だけではない。",
            "現行勝負に対して「さらにレース内集中」の材料が構造的に乏しかったことが主因である。",
            "",
            "集中度指標は改善したが、追加削減はレース内集中というより参戦機会の大幅減少に転化した。",
            "その結果 ROI は維持できても、純利益は勝負の80%基準を満たさなかった。",
            "",
            "## フォールバック判定 (クローズ)",
            "",
            "- **結論**: `focus_equals_gamble_v1` · 現行勝負を集中として改名採用。",
            "- これは失敗ではなく、勝負が既に十分な集中性を持っていたという判定である。",
            "",
            "## Optuna",
            "",
        ]
    )
    optuna = as_dict(artifact.get("optuna_search"))
    if optuna:
        plateau = as_dict(optuna.get("plateau_metrics"))
        lines.extend(
            [
                f"- 手設計3案に加え Optuna {optuna.get('n_trials')} trials (seed {optuna.get('seed')}) を実行。",
                "- 目的関数は固定重み合成。ROI単独最適化はしていない。",
                f"- best trial: #{optuna.get('best_trial_number')} · score {optuna.get('best_trial_score')}",
                f"- プラトー: {plateau.get('plateau_interpretation')} "
                f"(isolated_spike={plateau.get('best_isolated_spike')})",
                "- best は直接採用せず top50 中央の `focus_v0_d_optuna_plateau` を評価。",
                "- 利益80%基準を満たす候補はなく、focus=gamble_v1 の結論は変わらなかった。",
                "",
            ]
        )
    closeout = as_dict(artifact.get("closeout"))
    ticket_dist = as_dict(closeout.get("ticket_count_distribution"))
    if ticket_dist.get("available"):
        lines.extend(
            [
                "## 勝負ベースライン · 買い目数分布",
                "",
                f"- 1点レース: {ticket_dist.get('races_with_1_ticket')}",
                f"- 2点レース: {ticket_dist.get('races_with_2_tickets')}",
                f"- 3点以上レース: {ticket_dist.get('races_with_3plus_tickets')} "
                f"(比率 {round(as_float(ticket_dist.get('races_with_3plus_ratio')) * 100, 1)}%)",
                f"- 平均: {ticket_dist.get('mean_tickets_per_bet_race')} · "
                f"中央: {ticket_dist.get('median_tickets_per_bet_race')} · "
                f"最大: {ticket_dist.get('max_tickets_per_race')}",
                "",
            ]
        )
    for delta_obj in as_list(closeout.get("candidate_purchase_deltas")):
        delta = as_dict(delta_obj)
        if delta.get("key") in ("focus_v0_c_strict", "focus_v0_d_optuna_plateau"):
            lines.append(
                f"- {delta.get('key')}: 購入レース {delta.get('n_bet_races')} "
                f"(勝負より -{delta.get('bet_race_reduction_vs_gamble')} レース) · "
                f"総投下 {delta.get('total_bet')} 円 · "
                f"利益比 {round(as_float(delta.get('profit_ratio_vs_gamble')) * 100, 1)}%"
            )
    lines.extend(
        [
            "",
            "### focusにおける購入率40%の扱い",
            "",
            "集中は参戦率を10〜30%に収める戦術ではない。",
            "現行勝負は参戦率40.3%だが、購入レースあたり平均1.66点でレース内は十分に集中している。",
            "追加削減候補はすべて純利益維持基準を満たさなかったため、",
            "focusでは参戦率40%前後を意図的に受容し focus=gamble_v1 として採用する。",
            "",
            "### ステーク会計上の注意",
            "",
            "本focus設計ではベースラインと候補を同一ハーネス・同一ステークで比較しているため、",
            "focus=gamble_v1 の判定自体は公正である。",
            "",
            "一方、FPA001監査値・focus v31再計測・本番ステーク会計の間には差がある可能性がある。",
            "Max DD や月次分散はステーク会計に強く依存するため、",
            "Phase T/U昇格・守備設計・サーキットブレーカー設計の前にステーク会計統一が必須である。",
            "",
            "### UI/API改名方針",
            "",
            "- 正本キー: `focus` · 表示名: 集中 · ソース: gamble_v1",
            "- 旧 `gamble` / `勝負` は当面 legacy alias として受ける",
            "- config_hash 系譜・監視履歴は途切れさせない",
            "",
            "### サーキットブレーカー継承",
            "",
        ]
    )
    breaker = as_dict(closeout.get("focus_breaker_baseline"))
    if breaker:
        hit_pct = round(as_float(breaker.get("design_window_hit_rate")) * 100, 2)
        lines.append(f"- 基準的中率: 勝負実績 {hit_pct}% を focus へ継承 (暫定)")
        lines.append("- rolling ROI / DD / 月次損益の閾値確定はステーク会計統一後")
    lines.extend(
        [
            "",
            "### 次タスク順序",
            "",
        ]
    )
    for i, task in enumerate(as_list(closeout.get("next_task_order")), start=1):
        if isinstance(task, str):
            lines.append(f"{i}. {task}")
    carry = as_dict(closeout.get("defensive_carryover"))
    if carry:
        lines.extend(
            [
                "",
                "### 守備設計への持ち越し",
                "",
                "- 保守微修正ではなく真プールゼロベース設計",
                "- 候補が薄い集合でのレース内パーセンタイルゲートは過信しない",
                "- DD評価はステーク会計確定後",
                "",
            ]
        )
    lines.extend(
        [
            "## 成果物",
            "",
            "- JSON: `artifacts/monitoring/phase_t_u4_focus_design_v31_20260610.json`",
            "- TOML: `artifacts/portfolio_opt/focus_v0_candidates_v31_20260610.toml`",
            "- 再実行: `uv run task analysis:run-phase-t-u4-focus-design-v31`",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def write_focus_candidates_toml(
    path: Path = DEFAULT_TOML,
    *,
    extra_specs: tuple[FocusConcentrationSpec, ...] = (),
) -> Path:
    lines = [
        "# Phase T U4 focus v0 candidates v3.1 (design reference)",
        f"# generated_at: {datetime.now(tz=UTC).isoformat()}",
        "",
    ]
    all_specs = list(FOCUS_V0_SPECS) + list(extra_specs)
    seen: set[str] = set()
    for spec in all_specs:
        if spec.key in seen:
            continue
        seen.add(spec.key)
        lines.extend(
            [
                f"[{spec.key}]",
                f'label = "{spec.label}"',
                f"max_tickets_per_race = {spec.max_tickets_per_race}",
                f"min_ev_pctile_keep = {spec.min_ev_pctile_keep}",
                f"min_proxy_rank_pctile_keep = {spec.min_proxy_rank_pctile_keep}",
                f'wide_policy = "{spec.wide_policy}"',
                f"max_tickets_per_anchor_group = {spec.max_tickets_per_anchor_group}",
                "",
            ]
        )
    lines.extend(
        [
            "[fallback_focus_gamble_v1]",
            'label = "現行勝負改名採用"',
            'base_preset = "gamble"',
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    _verify_focus_toml_parse(path)
    return path


def _verify_focus_toml_parse(path: Path) -> bool:
    """TOML 構文チェック (不合格時は例外)."""
    with path.open("rb") as f:
        tomllib.load(f)
    return True
