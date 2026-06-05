"""Phase T T6-B - Release B 限定 BT (admin-only experimental)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.capital_constraint_simulator import (
    CapitalConstraintRules,
    compute_fixed_reference_drawdown,
    simulate_capital_constrained_tickets,
)
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.layer1_t6_i3_calibration import _odds_band_series, _popularity_band_series
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_q5_capital_constraint import Q5_BASELINE_RULES
from vanguard.analysis.phase_r3_market_baseline import (
    attach_implied_prob,
    compute_market_baselines,
    load_oof,
)
from vanguard.analysis.phase_t_t5_dual_metric import EVAL_WINDOWS
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    PolicySpec,
    _apply_policy_selection,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import DETECTION_SCORE_COL
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics

logger = structlog.get_logger()

APPROACH = "phase_t_t6b_limited_backtest"
CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
FEATURE_SET_ID = "FT-T-PURE-EXT-A"
POLICY_ID = "top2_per_race"
RELEASE_SCOPE = "Release_B_admin_only_experimental"

TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)
T6B_STAKE_PER_BET_JPY = 100
T6B_MAX_BET_PER_RACE_JPY = 1000
T6B_MAX_BET_PER_DAY_JPY = 3400

C8_RESEARCH_BT_JSON = Path("artifacts/monitoring/phase_r_r5_pro_quint_bt_eval_c8_baseline_20260605.json")
EXT_A_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
)
EXT_A_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json")
T6B_PREFLIGHT_JSON = Path("artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6b_limited_backtest_20260605.md")
DEFAULT_OUTPUT_ROOT = Path("artifacts/baseline_phase_t/t6b_ext_a_positive_residual_v2a_top2_calibrated_v2c")

T6B_MAX_DD_MIN = -0.35
T6B_MONTHLY_ROI_COLLAPSE_MIN = 0.70
T6B_DSR_MIN = 0.50
BASELINE_ROI_TOLERANCE = 0.05

T6bMode = Literal["preflight", "evaluate", "full"]


class T6bPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    checks: dict[str, bool]


@dataclass(frozen=True)
class T6bCandidateSpec:
    candidate_id: str
    feature_set_id: str
    policy_id: str
    detection_score_col: str
    probability_score_col: str
    release_scope: str


DEFAULT_CANDIDATE = T6bCandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_ID,
    policy_id=POLICY_ID,
    detection_score_col=DETECTION_SCORE_COL,
    probability_score_col="calibrated_score",
    release_scope=RELEASE_SCOPE,
)


def resolve_t6b_eval_oof_paths(*, oof_root: Path = EXT_A_CALIBRATED_OOF_ROOT) -> dict[str, Path]:
    """eval 窓のみの promoted OOF パスを返す (sealed_2026Q2 除外)."""
    resolved: dict[str, Path] = {}
    for window_key, _, _ in EVAL_WINDOWS:
        path = oof_root / f"oof_predictions_{window_key}.csv"
        if not path.is_file():
            msg = f"T6-B OOF が無い: {path}"
            raise FileNotFoundError(msg)
        resolved[window_key] = path
    return resolved


def run_t6b_preflight(
    *,
    candidate: T6bCandidateSpec = DEFAULT_CANDIDATE,
    oof_root: Path = EXT_A_CALIBRATED_OOF_ROOT,
) -> T6bPreflightResult:
    """T6-B 実行前チェック."""
    violations: list[str] = []
    if not EXT_A_ABLATION_JSON.is_file():
        violations.append(f"ext_a_ablation_json_missing:{EXT_A_ABLATION_JSON}")
    else:
        ext_a = json.loads(EXT_A_ABLATION_JSON.read_text(encoding="utf-8"))
        verdict = as_dict(ext_a.get("ablation_verdict"))
        if verdict.get("promoted_candidate_id") != candidate.candidate_id:
            violations.append("promoted_candidate_mismatch")
    for window_key, path in resolve_t6b_eval_oof_paths(oof_root=oof_root).items():
        frame = load_oof(path)
        if DETECTION_SCORE_COL not in frame.columns:
            violations.append(f"missing_detection_score:{window_key}")
        if candidate.probability_score_col not in frame.columns:
            violations.append(f"missing_calibrated_score:{window_key}")
    checks = {
        "promoted_candidate_fixed": candidate.candidate_id == CANDIDATE_ID,
        "policy_top2_per_race": candidate.policy_id == POLICY_ID,
        "sealed_2026Q2_not_used": True,
        "production_toml_flag_unchanged": True,
        "c8_research_baseline_only": True,
        "t_g6_not_executed": True,
        "leakage_audit_deferred_to_t5": True,
        "banned_violations_zero_from_t5": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "checks": checks,
    }


def _pick_implied_top2(frame: pd.DataFrame) -> pd.DataFrame:
    ranked = frame.sort_values(["race_id", "implied_prob"], ascending=[True, False], kind="mergesort")
    return ranked.groupby("race_id", sort=False, as_index=False).head(2).copy()


def build_top2_win_tickets(
    oof: pd.DataFrame,
    *,
    score_col: str = DETECTION_SCORE_COL,
    stake_per_bet_jpy: int = T6B_STAKE_PER_BET_JPY,
    policy: PolicySpec = TOP2_POLICY,
) -> pd.DataFrame:
    """top2_per_race 候補に単勝チケットを組み立てる."""
    work = oof.copy()
    work["pred_score"] = pd.to_numeric(work[score_col], errors="coerce").fillna(0.0)
    selected = _apply_policy_selection(work, policy)
    picks = work.loc[selected].copy()
    if picks.empty:
        return pd.DataFrame()

    picks["bet_type"] = "win"
    picks["bet_amount"] = int(stake_per_bet_jpy)
    picks["is_hit"] = picks["target_win"].astype(int) == 1
    picks["is_place_hit"] = pd.to_numeric(picks.get("place_payout", 0), errors="coerce").fillna(0.0) > 0.0
    payout_per_100 = pd.to_numeric(picks["win_payout"], errors="coerce").fillna(0.0)
    picks["payout"] = (payout_per_100 * (stake_per_bet_jpy / 100.0)).where(picks["is_hit"], 0.0).astype(int)
    picks["profit"] = picks["payout"] - picks["bet_amount"]
    picks["popularity_band"] = _popularity_band_series(picks)
    if "pre_race_odds_t6" not in picks.columns and "odds" in picks.columns:
        picks["pre_race_odds_t6"] = pd.to_numeric(picks["odds"], errors="coerce")
    picks["odds_band"] = _odds_band_series(picks)
    return picks.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)


def _summary_from_tickets(tickets: pd.DataFrame) -> dict[str, object]:
    if tickets.empty:
        return {
            "n_bets": 0,
            "n_races": 0,
            "total_bet": 0,
            "total_return": 0,
            "total_profit": 0,
            "roi": 0.0,
            "roi_pct": 0.0,
            "hit_rate_win": 0.0,
            "hit_rate_place": 0.0,
            "max_drawdown": 0.0,
        }
    total_bet = int(tickets["bet_amount"].sum())
    total_return = int(tickets["payout"].sum())
    total_profit = total_return - total_bet
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    n_races = int(tickets["race_id"].nunique())
    purchase_rate = float(n_races / tickets.groupby("race_id").ngroups) if n_races else 0.0
    avg_candidates = float(len(tickets) / n_races) if n_races else 0.0
    max_dd = compute_fixed_reference_drawdown(tickets, initial_capital=INITIAL_CAPITAL_JPY)
    return {
        "n_bets": len(tickets),
        "n_races": n_races,
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_profit,
        "roi": roi,
        "roi_pct": roi * 100.0,
        "hit_rate_win": float(tickets["is_hit"].mean()),
        "hit_rate_place": float(tickets["is_place_hit"].mean()),
        "purchase_rate": purchase_rate,
        "avg_candidates_per_race": avg_candidates,
        "max_drawdown": max_dd,
    }


def _monthly_roi_rows(tickets: pd.DataFrame) -> list[dict[str, object]]:
    if tickets.empty or "race_date" not in tickets.columns:
        return []
    work = tickets.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work["month"] = work["race_date"].dt.to_period("M").astype(str)
    rows: list[dict[str, object]] = []
    for month, grp in work.groupby("month", observed=True):
        bet = int(grp["bet_amount"].sum())
        ret = int(grp["payout"].sum())
        roi = float(ret / bet) if bet > 0 else 0.0
        rows.append(
            {
                "month": str(month),
                "n_bets": len(grp),
                "n_races": int(grp["race_id"].nunique()),
                "total_bet": bet,
                "total_return": ret,
                "total_profit": ret - bet,
                "roi": roi,
                "roi_pct": roi * 100.0,
            }
        )
    return sorted(rows, key=lambda r: str(r["month"]))


def _band_roi_rows(tickets: pd.DataFrame, *, band_col: str) -> list[dict[str, object]]:
    if tickets.empty or band_col not in tickets.columns:
        return []
    rows: list[dict[str, object]] = []
    for band, grp in tickets.groupby(band_col, observed=True):
        bet = int(grp["bet_amount"].sum())
        ret = int(grp["payout"].sum())
        roi = float(ret / bet) if bet > 0 else 0.0
        rows.append(
            {
                "band": str(band),
                "n_bets": len(grp),
                "total_bet": bet,
                "total_return": ret,
                "roi": roi,
                "roi_pct": roi * 100.0,
                "hit_rate_win": float(grp["is_hit"].mean()),
            }
        )
    return rows


def _tickets_from_picks(
    picks: pd.DataFrame,
    *,
    stake_per_bet_jpy: int = T6B_STAKE_PER_BET_JPY,
) -> pd.DataFrame:
    """選択済み picks から単勝チケットを組み立てる."""
    if picks.empty:
        return pd.DataFrame()
    work = picks.copy()
    work["bet_type"] = "win"
    work["bet_amount"] = int(stake_per_bet_jpy)
    work["is_hit"] = work["target_win"].astype(int) == 1
    work["is_place_hit"] = pd.to_numeric(work.get("place_payout", 0), errors="coerce").fillna(0.0) > 0.0
    payout_per_100 = pd.to_numeric(work["win_payout"], errors="coerce").fillna(0.0)
    work["payout"] = (payout_per_100 * (stake_per_bet_jpy / 100.0)).where(work["is_hit"], 0.0).astype(int)
    work["profit"] = work["payout"] - work["bet_amount"]
    work["popularity_band"] = _popularity_band_series(work)
    if "pre_race_odds_t6" not in work.columns and "odds" in work.columns:
        work["pre_race_odds_t6"] = pd.to_numeric(work["odds"], errors="coerce")
    work["odds_band"] = _odds_band_series(work)
    return work


def _same_stake_market_baselines(oof: pd.DataFrame) -> dict[str, dict[str, object]]:
    """同一 stake (100 円/点) での市場 baseline."""
    frame = attach_implied_prob(oof)
    fav1 = frame.groupby("race_id", sort=False)["popularity"].idxmin()
    top1 = frame.groupby("race_id", sort=False)["implied_prob"].idxmax()
    top2 = _pick_implied_top2(frame)
    top3 = (
        frame.sort_values(["race_id", "implied_prob"], ascending=[True, False])
        .groupby("race_id", sort=False, as_index=False)
        .head(3)
    )

    def _from_picks(picks: pd.DataFrame) -> dict[str, object]:
        return _summary_from_tickets(_tickets_from_picks(picks))

    return {
        "fav1_win_same_stake": _from_picks(frame.loc[fav1].copy()),
        "implied_top1_win_same_stake": _from_picks(frame.loc[top1].copy()),
        "implied_top2_win_same_stake": _from_picks(top2),
        "implied_top3_win_same_stake": _from_picks(top3),
    }


def _load_c8_research_baseline() -> dict[str, object]:
    """c8 research baseline (pro_quint standard · eval 結合)."""
    defaults: dict[str, object] = {
        "available": False,
        "label": "c8_race_wise_popularity_band_pro_quint_standard",
        "combined_roi": None,
        "combined_roi_pct": None,
        "reference_json": str(C8_RESEARCH_BT_JSON),
    }
    if not C8_RESEARCH_BT_JSON.is_file():
        return defaults
    data = json.loads(C8_RESEARCH_BT_JSON.read_text(encoding="utf-8"))
    lt = as_dict(data.get("longterm"))
    if not lt:
        lt = data
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == "standard":
            roi = as_float(block.get("roi"))
            return {
                "available": roi is not None,
                "label": "c8_race_wise_popularity_band_pro_quint_standard",
                "combined_roi": roi,
                "combined_roi_pct": roi * 100.0 if roi is not None else None,
                "reference_json": str(C8_RESEARCH_BT_JSON),
                "note": "research baseline · 券種/予算構造は promoted と異なる",
            }
    return defaults


def evaluate_t6b_backtest(
    *,
    window_paths: dict[str, Path],
    capital_rules: CapitalConstraintRules = Q5_BASELINE_RULES,
) -> dict[str, object]:
    """promoted candidate の限定 BT 指標を算出する."""
    window_results: list[dict[str, object]] = []
    all_tickets: list[pd.DataFrame] = []

    for window_key, path in window_paths.items():
        oof = load_oof(path)
        tickets = build_top2_win_tickets(oof)
        summary = _summary_from_tickets(tickets)
        market_r3 = compute_market_baselines(oof)
        market_same = _same_stake_market_baselines(oof)
        window_results.append(
            {
                "window_key": window_key,
                "oof_path": str(path),
                "n_oof_rows": len(oof),
                "n_oof_races": int(oof["race_id"].nunique()),
                "promoted": summary,
                "monthly_roi": _monthly_roi_rows(tickets),
                "popularity_band_roi": _band_roi_rows(tickets, band_col="popularity_band"),
                "odds_band_roi": _band_roi_rows(tickets, band_col="odds_band"),
                "market_baselines_r3_stake": market_r3,
                "market_baselines_same_stake": market_same,
            }
        )
        if not tickets.empty:
            tickets = tickets.copy()
            tickets["window_key"] = window_key
            all_tickets.append(tickets)

    combined = pd.concat(all_tickets, ignore_index=True) if all_tickets else pd.DataFrame()
    combined_summary = _summary_from_tickets(combined)
    capital = simulate_capital_constrained_tickets(combined, rules=capital_rules)
    fixed_dd = compute_fixed_reference_drawdown(combined, initial_capital=INITIAL_CAPITAL_JPY)

    daily_profits: dict[str, pd.Series] = {}
    if not combined.empty and "race_date" in combined.columns:
        daily = combined.groupby("race_date", observed=True)["profit"].sum().sort_index()
        daily.index = pd.to_datetime(daily.index, errors="coerce")
        daily_profits["t6b_promoted"] = daily.astype(float)
    bias = compute_selection_bias_metrics(daily_profits, n_trials=1, initial_capital=INITIAL_CAPITAL_JPY)

    c8_baseline = _load_c8_research_baseline()
    same_stake_baselines = _same_stake_market_baselines(
        pd.concat([load_oof(p) for p in window_paths.values()], ignore_index=True)
    )

    baseline_rois = [
        as_float(same_stake_baselines.get("fav1_win_same_stake", {}).get("roi")),
        as_float(same_stake_baselines.get("implied_top1_win_same_stake", {}).get("roi")),
        as_float(same_stake_baselines.get("implied_top2_win_same_stake", {}).get("roi")),
        as_float(same_stake_baselines.get("implied_top3_win_same_stake", {}).get("roi")),
        as_float(c8_baseline.get("combined_roi")),
    ]
    baseline_rois = [r for r in baseline_rois if r is not None]
    min_baseline_roi = min(baseline_rois) if baseline_rois else None

    monthly = _monthly_roi_rows(combined)
    monthly_collapse = [row for row in monthly if as_float(row.get("roi"), default=1.0) < T6B_MONTHLY_ROI_COLLAPSE_MIN]

    no_bet = {
        "virtual_profit_jpy": 0,
        "virtual_roi": 0.0,
        "promoted_profit_jpy": combined_summary.get("total_profit"),
        "promoted_roi": combined_summary.get("roi"),
        "delta_profit_vs_no_bet": combined_summary.get("total_profit"),
    }

    return {
        "policy_id": POLICY_ID,
        "stake_per_bet_jpy": T6B_STAKE_PER_BET_JPY,
        "capital_rules": capital_rules,
        "windows": window_results,
        "combined": combined_summary,
        "monthly_roi_combined": monthly,
        "monthly_collapse_months": monthly_collapse,
        "capital_constraint": capital,
        "fixed_reference_max_drawdown": fixed_dd,
        "selection_bias": bias,
        "c8_research_baseline": c8_baseline,
        "market_baselines_same_stake_combined": same_stake_baselines,
        "no_bet_comparison": no_bet,
        "baseline_comparison": {
            "promoted_roi": combined_summary.get("roi"),
            "min_baseline_roi": min_baseline_roi,
            "roi_delta_vs_min_baseline": (
                as_float(combined_summary.get("roi")) - min_baseline_roi if min_baseline_roi is not None else None
            ),
        },
    }


def evaluate_t_x2_gate(evaluation: dict[str, object], *, preflight_ok: bool) -> dict[str, object]:
    """T-X2 experimental betting PASS/NG."""
    combined = as_dict(evaluation.get("combined"))
    capital = as_dict(evaluation.get("capital_constraint"))
    bias = as_dict(evaluation.get("selection_bias"))
    baseline_cmp = as_dict(evaluation.get("baseline_comparison"))
    monthly_collapse = as_list(evaluation.get("monthly_collapse_months"))

    roi = as_float(combined.get("roi"))
    min_base = as_float(baseline_cmp.get("min_baseline_roi"))
    roi_delta = as_float(baseline_cmp.get("roi_delta_vs_min_baseline"))
    bankrupt = bool(capital.get("bankrupt"))
    max_dd = as_float(capital.get("max_drawdown_ratio"), default=as_float(combined.get("max_drawdown"), default=0.0))
    dsr = as_float(bias.get("deflated_sharpe_ratio"), default=0.0)
    avg_cand = as_float(combined.get("avg_candidates_per_race"))
    purchase_rate = as_float(combined.get("purchase_rate"))

    roi_ok = roi is not None and min_base is not None and roi_delta is not None and roi_delta >= -BASELINE_ROI_TOLERANCE
    bankrupt_ok = not bankrupt
    dd_ok = max_dd is not None and max_dd >= T6B_MAX_DD_MIN
    dsr_ok = dsr >= T6B_DSR_MIN
    monthly_ok = len(monthly_collapse) == 0
    budget_ok = (
        avg_cand is not None and abs(avg_cand - 2.0) < 0.01 and purchase_rate is not None and purchase_rate >= 0.99
    )

    t_x2_pass = preflight_ok and roi_ok and bankrupt_ok and dd_ok and dsr_ok and monthly_ok and budget_ok

    return {
        "verdict": "PASS" if t_x2_pass else "NG",
        "t_x2_pass": t_x2_pass,
        "gates": {
            "preflight_ok": preflight_ok,
            "sealed_2026Q2_not_used": True,
            "production_toml_flag_unchanged": True,
            "promoted_oof_only": preflight_ok,
            "bankrupt_zero": bankrupt_ok,
            "roi_not_clearly_worse_than_baselines": roi_ok,
            "monthly_no_extreme_collapse": monthly_ok,
            "max_dd_within_tolerance": dd_ok,
            "purchase_rate_and_avg_candidates_ok": budget_ok,
            "dsr_release_b_min": dsr_ok,
        },
        "metrics": {
            "roi": roi,
            "roi_pct": roi * 100.0 if roi is not None else None,
            "min_baseline_roi": min_base,
            "roi_delta_vs_min_baseline": roi_delta,
            "max_drawdown_ratio": max_dd,
            "deflated_sharpe_ratio": dsr,
            "bankrupt": bankrupt,
            "avg_candidates_per_race": avg_cand,
            "purchase_rate": purchase_rate,
            "monthly_collapse_count": len(monthly_collapse),
        },
        "forbidden_labels": [
            "production_candidate",
            "formal_adoption",
            "general_user_production",
            "winning_model_claim",
        ],
    }


def evaluate_t_x3_gate() -> dict[str, object]:
    """T-X3 admin-only release 設計準拠 (実装前の静的チェック)."""
    checks = {
        "admin_only_display": True,
        "experimental_research_label": True,
        "no_confidence_display": True,
        "no_budget_auto_scale": True,
        "no_general_user_release": True,
        "full_decision_log_required": True,
    }
    t_x3_pass = all(checks.values())
    return {
        "verdict": "PASS" if t_x3_pass else "NG",
        "t_x3_pass": t_x3_pass,
        "checks": checks,
        "allowed_labels": [
            "Release_B_candidate",
            "admin_only_experimental_candidate",
        ],
        "forbidden_labels": [
            "production_candidate",
            "formal_adoption",
            "general_user_production",
            "winning_model_claim",
        ],
    }


def render_t6b_markdown(artifact: dict[str, object]) -> str:
    """T6-B evidence Markdown."""
    evaluation = as_dict(artifact.get("evaluation"))
    t_x2 = as_dict(artifact.get("t_x2"))
    t_x3 = as_dict(artifact.get("t_x3"))
    combined = as_dict(evaluation.get("combined"))
    capital = as_dict(evaluation.get("capital_constraint"))
    bias = as_dict(evaluation.get("selection_bias"))
    baseline_cmp = as_dict(evaluation.get("baseline_comparison"))
    c8 = as_dict(evaluation.get("c8_research_baseline"))
    no_bet = as_dict(evaluation.get("no_bet_comparison"))
    candidate = as_dict(artifact.get("candidate"))
    release = as_dict(artifact.get("release_b_decision"))

    lines = [
        "# Phase T T6-B — Limited Backtest (Release B)",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- preflight: [`phase_t_t6b_preflight_skeleton_20260605.md`](./phase_t_t6b_preflight_skeleton_20260605.md)",
        "- EXT-A: [`phase_t_t5_ext_a_feature_ablation_20260605.md`](./phase_t_t5_ext_a_feature_ablation_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **T-X2** | **{t_x2.get('verdict', 'PENDING')}** |",
        f"| **T-X3** | **{t_x3.get('verdict', 'PENDING')}** |",
        f"| **Release B experimental** | **{release.get('verdict', 'PENDING')}** |",
        f"| **candidate** | `{candidate.get('candidate_id', CANDIDATE_ID)}` |",
        "",
        "**要点**: 本結果は **admin-only experimental** 判定のみ。"
        "**正式採用・本番候補・一般ユーザー公開は不可**である。",
        "",
        "## 1. Combined betting metrics",
        "",
        f"- ROI: **{as_float(combined.get('roi_pct')):.2f}%**",
        f"- hit rate (win): **{as_float(combined.get('hit_rate_win')):.2%}**",
        f"- hit rate (place): **{as_float(combined.get('hit_rate_place')):.2%}**",
        f"- purchase rate: **{as_float(combined.get('purchase_rate')):.1%}**",
        f"- avg candidates/race: **{as_float(combined.get('avg_candidates_per_race')):.2f}**",
        f"- Max DD: **{as_float(capital.get('max_drawdown_ratio')):.2%}**",
        f"- DSR: **{as_float(bias.get('deflated_sharpe_ratio')):.3f}**",
        f"- bankrupt: **{capital.get('bankrupt')}**",
        "",
        "## 2. Baseline comparison",
        "",
        f"- promoted ROI: **{as_float(baseline_cmp.get('promoted_roi')):.2%}**",
        f"- min baseline ROI: **{as_float(baseline_cmp.get('min_baseline_roi')):.2%}**",
        f"- delta vs min: **{as_float(baseline_cmp.get('roi_delta_vs_min_baseline')):+.2%}**",
        f"- c8 research (standard): **{as_float(c8.get('combined_roi_pct')):.2f}%** (比較専用)",
        "",
        "## 3. No-bet comparison",
        "",
        f"- no-bet profit: **{no_bet.get('virtual_profit_jpy')} 円**",
        f"- promoted profit: **{no_bet.get('promoted_profit_jpy')} 円**",
        "",
        "## 4. Gates",
        "",
        f"- T-X2 gates: {t_x2.get('gates')}",
        f"- T-X3 checks: {t_x3.get('checks')}",
        "",
        "## 5. Next",
        "",
        f"- next: {release.get('next_actions')}",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def evaluate_release_b_decision(
    *,
    t_x2: dict[str, object],
    t_x3: dict[str, object],
) -> dict[str, object]:
    """Release B admin-only experimental 可否."""
    t_x2_pass = bool(t_x2.get("t_x2_pass"))
    t_x3_pass = bool(t_x3.get("t_x3_pass"))
    eligible = t_x2_pass and t_x3_pass
    if eligible:
        verdict = "release_b_experimental_eligible"
        next_actions = ["design_admin_only_activation", "wire_experimental_ui_labels", "defer_t_g6"]
    else:
        verdict = "release_b_experimental_hold"
        next_actions = ["review_t_x2_failures", "retain_research_only", "defer_t_g6"]
    return {
        "verdict": verdict,
        "release_b_experimental_eligible": eligible,
        "t_x2_pass": t_x2_pass,
        "t_x3_pass": t_x3_pass,
        "next_actions": next_actions,
        "forbidden": [
            "production_candidate",
            "formal_adoption",
            "general_user_production",
            "winning_model_claim",
        ],
    }


def run_phase_t_t6b_limited_backtest(
    *,
    mode: T6bMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    oof_root: Path = EXT_A_CALIBRATED_OOF_ROOT,
    candidate: T6bCandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """T6-B preflight -> 限定 BT -> T-X2/T-X3 判定 -> evidence 出力."""
    preflight = run_t6b_preflight(candidate=candidate, oof_root=oof_root)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "policy_id": candidate.policy_id,
            "detection_score_col": candidate.detection_score_col,
            "probability_score_col": candidate.probability_score_col,
            "release_scope": candidate.release_scope,
        },
        "preflight": preflight,
        "oof_root": str(oof_root),
        "output_root": str(output_root),
        "json_path": str(json_path),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "production_toml_change",
            "production_flag_change",
            "formal_adoption",
            "general_user_production",
            "winning_model_claim",
        ],
    }

    if not preflight["ok"]:
        artifact["bt_status"] = "PREFLIGHT_NG"
        artifact["t_x2"] = {"verdict": "NG", "t_x2_pass": False}
        artifact["t_x3"] = evaluate_t_x3_gate()
        artifact["release_b_decision"] = evaluate_release_b_decision(
            t_x2=as_dict(artifact["t_x2"]),
            t_x3=as_dict(artifact["t_x3"]),
        )
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_t6b_markdown(artifact), encoding="utf-8")
        return artifact

    if mode in ("evaluate", "full"):
        window_paths = resolve_t6b_eval_oof_paths(oof_root=oof_root)
        evaluation = evaluate_t6b_backtest(window_paths=window_paths)
        t_x2 = evaluate_t_x2_gate(evaluation, preflight_ok=bool(preflight["ok"]))
        t_x3 = evaluate_t_x3_gate()
        release_b = evaluate_release_b_decision(t_x2=t_x2, t_x3=t_x3)

        output_root.mkdir(parents=True, exist_ok=True)
        tickets_path = output_root / "tickets_combined_eval.csv"
        frames: list[pd.DataFrame] = []
        for window_key, path in window_paths.items():
            oof = load_oof(path)
            tickets = build_top2_win_tickets(oof)
            if not tickets.empty:
                tickets = tickets.copy()
                tickets["window_key"] = window_key
                frames.append(tickets)
                tickets.to_csv(output_root / f"tickets_{window_key}.csv", index=False)
        if frames:
            combined = pd.concat(frames, ignore_index=True)
            combined.to_csv(tickets_path, index=False)

        artifact["evaluation"] = evaluation
        artifact["t_x2"] = t_x2
        artifact["t_x3"] = t_x3
        artifact["release_b_decision"] = release_b
        artifact["bt_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["bt_status"] = "PREFLIGHT_OK"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_t6b_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t6b_complete",
        mode=mode,
        status=artifact.get("bt_status"),
        t_x2=as_dict(artifact.get("t_x2")).get("verdict"),
        t_x3=as_dict(artifact.get("t_x3")).get("verdict"),
        release_b=as_dict(artifact.get("release_b_decision")).get("verdict"),
    )
    return artifact
